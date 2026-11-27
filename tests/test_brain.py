"""Smoke tests. All file writes are redirected to a temp workspace; no network."""
import shutil
from pathlib import Path

import pytest

from brain import db, ingest_answer, notes, prompts, rank, tutor
from brain.fetchers import arxiv

REPO = Path(__file__).resolve().parent.parent

ATOM = """<feed xmlns="http://www.w3.org/2005/Atom"><entry>
<id>http://arxiv.org/abs/2611.00001v2</id><title>Bayesian Optimization with
 LLM Priors</title><summary>We use bayesian optimization and surrogate models. Code: https://github.com/x/bo-llm.</summary>
<published>2026-11-20T00:00:00Z</published><author><name>A. Researcher</name></author>
<category term="cs.LG"/></entry></feed>"""

ANSWER = """Sure! Here is the deep-dive:
```markdown
---
type: deep_dive
paper_id: "arxiv:2611.00001"
title: "Bayesian Optimization with LLM Priors"
domain: ai_ml_core
concepts: ["bayesian optimization", "llm priors"]
review_questions:
  - {q: "Why do LLM priors help when N<20?", a: "They shrink the search space before data exists.", concept: "llm priors"}
idea:
  name: "Formulation copilot"
  knowledge: "k"
  tech: "t"
  money: "m"
  verdict: build
  cheapest_test: "replay 30 historical lab runs"
  why: "small-data labs"
links: []
---
# Core bet
""" + "Explanation. " * 40 + "\n```"


@pytest.fixture()
def ws(tmp_path, monkeypatch):
    for d in ("library/ai_ml_core", "library/domain_applications", "synthesis", "tutor", "products"):
        (tmp_path / d).mkdir(parents=True)
    for f in ("mastery_map.md", "review_queue.md", "idea_graveyard.md"):
        shutil.copy(REPO / "tutor" / f, tmp_path / "tutor" / f)
    patches = {
        "ROOT": tmp_path, "LIB_CORE": tmp_path / "library/ai_ml_core",
        "LIB_DOMAIN": tmp_path / "library/domain_applications", "SYNTH": tmp_path / "synthesis", "TUTOR": tmp_path / "tutor"}
    for mod in (ingest_answer, notes):
        for k, v in patches.items():
            if hasattr(mod, k):
                monkeypatch.setattr(mod, k, v)
    monkeypatch.setattr(tutor, "MASTERY", tmp_path / "tutor/mastery_map.md")
    monkeypatch.setattr(tutor, "REVIEWS", tmp_path / "tutor/review_queue.md")
    monkeypatch.setattr(tutor, "IDEAS", tmp_path / "tutor/idea_graveyard.md")
    con = db.connect(":memory:")
    for p in arxiv._parse(ATOM):
        db.upsert_paper(con, p)
    con.commit()
    return tmp_path, con


def test_arxiv_parse():
    p = arxiv._parse(ATOM)[0]
    assert p["id"] == "arxiv:2611.00001" and p["title"] == "Bayesian Optimization with LLM Priors"
    assert p["code_repo"] == "https://github.com/x/bo-llm"


def test_dair_ai_parse():
    from brain.fetchers import dair_ai
    sample_table = """## Top AI Papers of the Week (November 16 - November 22) - 2026
| **Paper**  | **Links** |
| ------------- | ------------- |
| 1) **Self-Improvement Memory** - Harness optimization is studied. | [Paper](https://academy.dair.ai/papers/self-improvement-2611.18856), [Tweet](https://x.com/omarsar0/status/1) |
"""
    # Test parser regex logic
    matches = list(dair_ai.ROW_RE.finditer(sample_table))
    assert len(matches) == 1
    assert matches[0].group(1) == "Self-Improvement Memory"
    aid = dair_ai.ARXIV_RE.search(matches[0].group(3)).group(1)
    assert aid == "2611.18856"


