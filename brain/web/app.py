"""Local web API + React SPA. Bound to 127.0.0.1 only. Never calls an LLM API."""
from __future__ import annotations

import threading

import markdown as md
from fastapi import APIRouter, Body, FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse

from brain import config, db, notes, pipeline, prompts, rank, roadmap, trends, tutor
from brain.config import ROOT
from brain.ingest_answer import IngestError, ingest

app = FastAPI(title="Research Brain")
con = db.connect()
lock = threading.Lock()
state = {"fetching": False, "log": []}


def render_md(text: str) -> str:
    return md.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])


@app.get("/", include_in_schema=False)
def root_redirect():
    return RedirectResponse("/app", status_code=302)


def _run_fetch():
    state["fetching"], state["log"] = True, []
    try:
        with lock:
            pipeline.fetch_all(con, log=state["log"].append)
    except Exception as e:
        state["log"].append(f"error: {e}")
    finally:
        state["fetching"] = False


def _deep_parts(pid: str) -> tuple[str, list[str], str]:
    p = db.get_paper(con, pid)
    if not p:
        raise HTTPException(404, "unknown paper")
    try:
        text, kind = pipeline.fulltext(con, pid)
    except Exception as e:
        text, kind = f"# {p['title']}\n\n## Abstract\n{p['abstract']}", f"abstract-only (full text failed: {e})"
    text = prompts.trim_sections(text, config.load()["prompts"]["max_paper_chars"])
    rel = rank.related(con, f"{p['title']} {p['abstract'] or ''}", exclude=pid, k=5)
    parts = prompts.deep_dive(p, text, kind, rel)
    return (f"Deep-dive: {p['title']}", parts,
            f"Full text source: {kind}. {len(text):,} chars after trimming related-work/references.")


def _synth_parts(ids: list[str], title: str) -> tuple[str, list[str], str]:
    papers = [p for p in (db.get_paper(con, i) for i in ids) if p]
    if not 2 <= len(papers) <= 4:
        raise HTTPException(400, "pick 2 to 4 known papers")
    texts = {}
    for p in papers:
        if p["note_path"] and (ROOT / p["note_path"]).exists():
            texts[p["id"]] = notes.split_front_matter((ROOT / p["note_path"]).read_text())[1][:25000]
        else:
            texts[p["id"]] = f"(not yet deep-dived; abstract only)\n{p['abstract'] or ''}"
    return (f"Synthesis: {title}", prompts.synthesis(papers, texts, title),
            "Papers you deep-dived contribute their full notes; others contribute only abstracts.")


def _quiz_parts(pid: str) -> tuple[str, list[str], str]:
    p = db.get_paper(con, pid)
    if not p:
        raise HTTPException(404, "unknown paper")
    material = f"{p['title']}\n{p['abstract'] or ''}"
    if p["note_path"] and (ROOT / p["note_path"]).exists():
        material = (ROOT / p["note_path"]).read_text()[:40000]
    return (f"Quiz: {p['title']}", prompts.quiz(p, material), "")


def _grade_parts(concept: str, teachback: str) -> tuple[str, list[str], str]:
    hits = con.execute("SELECT path, body FROM notes_fts WHERE notes_fts MATCH ? LIMIT 3",
                       (_fts_query(concept),)).fetchall() if _fts_query(concept) else []
    material = "\n\n".join(h["body"][:10000] for h in hits) or "(no notes yet: use your general knowledge)"
    return (f"Grade my teach-back: {concept}", prompts.grade(concept, teachback, material), "")


def _fts_query(q: str) -> str:
    words = [w for w in "".join(c if c.isalnum() else " " for c in q).split() if len(w) > 1]
    return " OR ".join(f'"{w}"' for w in words)


@app.get("/api/search")
def api_search(q: str = ""):
    """Live results for the ⌘K command palette."""
    q = q.strip()
    if len(q) < 2:
        return {"papers": [], "notes": []}
    papers = [{"id": p["id"], "title": p["title"], "studied": bool(p["note_path"]), "source": p["source"]}
              for _, p in rank.related(con, q, k=8, noted_only=False)]
    fq, hits = _fts_query(q), []
    if fq:
        hits = [{"path": h["path"], "title": h["title"]} for h in con.execute(
            "SELECT path, title FROM notes_fts WHERE notes_fts MATCH ? ORDER BY rank LIMIT 5", (fq,))]
    return {"papers": papers, "notes": hits}


