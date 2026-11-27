"""Local web UI. Bound to 127.0.0.1 only. Never calls an LLM API."""
from __future__ import annotations

import threading
from pathlib import Path

import markdown as md
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from brain import config, db, notes, pipeline, prompts, rank, roadmap, trends, tutor
from brain.config import ROOT
from brain.ingest_answer import IngestError, ingest

app = FastAPI(title="Research Brain")
app.mount("/static", StaticFiles(directory=str(Path(__file__).parent / "static")), name="static")
T = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
con = db.connect()
lock = threading.Lock()
state = {"fetching": False, "log": []}


def render_md(text: str) -> str:
    return md.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])


T.env.filters["md"] = render_md


def page(request: Request, name: str, **ctx):
    ctx.update(
        request=request,
        active=name.removesuffix(".html"),
        due_count=len(tutor.due_today()),
        state=state,
    )
    return T.TemplateResponse(request, name, ctx)


@app.get("/", response_class=HTMLResponse)
def today(request: Request):
    k = config.load()["ranking"]
    rows = con.execute("SELECT * FROM papers WHERE status='new' ORDER BY score DESC LIMIT ?",
                       (k["top_k"] + k["skim_k"],)).fetchall()
    return page(request, "today.html", top=rows[:k["top_k"]], skim=rows[k["top_k"]:],
                due=tutor.due_today()[:3], last_fetch=db.get_meta(con, "last_fetch", "never"),
                n_papers=con.execute("SELECT count(*) FROM papers").fetchone()[0],
                n_notes=con.execute("SELECT count(*) FROM papers WHERE note_path IS NOT NULL").fetchone()[0],
                rm=roadmap.build_roadmap())


def _run_fetch():
    state["fetching"], state["log"] = True, []
    try:
        with lock:
            pipeline.fetch_all(con, log=state["log"].append)
    except Exception as e:
        state["log"].append(f"error: {e}")
    finally:
        state["fetching"] = False


@app.post("/fetch")
def fetch_now():
    if not state["fetching"]:
        threading.Thread(target=_run_fetch, daemon=True).start()
    return RedirectResponse("/", 303)


@app.get("/fetch/status")
def fetch_status():
    return JSONResponse(state)


@app.post("/add")
def add_paper(request: Request, ref: str = Form(...)):
    try:
        with lock:
            pid = pipeline.add(con, ref)
            rank.rank(con)
    except Exception as e:
        return page(request, "message.html", title="Could not add paper", body=str(e))
    return RedirectResponse(f"/paper/{pid}", 303)


@app.post("/status/{pid:path}")
def set_status(pid: str, status: str = Form(...)):
    if status not in ("new", "skim", "skip", "deep"):
        raise HTTPException(400)
    with lock:
        con.execute("UPDATE papers SET status=? WHERE id=?", (status, pid))
        con.commit()
    return RedirectResponse("/", 303)


@app.get("/paper/{pid:path}", response_class=HTMLResponse)
def paper(request: Request, pid: str):
    p = db.get_paper(con, pid)
    if not p:
        raise HTTPException(404, "unknown paper")
    note_html, fm = "", {}
    if p["note_path"] and (ROOT / p["note_path"]).exists():
        fm, body = notes.split_front_matter((ROOT / p["note_path"]).read_text())
        note_html = render_md(body)
    rel = rank.related(con, f"{p['title']} {p['abstract'] or ''}", exclude=pid, k=6, noted_only=False)
    links = con.execute("SELECT * FROM links WHERE src=? OR dst=?", (pid, pid)).fetchall()
    concepts = con.execute("SELECT c.* FROM paper_concept pc JOIN concepts c ON c.key=pc.concept WHERE pc.paper_id=?",
                           (pid,)).fetchall()
    return page(request, "paper.html", p=p, note_html=note_html, fm=fm, related=rel, links=links, concepts=concepts)


def prompt_page(request, title, parts, hint=""):
    full_prompt = prompts.combine_parts(parts)
    return page(request, "prompt.html", title=title, parts=parts, full_prompt=full_prompt, hint=hint)


