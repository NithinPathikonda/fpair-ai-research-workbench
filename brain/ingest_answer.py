"""Parse an LLM answer pasted back by the user, validate it, and file it into the brain."""
from __future__ import annotations

import re

import yaml

from brain import db, notes, tutor
from brain.config import LIB_CORE, LIB_DOMAIN, ROOT, SYNTH, TUTOR


class IngestError(ValueError):
    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


REQUIRED = {"deep_dive": ["paper_id", "concepts"], "synthesis": ["papers", "concepts"],
            "quiz": ["review_questions"], "grade": ["concept", "level"], "lesson": ["concept"]}


def _quote_val(v: str) -> str:
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"') + '"'


IDEA_SUBKEYS = {"name", "knowledge", "tech", "money", "verdict", "cheapest_test", "why"}


def _repair_yaml(raw: str) -> str:
    """Repair common LLM YAML slips: Markdown '* ' bullets, unindented idea subkeys, leading */&/@/` or inner ': '."""
    out = []
    in_idea = False
    for line in raw.splitlines():
        # Convert Markdown '* ' list items into YAML '  - '
        line = re.sub(r"^(\s*)\*\s+", lambda m: (m.group(1) or "  ") + "- ", line)
        # Re-indent idea subkeys if a chat UI stripped leading spaces under 'idea:'
        if re.match(r"^idea:\s*$", line):
            in_idea = True
            out.append(line)
            continue
        if in_idea:
            km = re.match(r"^([A-Za-z0-9_-]+):(\s+.*)?$", line)
            if km and km.group(1) in IDEA_SUBKEYS:
                line = "  " + line
            elif line.strip() and not line.startswith(" "):
                in_idea = False

        m = re.match(r"^(\s*[A-Za-z0-9_-]+:\s+)(.+)$", line)
        if m:
            prefix, val = m.group(1), m.group(2).strip()
            if val and val[0] not in "\"'[{|>" and (val[0] in "*&@`!?%" or ": " in val):
                line = prefix + _quote_val(val)
        else:
            lm = re.match(r"^(\s*-\s+)([*&@`!?%].*)$", line)
            if lm:
                line = lm.group(1) + _quote_val(lm.group(2).strip())
        out.append(line)
    return "\n".join(out)


def extract(text: str) -> tuple[dict, str]:
    t = text.strip().replace("\r\n", "\n")
    # unwrap ```markdown ... ``` fences that chat UIs love to add
    m = re.match(r"^```[a-zA-Z]*\n(.*?)\n```\s*$", t, re.S)
    if m:
        t = m.group(1).strip()
    start = re.search(r"(?m)^---\s*$", t)
    if not start:
        raise IngestError(["No YAML front matter found. The answer must start with a line '---', the YAML keys, then '---'."])
    t = t[start.start():]
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", t, re.S)
    if not m:
        raise IngestError(["Front matter is not closed: add a line containing only '---' after the YAML."])
    raw = m.group(1)
    # LLMs often write `verdict: build | watch | skip` literally or `level: 0-4` — tolerate common slips
    raw = re.sub(r"(?m)^(\s*)```.*$", "", raw)
    try:
        fm = yaml.safe_load(raw)
    except yaml.YAMLError as e:
        try:
            fm = yaml.safe_load(_repair_yaml(raw))
        except yaml.YAMLError:
            mark = f" (line {e.problem_mark.line + 1})" if getattr(e, "problem_mark", None) else ""
            raise IngestError([f"YAML error{mark}: {str(e).splitlines()[0]}. Tip: put text values in double quotes."])
    if not isinstance(fm, dict):
        raise IngestError(["Front matter must be YAML key: value pairs."])
    body = re.sub(r"\n```\s*$", "", m.group(2)).strip()
    body = re.sub(r"^```\s*\n", "", body)  # Gemini sometimes fences only the YAML block
    return fm, body