@app.get("/api/graph")
def graph_data():
    nodes, edges, seen = [], [], set()
    levels = {r["key"]: r["level"] for r in con.execute("SELECT * FROM concepts")}

    def add(nid, label, group, **kw):
        if nid not in seen:
            seen.add(nid)
            nodes.append({"id": nid, "label": label[:40], "title": label, "group": group, **kw})

    for p in con.execute("SELECT * FROM papers WHERE note_path IS NOT NULL"):
        add(p["id"], p["title"], "paper", url=f"/paper/{p['id']}")
    for s in con.execute("SELECT * FROM syntheses"):
        add(s["id"], s["title"], "synthesis", url=f"/note?path={s['path']}")
    for pc in con.execute("SELECT * FROM paper_concept"):
        add("c:" + pc["concept"], pc["concept"], f"L{levels.get(pc['concept'], 0)}")
        edges.append({"from": pc["paper_id"], "to": "c:" + pc["concept"]})
    for l in con.execute("SELECT * FROM links"):
        if l["dst"] not in seen:
            p = db.get_paper(con, l["dst"])
            add(l["dst"], p["title"] if p else l["dst"], "unread", url=f"/paper/{l['dst']}")
        edges.append({"from": l["src"], "to": l["dst"], "label": l["kind"], "dashes": True})
    return {"nodes": nodes, "edges": edges}


def _learn_parts(slug: str) -> tuple[str, list[str], str]:
    stage, node = roadmap.find_node(slug)
    if not node:
        raise HTTPException(404, "unknown roadmap concept")
    return (
        f"Learn from first principles: {node['concept']}",
        prompts.learn_concept(node, stage),
        f"{stage['title']} · Target mastery: L{node['target_level']}",
    )


def _ask_parts(question: str, topic: str, paper: str) -> tuple[str, list[str], str]:
    p = db.get_paper(con, paper) if paper.strip() else None
    chunks = []
    if p:
        if p["note_path"] and (ROOT / p["note_path"]).exists():
            chunks.append(f"--- My deep-dive note on {p['title']} ---\n"
                          + notes.split_front_matter((ROOT / p["note_path"]).read_text())[1][:30000])
        else:
            try:
                text, _ = pipeline.fulltext(con, p["id"])
                text = prompts.trim_sections(text, 60000)
            except Exception:
                text = p["abstract"] or ""
            chunks.append(f"--- Paper: {p['title']} ---\n{text}")
    fq = _fts_query(f"{topic} {question}")
    if fq:
        for h in con.execute("SELECT path, title, body FROM notes_fts WHERE notes_fts MATCH ? ORDER BY rank LIMIT 3",
                             (fq,)).fetchall():
            if not h["path"].startswith("tutor/") or "/" in h["path"][6:]:  # skip raw queue/map tables
                chunks.append(f"--- My note: {h['title']} ({h['path']}) ---\n{h['body'][:8000]}")
    material = "\n\n".join(chunks) or "(no notes on this yet: use well-established knowledge and label it)"
    topic = topic.strip() or (p["title"] if p else question.strip()[:60])
    return (f"Clear my confusion: {topic}", prompts.ask(question, topic, material, p),
            "Uses your notes + the paper as context. The answer is saved as a lesson and schedules recall questions.")


# =====================================================================
# JSON API for the React UI (frontend/, served at /app). Nothing here calls an LLM.
# =====================================================================

api = APIRouter(prefix="/api/v1")


def _row(r) -> dict | None:
    return dict(r) if r is not None else None


def _prompt_json(t: tuple[str, list[str], str]) -> dict:
    title, parts, hint = t
    return {"title": title, "hint": hint, "full": prompts.combine_parts(parts), "parts": parts}


@api.get("/today")
def api_today():
    k = config.load()["ranking"]
    rows = con.execute("SELECT * FROM papers WHERE status='new' ORDER BY score DESC LIMIT ?",
                       (k["top_k"] + k["skim_k"],)).fetchall()
    rm = roadmap.build_roadmap()
    return {
        "top": [_row(r) for r in rows[:k["top_k"]]], "skim": [_row(r) for r in rows[k["top_k"]:]],
        "due": [r for _, r in tutor.due_today()][:3], "due_count": len(tutor.due_today()),
        "last_fetch": db.get_meta(con, "last_fetch", "never"),
        "n_papers": con.execute("SELECT count(*) FROM papers").fetchone()[0],
        "n_notes": con.execute("SELECT count(*) FROM papers WHERE note_path IS NOT NULL").fetchone()[0],
        "roadmap": {"overall_pct": rm["overall_pct"], "mastered": rm["mastered"], "total": rm["total"]},
        "fetching": state["fetching"],
    }