def test_ingest_roundtrip(ws):
    root, con = ws
    res = ingest_answer.ingest(con, ANSWER)
    note = root / res["path"]
    assert note.exists() and res["path"].startswith("library/ai_ml_core/")
    assert con.execute("SELECT status FROM papers WHERE id='arxiv:2611.00001'").fetchone()[0] == "deep"
    assert con.execute("SELECT count(*) FROM paper_concept").fetchone()[0] == 2
    due, _ = tutor.read_reviews()
    assert any("LLM priors" in r["question"] for r in due)
    assert tutor.read_ideas()[0]["verdict"] == "BUILD"
    assert any(r["concept"] == "bayesian optimization" and r["level"] >= 1 for r in tutor.read_mastery())
    # rebuild from files alone gives the same graph
    con.execute("DELETE FROM paper_concept")
    notes.index_all(con)
    assert con.execute("SELECT count(*) FROM paper_concept").fetchone()[0] == 2


def test_ingest_rejects_bad_answer(ws):
    _, con = ws
    with pytest.raises(ingest_answer.IngestError) as e:
        ingest_answer.ingest(con, "just some prose, no front matter")
    assert "front matter" in e.value.problems[0]
    bad = ANSWER.replace("verdict: build", "verdict: build | watch | skip")
    with pytest.raises(ingest_answer.IngestError):
        ingest_answer.ingest(con, bad)

    # unquoted markdown *bold*, '* ' bullets, unindented idea subkeys, or colons in YAML values should auto-repair cleanly
    tricky = ANSWER.replace('title: "Bayesian Optimization with LLM Priors"',
                            'title: *Bayesian* Optimization: LLM Priors')
    tricky = tricky.replace('  - {q:', '* {q:').replace('  name:', 'name:').replace('  verdict:', 'verdict:')
    res_tricky = ingest_answer.ingest(con, tricky)
    assert res_tricky["path"].startswith("library/ai_ml_core/")
    assert any("idea logged:" in m for m in res_tricky["messages"])


def test_review_grading(ws):
    tutor.add_reviews([{"q": "What is a GP?", "a": "a distribution over functions", "concept": "gp"}])
    tutor.grade_review(0, "good")
    due, done = tutor.read_reviews()
    assert due[0]["step"] == 1 and done


def test_rank_and_prompt_parts(ws, monkeypatch):
    _, con = ws
    assert rank.rank(con) == 1
    p = db.get_paper(con, "arxiv:2611.00001")
    assert p["score"] > 0 and "has code" in p["reasons"]
    monkeypatch.setattr(prompts, "load", lambda: {"prompts": {"max_chars_per_part": 5000}})
    parts = prompts.deep_dive(p, "x" * 12000, "tex", [])
    assert len(parts) > 2 and "PART 1/" in parts[0]
    # the output format must be the LAST thing the model reads, in split and combined form
    assert "type: deep_dive" not in parts[0] and "type: deep_dive" in parts[-1]
    combined = prompts.combine_parts(parts)
    assert "Reply only 'received" not in combined and "x" * 5000 in combined
    assert combined.index("type: deep_dive") > combined.rindex("x" * 100)
    assert combined.index("TASK: DEEP-DIVE") < combined.index("x" * 100)


