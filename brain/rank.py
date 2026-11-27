"""Daily 'must know' ranking: relevance + momentum + novelty + gap-fit. No LLM, no network."""
from __future__ import annotations

import datetime as dt
import math

from brain import config, tutor
from brain.config import TUTOR
from brain.textsim import TfIdf, cos, top_overlap


def paper_text(p) -> str:
    return f"{p['title']} {p['title']} {p['abstract'] or ''}"


def rank(con) -> int:
    cfg = config.load()
    w = cfg["ranking"]["weights"]
    since = (dt.datetime.now() - dt.timedelta(days=cfg["ranking"]["recent_days"])).isoformat()
    cands = con.execute("SELECT * FROM papers WHERE status='new' AND fetched_at>=?", (since,)).fetchall()
    if not cands:
        return 0
    notes = [r["body"] for r in con.execute("SELECT body FROM notes_fts WHERE path LIKE 'library/%'")]
    profile = cfg.get("interests", "")
    lp = TUTOR / "learner_profile.md"
    if lp.exists():
        profile += "\n" + lp.read_text()
    gaps = " ".join(r["concept"] for r in tutor.read_mastery() if r["level"] <= 1)

    tf = TfIdf([paper_text(p) for p in cands] + notes)
    pv = {p["id"]: tf.vec(paper_text(p)) for p in cands}
    prof_v, gap_v = tf.vec(profile), tf.vec(gaps)
    note_vs = [tf.vec(n) for n in notes]

    raw = {}
    for p in cands:
        v = pv[p["id"]]
        rel = cos(v, prof_v)
        mom = math.log1p(p["hf_upvotes"] or 0) + 0.5 * math.log1p(p["citations"] or 0) + (0.7 if p["code_repo"] else 0)
        nov = 1 - max((cos(v, n) for n in note_vs), default=0.0)
        gap = cos(v, gap_v)
        raw[p["id"]] = (rel, mom, nov, gap)
    mx = [max(x[i] for x in raw.values()) or 1.0 for i in range(4)]
    for p in cands:
        rel, mom, nov, gap = raw[p["id"]]
        score = (w["relevance"] * rel / mx[0] + w["momentum"] * mom / mx[1]
                 + w["novelty"] * nov + w["gap"] * gap / mx[3])
        reasons = []
        hits = top_overlap(pv[p["id"]], prof_v)
        if hits:
            reasons.append("matches your interests: " + ", ".join(hits))
        if p["hf_upvotes"]:
            reasons.append(f"{p['hf_upvotes']} HF upvotes")
        if p["citations"]:
            reasons.append(f"{p['citations']} citations")
        if p["code_repo"]:
            reasons.append("has code")
        if note_vs and nov > 0.85:
            reasons.append("new territory for your library")
        g = top_overlap(pv[p["id"]], gap_v, 2)
        if g and gap / mx[3] > 0.5:
            reasons.append("fills your gap: " + ", ".join(g))
        con.execute("UPDATE papers SET score=?, reasons=? WHERE id=?", (round(score, 4), " · ".join(reasons), p["id"]))
    con.commit()
    return len(cands)


def related(con, text: str, exclude: str = "", k: int = 5, noted_only: bool = True) -> list:
    q = "SELECT * FROM papers WHERE note_path IS NOT NULL" if noted_only else "SELECT * FROM papers"
    pool = [p for p in con.execute(q).fetchall() if p["id"] != exclude]
    if not pool:
        return []
    tf = TfIdf([paper_text(p) for p in pool] + [text])
    qv = tf.vec(text)
    scored = sorted(((cos(qv, tf.vec(paper_text(p))), p) for p in pool), key=lambda t: -t[0])
    return [(round(s, 3), p) for s, p in scored[:k] if s > 0.05]