@api.get("/meta")
def api_meta():
    return {"due_count": len(tutor.due_today()), "fetching": state["fetching"]}


@api.post("/fetch")
def api_fetch():
    if not state["fetching"]:
        state["fetching"] = True
        threading.Thread(target=_run_fetch, daemon=True).start()
    return state


@api.get("/fetch")
def api_fetch_status():
    return state


@api.post("/add")
def api_add(ref: str = Body(..., embed=True)):
    try:
        with lock:
            pid = pipeline.add(con, ref)
            rank.rank(con)
    except Exception as e:
        raise HTTPException(400, str(e))
    return {"id": pid}


@api.post("/status")
def api_status(id: str = Body(...), status: str = Body(...)):
    if status not in ("new", "skim", "skip", "deep"):
        raise HTTPException(400, "bad status")
    with lock:
        con.execute("UPDATE papers SET status=? WHERE id=?", (status, id))
        con.commit()
    return {"ok": True, "id": id, "status": status}


@api.get("/paper")
def api_paper(id: str):
    p = db.get_paper(con, id)
    if not p:
        raise HTTPException(404, "unknown paper")
    note_html, fm = "", {}
    if p["note_path"] and (ROOT / p["note_path"]).exists():
        fm, body = notes.split_front_matter((ROOT / p["note_path"]).read_text())
        note_html = render_md(body)
    rel = rank.related(con, f"{p['title']} {p['abstract'] or ''}", exclude=id, k=6, noted_only=False)
    links = con.execute("SELECT * FROM links WHERE src=? OR dst=?", (id, id)).fetchall()
    concepts = con.execute("SELECT c.* FROM paper_concept pc JOIN concepts c ON c.key=pc.concept WHERE pc.paper_id=?",
                           (id,)).fetchall()
    return {"paper": _row(p), "note_html": note_html, "fm": fm,
            "related": [{"score": round(s, 3), **_row(r)} for s, r in rel],
            "links": [_row(l) for l in links], "concepts": [_row(c) for c in concepts]}


@api.get("/prompt/deep")
def api_prompt_deep(id: str):
    return _prompt_json(_deep_parts(id))


@api.get("/prompt/quiz")
def api_prompt_quiz(id: str):
    return _prompt_json(_quiz_parts(id))


@api.get("/prompt/learn")
def api_prompt_learn(slug: str):
    return _prompt_json(_learn_parts(slug))


@api.post("/prompt/synth")
def api_prompt_synth(ids: list[str] = Body(...), title: str = Body("Synthesis")):
    return _prompt_json(_synth_parts(ids, title.strip() or "Synthesis"))


@api.post("/prompt/ask")
def api_prompt_ask(question: str = Body(...), topic: str = Body(""), paper: str = Body("")):
    if not question.strip():
        raise HTTPException(400, "write your question first")
    return _prompt_json(_ask_parts(question, topic, paper))


@api.post("/prompt/grade")
def api_prompt_grade(concept: str = Body(...), teachback: str = Body(...)):
    return _prompt_json(_grade_parts(concept, teachback))


@api.post("/prompt/trends")
def api_prompt_trends(q: str = Body(...), source: str = Body("all"), days: int = Body(180)):
    with lock:
        data = trends.explore_topic(con, q.strip(), source_mode=source, days_back=days)
    if not data["items"]:
        raise HTTPException(404, f"No results for '{q}'. Try broader keywords.")
    return _prompt_json((f"Trends & breakthroughs synthesis: {data['query']}",
                         prompts.trends_digest(data["query"], data["items"]),
                         f"Synthesizing top {min(12, len(data['items']))} papers across arXiv, OpenAlex & your library."))


@api.post("/ingest")
def api_ingest(answer: str = Body(..., embed=True)):
    try:
        with lock:
            res = ingest(con, answer)
    except IngestError as e:
        return JSONResponse({"ok": False, "problems": e.problems}, status_code=422)
    return {"ok": True, **res}