def test_roadmap_and_trends_and_web_routes(ws, monkeypatch):
    from fastapi.testclient import TestClient
    from brain import roadmap, trends
    from brain.web import app as web_app

    _, con = ws
    rm = roadmap.build_roadmap()
    assert len(rm["stages"]) >= 4 and rm["total"] >= 10
    stage, node = roadmap.find_node("attention-softmax")
    assert stage and node
    learn_parts = prompts.learn_concept(node, stage)
    assert "type: lesson" in learn_parts[0] and node["concept"] in learn_parts[0]

    tr = trends.explore_topic(con, "bayesian optimization", source_mode="local")
    assert tr["stats"]["total"] == 1
    assert tr["items"][0]["id"] == "arxiv:2611.00001"
    td_parts = prompts.trends_digest("bayesian optimization", tr["items"])
    assert "type: synthesis" in td_parts[0]

    monkeypatch.setattr(web_app, "con", con)
    client = TestClient(web_app.app)
    r_root = client.get("/", follow_redirects=False)
    assert r_root.status_code == 302 and r_root.headers["location"] == "/app"
    for url in ("/api/v1/today", "/api/v1/roadmap", "/api/v1/prompt/learn?slug=attention-softmax",
                "/api/v1/trends", "/api/v1/trends?q=bayesian&source=local",
                "/api/v1/synth", "/api/v1/tutor", "/api/v1/ideas", "/api/graph", "/api/search?q=bayesian"):
        r = client.get(url)
        assert r.status_code == 200, f"{url} returned {r.status_code}"
    assert "Stage 0" in client.get("/api/v1/roadmap").text
    assert "Bayesian Optimization with LLM Priors" in client.get("/api/v1/trends?q=bayesian&source=local").text

    assert client.get("/api/v1/prompt/quiz?id=nope").status_code == 404
    from brain import pipeline

    def offline(*_a, **_k):
        raise RuntimeError("offline")
    monkeypatch.setattr(pipeline, "fulltext", offline)  # tests stay offline; falls back to the abstract
    r = client.post("/api/v1/prompt/ask", json={"question": "Why does bayesian optimization need a surrogate?",
                                                "topic": "bayesian optimization", "paper": "arxiv:2611.00001"})
    assert r.status_code == 200 and "CLEAR MY CONFUSION" in r.json()["full"] and "type: lesson" in r.json()["full"]


def test_clean_latex():
    tex = r"""\documentclass{article}
\usepackage{amsmath}
\newcommand{\method}{AbstainNet\xspace}
\newcommand\todo[1]{{\color{red}#1}}
\title{Agents That Stop}
\begin{document}
\maketitle
\begin{abstract}We study abstention.\end{abstract}
\section{Method}
% a private comment
\method{} beats baselines \citep{foo,bar} (see Fig.~\ref{fig:1}).
\begin{figure}[t]\centering\includegraphics[width=\linewidth]{a.pdf}\caption{Overview of \method.}\label{fig:1}\end{figure}
\begin{tikzpicture}\draw (0,0) -- (1,1);\end{tikzpicture}
\end{document}
\bibliography{refs}"""
    out = prompts.clean_latex(tex)
    assert out.startswith("# Agents That Stop")
    assert "usepackage" not in out and "private comment" not in out and "tikz" not in out and "refs" not in out
    assert "AbstainNet beats baselines [cite]" in out and "[ref]" in out
    assert "[Figure: Overview of AbstainNet.]" in out and "## Method" in out
    assert prompts.clean_latex("plain pdf text, 5% better") == "plain pdf text, 5% better"


LESSON = """---
type: lesson
concept: "Bayesian optimization"
concepts: ["bayesian optimization"]
review_questions:
  - {q: "What does the acquisition function trade off?", a: "exploration vs exploitation", concept: "bayesian optimization"}
---
""" + "Lesson body. " * 40


def test_lesson_never_lowers_mastery(ws):
    root, con = ws
    tutor.update_mastery("Bayesian optimization", level=3, evidence="coded a GP")
    res = ingest_answer.ingest(con, LESSON)
    assert res["path"].startswith("tutor/lessons/") and (root / res["path"]).exists()
    lvl = {r["concept"].lower(): r["level"] for r in tutor.read_mastery()}
    assert lvl["bayesian optimization"] == 3
    # lessons are indexed, so they feed search and future prompts
    assert con.execute("SELECT count(*) FROM notes_fts WHERE path LIKE 'tutor/lessons/%'").fetchone()[0] == 1


def test_grade_review_by_question_survives_reorder(ws):
    tutor.add_reviews([{"q": "Q one", "a": "a"}, {"q": "Q two", "a": "b"}])
    assert tutor.grade_review(0, "good", question="Q two")
    due, done = tutor.read_reviews()
    assert "Q two" in done[-1] and next(r for r in due if r["question"] == "Q one")["step"] == 0
    assert not tutor.grade_review(0, "good", question="gone")