@app.get("/prompt/deep/{pid:path}", response_class=HTMLResponse)
def prompt_deep(request: Request, pid: str):
    p = db.get_paper(con, pid)
    if not p:
        raise HTTPException(404)
    try:
        text, kind = pipeline.fulltext(con, pid)
    except Exception as e:
        text, kind = f"# {p['title']}\n\n## Abstract\n{p['abstract']}", f"abstract-only (full text failed: {e})"
    text = prompts.trim_sections(text, config.load()["prompts"]["max_paper_chars"])
    rel = rank.related(con, f"{p['title']} {p['abstract'] or ''}", exclude=pid, k=5)
    parts = prompts.deep_dive(p, text, kind, rel)
    return prompt_page(request, f"Deep-dive: {p['title']}", parts,
                       f"Full text source: {kind}. {len(text):,} chars after trimming related-work/references.")


@app.get("/synth", response_class=HTMLResponse)
def synth(request: Request):
    noted = con.execute("SELECT * FROM papers WHERE note_path IS NOT NULL ORDER BY title").fetchall()
    recent = con.execute("SELECT * FROM papers WHERE note_path IS NULL AND status!='skip' ORDER BY score DESC LIMIT 30").fetchall()
    syns = con.execute("SELECT * FROM syntheses ORDER BY title").fetchall()
    return page(request, "synth.html", noted=noted, recent=recent, syns=syns)


@app.post("/prompt/synth", response_class=HTMLResponse)
async def prompt_synth(request: Request):
    form = await request.form()
    ids = form.getlist("ids")
    title = (form.get("title") or "").strip() or "Synthesis"
    if not 2 <= len(ids) <= 4:
        return page(request, "message.html", title="Pick 2 to 4 papers", body="Go back and select 2-4 papers.")
    papers = [db.get_paper(con, i) for i in ids]
    texts = {}
    for p in papers:
        if p["note_path"] and (ROOT / p["note_path"]).exists():
            texts[p["id"]] = notes.split_front_matter((ROOT / p["note_path"]).read_text())[1][:25000]
        else:
            texts[p["id"]] = f"(not yet deep-dived; abstract only)\n{p['abstract'] or ''}"
    return prompt_page(request, f"Synthesis: {title}", prompts.synthesis(papers, texts, title),
                       "Papers you deep-dived contribute their full notes; others contribute only abstracts.")


@app.get("/prompt/quiz/{pid:path}", response_class=HTMLResponse)
def prompt_quiz(request: Request, pid: str):
    p = db.get_paper(con, pid)
    material = f"{p['title']}\n{p['abstract'] or ''}"
    if p["note_path"] and (ROOT / p["note_path"]).exists():
        material = (ROOT / p["note_path"]).read_text()[:40000]
    return prompt_page(request, f"Quiz: {p['title']}", prompts.quiz(p, material))


@app.get("/tutor", response_class=HTMLResponse)
def tutor_page(request: Request):
    due, done = tutor.read_reviews()
    due.sort(key=lambda r: r["due"])
    return page(request, "tutor.html", due_now=tutor.due_today(), upcoming=[r for r in due if r["due"] > tutor.today()][:20],
                mastery=sorted(tutor.read_mastery(), key=lambda r: (r["level"], r["concept"])), done=done[-10:][::-1])


@app.post("/review/{index}")
def review_grade(index: int, grade: str = Form(...)):
    if grade not in ("again", "good", "easy"):
        raise HTTPException(400)
    tutor.grade_review(index, grade)
    return RedirectResponse("/tutor", 303)


@app.post("/prompt/grade", response_class=HTMLResponse)
def prompt_grade(request: Request, concept: str = Form(...), teachback: str = Form(...)):
    hits = con.execute("SELECT path, body FROM notes_fts WHERE notes_fts MATCH ? LIMIT 3",
                       (_fts_query(concept),)).fetchall() if _fts_query(concept) else []
    material = "\n\n".join(h["body"][:10000] for h in hits) or "(no notes yet: use your general knowledge)"
    return prompt_page(request, f"Grade my teach-back: {concept}", prompts.grade(concept, teachback, material))


