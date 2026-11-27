"""Tutor memory living in plain Markdown: mastery map, spaced review queue, idea ledger."""
from __future__ import annotations

import datetime as dt
import re

from brain.config import TUTOR

MASTERY = TUTOR / "mastery_map.md"
REVIEWS = TUTOR / "review_queue.md"
IDEAS = TUTOR / "idea_graveyard.md"
LADDER = [1, 3, 7, 21, 60, 120]  # days; spaced repetition steps


def today() -> str:
    return dt.date.today().isoformat()


def _key(s: str) -> str:
    return " ".join(s.lower().split())


# ---------------- mastery map ----------------
MASTERY_HEADER = """# Mastery Map
Levels: 0 unseen · 1 recognize · 2 explain · 3 derive/implement · 4 critique & apply to product
Tutor updates after each session. Evidence column = what the user actually did.

| Concept | Level | Evidence (derived/coded/taught-back) | Last touched | Linked papers |
|---|---|---|---|---|
"""


def read_mastery() -> list[dict]:
    rows = []
    if not MASTERY.exists():
        return rows
    for line in MASTERY.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|") or len(cells) < 5 or cells[0] in ("Concept", "") or set(cells[0]) <= set("-: "):
            continue
        try:
            level = int(cells[1] or 0)
        except ValueError:
            level = 0
        rows.append({"concept": cells[0], "level": level, "evidence": cells[2], "touched": cells[3], "papers": cells[4]})
    return rows


def write_mastery(rows: list[dict]) -> None:
    body = "".join(f"| {r['concept']} | {r['level']} | {r['evidence']} | {r['touched']} | {r['papers']} |\n" for r in rows)
    MASTERY.write_text(MASTERY_HEADER + body)


def update_mastery(concept: str, level: int | None = None, evidence: str = "", paper: str = "",
                   min_level: int | None = None) -> None:
    rows = read_mastery()
    row = next((r for r in rows if _key(r["concept"]) == _key(concept)), None)
    if row is None:
        row = {"concept": concept.strip(), "level": 0, "evidence": "", "touched": "", "papers": ""}
        rows.append(row)
    if level is not None:
        row["level"] = max(0, min(4, int(level)))
    if min_level is not None:
        row["level"] = max(row["level"], min_level)
    if evidence:
        ev = evidence.replace("|", "/").replace("\n", " ")[:160]
        row["evidence"] = f"{row['evidence']}; {ev}".strip("; ")[-300:]
    if paper and paper not in row["papers"]:
        row["papers"] = f"{row['papers']}, {paper}".strip(", ")
    row["touched"] = today()
    write_mastery(rows)


# ---------------- review queue ----------------
REVIEW_HEADER = """# Spaced Review Queue
Format: `- [ ] DUE | sSTEP | concept | question || answer` — steps follow +1, +3, +7, +21, +60, +120 days.
The UI (Tutor page) grades these; you can also edit by hand.

"""
DUE_RE = re.compile(r"^- \[ \] (\d{4}-\d\d-\d\d) \| (?:s(\d+) \| )?(.*?) \| (.*)$")


def read_reviews() -> tuple[list[dict], list[str]]:
    due, done = [], []
    if not REVIEWS.exists():
        return due, done
    section = None
    for line in REVIEWS.read_text().splitlines():
        if line.startswith("## "):
            section = line[3:].strip().lower()
            continue
        m = DUE_RE.match(line)
        if m:
            q, _, a = m.group(4).partition(" || ")
            due.append({"due": m.group(1), "step": int(m.group(2) or 0), "concept": m.group(3),
                        "question": q.strip(), "answer": a.strip()})
        elif section and section.startswith("done") and line.startswith("- [x]"):
            done.append(line)
    return due, done


def write_reviews(due: list[dict], done: list[str]) -> None:
    due = sorted(due, key=lambda r: r["due"])
    lines = [f"- [ ] {r['due']} | s{r['step']} | {r['concept']} | {r['question']}"
             + (f" || {r['answer']}" if r.get("answer") else "") for r in due]
    REVIEWS.write_text(REVIEW_HEADER + "## Due\n" + ("\n".join(lines) or "(empty)") + "\n\n## Done log\n"
                       + ("\n".join(done[-500:]) or "(empty)") + "\n")


def _clean(s: str) -> str:
    return " ".join(str(s).replace("|", "/").split())


def add_reviews(items: list[dict], concept_default: str = "general") -> int:
    due, done = read_reviews()
    existing = {_key(r["question"]) for r in due}
    tomorrow = (dt.date.today() + dt.timedelta(days=1)).isoformat()
    n = 0
    for it in items:
        q = _clean(it.get("q") or it.get("question") or "")
        if not q or _key(q) in existing:
            continue
        due.append({"due": tomorrow, "step": 0, "concept": _clean(it.get("concept") or concept_default),
                    "question": q, "answer": _clean(it.get("a") or it.get("answer") or "")})
        existing.add(_key(q))
        n += 1
    write_reviews(due, done)
    return n


def grade_review(index: int, grade: str, question: str | None = None) -> bool:
    """grade: again | good | easy. Index refers to the sorted due list; when `question` is given it wins,
    so a stale page (queue changed in another tab / after an ingest) never grades the wrong card."""
    due, done = read_reviews()
    due.sort(key=lambda r: r["due"])
    if question is not None:
        index = next((i for i, r in enumerate(due) if _key(r["question"]) == _key(question)), -1)
    if not 0 <= index < len(due):
        return False
    r = due[index]
    step = {"again": 0, "good": r["step"] + 1, "easy": r["step"] + 2}[grade]
    step = min(step, len(LADDER) - 1)
    r["step"] = step
    r["due"] = (dt.date.today() + dt.timedelta(days=LADDER[step])).isoformat()
    done.append(f"- [x] {today()} | {r['concept']} | {r['question']} | {grade}")
    write_reviews(due, done)
    return True


def due_today() -> list[tuple[int, dict]]:
    due, _ = read_reviews()
    due.sort(key=lambda r: r["due"])
    return [(i, r) for i, r in enumerate(due) if r["due"] <= today()]


# ---------------- idea ledger ----------------
IDEA_HEADER = """# Idea Ledger (build / watch / skip) — kill bad ideas early
| Date | Idea | Knowledge | Tech | Money | Verdict | Cheapest test | Why |
|---|---|---|---|---|---|---|---|
"""


def add_idea(idea: dict, source: str = "") -> None:
    if not IDEAS.exists():
        IDEAS.write_text(IDEA_HEADER)
    cells = [today(), idea.get("name", "?"), idea.get("knowledge", ""), idea.get("tech", ""), idea.get("money", ""),
             str(idea.get("verdict", "watch")).upper(), idea.get("cheapest_test", ""),
             (idea.get("why", "") + (f" (from {source})" if source else ""))]
    with IDEAS.open("a") as f:
        f.write("| " + " | ".join(_clean(c) for c in cells) + " |\n")


def read_ideas() -> list[dict]:
    if not IDEAS.exists():
        return []
    keys = ["date", "name", "knowledge", "tech", "money", "verdict", "test", "why"]
    out = []
    for line in IDEAS.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 8 and re.match(r"\d{4}-", cells[0]):
            out.append(dict(zip(keys, cells)))
    return out