@api.get("/tutor")
def api_tutor():
    due, done = tutor.read_reviews()
    due.sort(key=lambda r: r["due"])
    return {"due_now": [r for _, r in tutor.due_today()],
            "upcoming": [r for r in due if r["due"] > tutor.today()][:20],
            "mastery": sorted(tutor.read_mastery(), key=lambda r: (r["level"], r["concept"])),
            "done": done[-10:][::-1]}


@api.post("/review")
def api_review(question: str = Body(...), grade: str = Body(...)):
    if grade not in ("again", "good", "easy"):
        raise HTTPException(400, "bad grade")
    with lock:
        ok = tutor.grade_review(-1, grade, question=question)
    return {"ok": ok, "due": len(tutor.due_today())}


@api.get("/roadmap")
def api_roadmap():
    return roadmap.build_roadmap()


@api.post("/roadmap/level")
def api_roadmap_level(concept: str = Body(...), level: int = Body(...)):
    level = max(0, min(4, level))
    with lock:
        tutor.update_mastery(concept, level=level, evidence="updated from roadmap")
        notes.index_all(con)
    return {"ok": True, "level": level}


@api.get("/trends")
def api_trends(q: str = "", source: str = "all", days: int = 180):
    data = {"query": "", "items": [], "themes": [], "errors": [], "stats": {}}
    if q.strip():
        with lock:
            data = trends.explore_topic(con, q.strip(), source_mode=source, days_back=days)
    return {**data, "suggestions": trends.SUGGESTED_TOPICS}


@api.get("/synth")
def api_synth():
    return {
        "noted": [_row(r) for r in con.execute("SELECT * FROM papers WHERE note_path IS NOT NULL ORDER BY title")],
        "candidates": [_row(r) for r in con.execute(
            "SELECT * FROM papers WHERE note_path IS NULL AND status!='skip' ORDER BY score DESC LIMIT 30")],
        "syntheses": [_row(r) for r in con.execute("SELECT * FROM syntheses ORDER BY title")],
    }


@api.get("/ideas")
def api_ideas():
    return tutor.read_ideas()[::-1]


@api.get("/lessons")
def api_lessons():
    d = ROOT / "tutor" / "lessons"
    files = sorted(d.glob("*.md"), reverse=True)[:12] if d.exists() else []
    return [{"path": str(f.relative_to(ROOT)),
             "title": str(notes.split_front_matter(f.read_text())[0].get("concept") or f.stem)} for f in files]


@api.get("/note")
def api_note(path: str):
    full = (ROOT / path).resolve()
    allowed = [ROOT / d for d in ("library", "synthesis", "products", "tutor", "prototypes")]
    if full.suffix != ".md" or not any(full.is_relative_to(a.resolve()) for a in allowed) or not full.exists():
        raise HTTPException(404, "note not found")
    fm, body = notes.split_front_matter(full.read_text())
    return {"path": path, "fm": fm, "html": render_md(body)}


@api.get("/search")
def api_search_full(q: str = ""):
    notes_hits, papers = [], []
    if q.strip():
        fq = _fts_query(q)
        if fq:
            notes_hits = [_row(r) for r in con.execute(
                "SELECT path, title, snippet(notes_fts, 2, '<mark>', '</mark>', ' … ', 20) AS snip "
                "FROM notes_fts WHERE notes_fts MATCH ? ORDER BY rank LIMIT 20", (fq,))]
        papers = [_row(p) for _, p in rank.related(con, q, k=15, noted_only=False)]
    return {"notes": notes_hits, "papers": papers}


app.include_router(api)

# ---- React build (frontend/dist) at /app; client-side routes fall back to index.html ----
DIST = ROOT / "frontend" / "dist"


@app.get("/app", include_in_schema=False)
@app.get("/app/{rest:path}", include_in_schema=False)
def spa(rest: str = ""):
    if not (DIST / "index.html").exists():
        return HTMLResponse("<h1>React UI not built yet</h1><p>Run <code>cd frontend && npm install && npm run build"
                            "</code>, then reload.</p>", status_code=503)
    f = (DIST / rest).resolve()
    if rest and f.is_file() and f.is_relative_to(DIST.resolve()):
        return FileResponse(f)
    return FileResponse(DIST / "index.html")