@app.post("/ingest", response_class=HTMLResponse)
def ingest_post(request: Request, answer: str = Form(...)):
    try:
        with lock:
            res = ingest(con, answer)
    except IngestError as e:
        return page(request, "ingest_error.html", problems=e.problems, answer=answer)
    return page(request, "ingest_ok.html", res=res)


@app.get("/note", response_class=HTMLResponse)
def note(request: Request, path: str):
    full = (ROOT / path).resolve()
    allowed = [ROOT / d for d in ("library", "synthesis", "products", "tutor", "prototypes")]
    if full.suffix != ".md" or not any(full.is_relative_to(a.resolve()) for a in allowed) or not full.exists():
        raise HTTPException(404)
    fm, body = notes.split_front_matter(full.read_text())
    return page(request, "note.html", path=path, fm=fm, html=render_md(body))


def _fts_query(q: str) -> str:
    words = [w for w in "".join(c if c.isalnum() else " " for c in q).split() if len(w) > 1]
    return " OR ".join(f'"{w}"' for w in words)


@app.get("/search", response_class=HTMLResponse)
def search(request: Request, q: str = ""):
    notes_hits, papers = [], []
    if q.strip():
        fq = _fts_query(q)
        if fq:
            notes_hits = con.execute("SELECT path, title, snippet(notes_fts, 2, '<mark>', '</mark>', ' … ', 20) AS snip "
                                     "FROM notes_fts WHERE notes_fts MATCH ? ORDER BY rank LIMIT 20", (fq,)).fetchall()
        papers = [p for _, p in rank.related(con, q, k=15, noted_only=False)]
    return page(request, "search.html", q=q, notes_hits=notes_hits, papers=papers)


@app.get("/graph", response_class=HTMLResponse)
def graph(request: Request):
    return page(request, "graph.html")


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


@app.get("/ideas", response_class=HTMLResponse)
def ideas(request: Request):
    return page(request, "ideas.html", ideas=tutor.read_ideas()[::-1])


@app.get("/roadmap", response_class=HTMLResponse)
def roadmap_page(request: Request):
    return page(request, "roadmap.html", rm=roadmap.build_roadmap())


@app.post("/roadmap/level")
def roadmap_set_level(concept: str = Form(...), level: int = Form(...)):
    tutor.update_mastery(concept, level=max(0, min(4, level)), evidence="updated from roadmap")
    with lock:
        notes.index_all(con)
    return RedirectResponse("/roadmap", 303)


@app.get("/prompt/learn/{slug}", response_class=HTMLResponse)
def prompt_learn(request: Request, slug: str):
    stage, node = roadmap.find_node(slug)
    if not node:
        raise HTTPException(404, "unknown roadmap concept")
    return prompt_page(
        request,
        f"Learn from first principles: {node['concept']}",
        prompts.learn_concept(node, stage),
        f"{stage['title']} · Target mastery: L{node['target_level']}",
    )


@app.get("/trends", response_class=HTMLResponse)
def trends_page(request: Request, q: str = "", source: str = "all", days: int = 180):
    data = {"query": "", "items": [], "themes": [], "errors": [], "stats": {}}
    if q.strip():
        with lock:
            data = trends.explore_topic(con, q.strip(), source_mode=source, days_back=days)
    return page(
        request,
        "trends.html",
        q=q.strip(),
        source=source,
        days=days,
        data=data,
        suggestions=trends.SUGGESTED_TOPICS,
    )


@app.post("/prompt/trends", response_class=HTMLResponse)
def prompt_trends(request: Request, q: str = Form(...), source: str = Form("all"), days: int = Form(180)):
    with lock:
        data = trends.explore_topic(con, q.strip(), source_mode=source, days_back=days)
    if not data["items"]:
        return page(request, "message.html", title="No papers found", body=f"No results found for '{q}'. Try broader keywords.")
    return prompt_page(
        request,
        f"Trends & breakthroughs synthesis: {data['query']}",
        prompts.trends_digest(data["query"], data["items"]),
        f"Synthesizing top {min(12, len(data['items']))} papers across arXiv, OpenAlex & your library.",
    )