def validate(fm: dict, body: str) -> list[str]:
    problems = []
    kind = fm.get("type")
    if kind not in REQUIRED:
        return [f"type must be one of {list(REQUIRED)} (got {kind!r})"]
    for k in REQUIRED[kind]:
        if fm.get(k) in (None, "", []):
            problems.append(f"missing '{k}'")
    if kind in ("deep_dive", "synthesis", "lesson") and len(body) < 300:
        problems.append("markdown body is missing or too short (did the model stop early?)")
    if kind == "grade":
        try:
            if not 0 <= int(fm["level"]) <= 4:
                problems.append("level must be 0-4")
        except (TypeError, ValueError, KeyError):
            problems.append("level must be a number 0-4")
    rq = fm.get("review_questions") or []
    if not isinstance(rq, list) or any(not isinstance(q, dict) or not (q.get("q") or q.get("question")) for q in rq):
        problems.append("review_questions must be a list of {q: ..., a: ..., concept: ...}")
    if isinstance(fm.get("idea"), dict):
        v = str(fm["idea"].get("verdict", "")).lower()
        if v not in ("build", "watch", "skip"):
            problems.append("idea.verdict must be exactly one of build / watch / skip")
    return problems


def ingest(con, text: str) -> dict:
    fm, body = extract(text)
    problems = validate(fm, body)
    if problems:
        raise IngestError(problems)
    kind = fm["type"]
    saved, msgs = None, []
    concepts = notes.concept_list(fm)

    if kind == "deep_dive":
        pid = str(fm["paper_id"])
        p = db.get_paper(con, pid)
        title = fm.get("title") or (p["title"] if p else pid)
        fm["title"] = title
        domain = str(fm.get("domain", "")).strip() == "domain_applications" or (
            p is not None and "domain" in (p["categories"] or ""))
        fm["domain"] = "domain_applications" if domain else "ai_ml_core"
        if p and p["url"]:
            fm.setdefault("url", p["url"])
        path = (LIB_DOMAIN if domain else LIB_CORE) / f"{notes.slugify(title)}.md"
        notes.write_note(path, fm, body)
        if not p:
            con.execute("INSERT OR IGNORE INTO papers(id, title, source) VALUES(?,?,?)", (pid, title, "note"))
        con.execute("UPDATE papers SET status='deep', note_path=? WHERE id=?", (str(path.relative_to(ROOT)), pid))
        for c in concepts:
            tutor.update_mastery(c, min_level=1, evidence=f"read deep-dive", paper=pid)
        saved = path
    elif kind == "synthesis":
        title = fm.get("title") or "synthesis"
        path = SYNTH / f"{notes.slugify(title)}_digest.md"
        notes.write_note(path, fm, body)
        for c in concepts:
            tutor.update_mastery(c, min_level=1, evidence="synthesis digest")
        saved = path
    elif kind == "grade":
        concept = str(fm["concept"])
        tutor.update_mastery(concept, level=int(fm["level"]), evidence=str(fm.get("evidence", "teach-back graded")))
        path = TUTOR / "teachbacks" / f"{tutor.today()}-{notes.slugify(concept, 40)}.md"
        notes.write_note(path, fm, body)
        saved = path
        msgs.append(f"mastery for '{concept}' set to {fm['level']}")
    elif kind == "lesson":
        # A lesson means "I studied it", never a grade: it can raise a concept to L1 but never lower it.
        concept = str(fm["concept"])
        tutor.update_mastery(concept, min_level=1, evidence="studied lesson")
        fm.setdefault("title", concept)
        path = TUTOR / "lessons" / f"{tutor.today()}-{notes.slugify(concept, 50)}.md"
        notes.write_note(path, fm, body)
        saved = path
        msgs.append(f"lesson saved; '{concept}' is now at least L1 (do a teach-back on the Tutor page to go higher)")

    rq = fm.get("review_questions") or []
    if rq:
        default = concepts[0] if concepts else str(fm.get("concept") or fm.get("title") or "general")
        n = tutor.add_reviews(rq, default)
        msgs.append(f"{n} review question(s) scheduled for tomorrow")
    if isinstance(fm.get("idea"), dict) and kind in ("deep_dive", "synthesis"):
        tutor.add_idea(fm["idea"], source=str(fm.get("paper_id") or fm.get("title")))
        msgs.append(f"idea logged: {fm['idea'].get('name')} [{str(fm['idea'].get('verdict')).upper()}]")
    notes.index_all(con)
    return {"type": kind, "path": str(saved.relative_to(ROOT)) if saved else None, "messages": msgs}