def test_react_api_and_spa(ws, monkeypatch):
    from fastapi.testclient import TestClient
    from brain.web import app as web_app

    root, con = ws
    monkeypatch.setattr(web_app, "con", con)
    monkeypatch.setattr(web_app, "ROOT", root)
    monkeypatch.setattr(web_app, "DIST", root / "frontend" / "dist")
    c = TestClient(web_app.app)
    pid = "arxiv:2611.00001"

    for u in ("/api/v1/today", "/api/v1/meta", "/api/v1/tutor", "/api/v1/roadmap", "/api/v1/synth", "/api/v1/ideas",
              "/api/v1/lessons", "/api/v1/trends", f"/api/v1/paper?id={pid}", "/api/v1/search?q=bayesian",
              "/api/v1/prompt/learn?slug=attention-softmax", f"/api/v1/prompt/deep?id={pid}"):
        r = c.get(u)
        assert r.status_code == 200, f"{u} -> {r.status_code} {r.text[:200]}"
    assert c.get("/api/v1/paper?id=nope").status_code == 404
    deep = c.get(f"/api/v1/prompt/deep?id={pid}").json()
    assert deep["full"].index("TASK: DEEP-DIVE") < deep["full"].index("type: deep_dive")  # format rules last

    # status mutation + optimistic-UI contract
    assert c.post("/api/v1/status", json={"id": pid, "status": "skip"}).json()["status"] == "skip"
    assert c.post("/api/v1/status", json={"id": pid, "status": "bogus"}).status_code == 400
    c.post("/api/v1/status", json={"id": pid, "status": "new"})

    # ingest: bad answer -> 422 with problems (draft is kept client-side); good answer -> saved + reflected everywhere
    bad = c.post("/api/v1/ingest", json={"answer": "no header"})
    assert bad.status_code == 422 and bad.json()["ok"] is False and bad.json()["problems"]
    good = c.post("/api/v1/ingest", json={"answer": ANSWER}).json()
    assert good["ok"] and good["path"].startswith("library/ai_ml_core/")
    assert c.get(f"/api/v1/paper?id={pid}").json()["note_html"]
    assert c.get("/api/v1/ideas").json()[0]["verdict"] == "BUILD"
    q = c.get("/api/v1/tutor").json()
    assert q["upcoming"] and not q["due_now"]  # scheduled for tomorrow

    # review by question text
    tutor.add_reviews([{"q": "Due card?", "a": "yes"}])
    due, done = tutor.read_reviews()
    due[-1]["due"] = "2000-01-01"; tutor.write_reviews(due, done)
    assert c.get("/api/v1/tutor").json()["due_now"][0]["question"] == "Due card?"
    assert c.post("/api/v1/review", json={"question": "Due card?", "grade": "good"}).json()["ok"]
    assert not c.get("/api/v1/tutor").json()["due_now"]

    # roadmap level
    assert c.post("/api/v1/roadmap/level", json={"concept": "Vectors, matrices & tensor shapes", "level": 2}).json()["level"] == 2

    # SPA: 503 hint until built, then index.html for client-side routes and real files for assets
    assert c.get("/app").status_code == 503
    (root / "frontend" / "dist" / "assets").mkdir(parents=True)
    (root / "frontend" / "dist" / "index.html").write_text("<html>spa</html>")
    (root / "frontend" / "dist" / "assets" / "a.js").write_text("console.log(1)")
    assert "spa" in c.get("/app/paper").text and "spa" in c.get("/app/prompt/deep").text
    assert c.get("/app/assets/a.js").text == "console.log(1)"
    for evil in ("..%2f..%2f..%2fetc/passwd", "%2e%2e/%2e%2e/%2e%2e/etc/passwd"):  # encoded traversal never escapes dist
        r = c.get(f"/app/{evil}")
        assert "root:" not in r.text, evil
