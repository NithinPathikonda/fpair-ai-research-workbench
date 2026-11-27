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
    assert len(parts) > 2 and "PART 1/" in parts[0] and "type: deep_dive" in parts[0]
    combined = prompts.combine_parts(parts)
    assert "Reply only 'received" not in combined and "type: deep_dive" in combined and "x" * 5000 in combined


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
    assert "type: grade" in learn_parts[0] and node["concept"] in learn_parts[0]

    tr = trends.explore_topic(con, "bayesian optimization", source_mode="local")
    assert tr["stats"]["total"] == 1
    assert tr["items"][0]["id"] == "arxiv:2611.00001"
    td_parts = prompts.trends_digest("bayesian optimization", tr["items"])
    assert "type: synthesis" in td_parts[0]

    monkeypatch.setattr(web_app, "con", con)
    client = TestClient(web_app.app)
    for url in ("/", "/roadmap", "/prompt/learn/attention-softmax", "/trends",
                "/trends?q=bayesian&source=local", "/synth", "/tutor", "/ideas", "/graph", "/static/app.css"):
        r = client.get(url)
        assert r.status_code == 200, f"{url} returned {r.status_code}"
    assert "Stage 0" in client.get("/roadmap").text
    assert "Bayesian Optimization with LLM Priors" in client.get("/trends?q=bayesian&source=local").text
