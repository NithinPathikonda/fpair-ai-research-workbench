"""Front-matter Markdown notes + `index_all` (rebuild DB-derived tables from files)."""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from brain import tutor
from brain.config import LIB_CORE, LIB_DOMAIN, ROOT, SYNTH, TUTOR

FM = re.compile(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", re.S)


def split_front_matter(text: str) -> tuple[dict, str]:
    m = FM.match(text.lstrip())
    if not m:
        return {}, text
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        return {}, text
    return (fm if isinstance(fm, dict) else {}), m.group(2)


def write_note(path: Path, fm: dict, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + yaml.safe_dump(fm, sort_keys=False, allow_unicode=True) + "---\n\n" + body.strip() + "\n")


def slugify(s: str, n: int = 60) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (s or "note").lower()).strip("-")[:n] or "note"


def note_files() -> list[Path]:
    out = []
    for d in (LIB_CORE, LIB_DOMAIN, SYNTH):
        out += sorted(p for p in d.rglob("*.md"))
    return out


def concept_list(fm: dict) -> list[str]:
    cs = fm.get("concepts") or []
    return [str(c).strip() for c in cs if str(c).strip()] if isinstance(cs, list) else []


def index_all(con) -> dict:
    """Rebuild concepts/links/FTS from Markdown. Safe to run any time."""
    con.execute("DELETE FROM concepts")
    con.execute("DELETE FROM paper_concept")
    con.execute("DELETE FROM links")
    con.execute("DELETE FROM syntheses")
    con.execute("DELETE FROM notes_fts")
    for r in tutor.read_mastery():
        con.execute("INSERT OR REPLACE INTO concepts VALUES(?,?,?)", (r["concept"].lower(), r["concept"], r["level"]))

    def add_concept(name: str):
        con.execute("INSERT OR IGNORE INTO concepts VALUES(?,?,0)", (name.lower(), name))

    n_notes = 0
    for path in note_files():
        fm, body = split_front_matter(path.read_text())
        rel = str(path.relative_to(ROOT))
        title = fm.get("title") or path.stem
        con.execute("INSERT INTO notes_fts VALUES(?,?,?)", (rel, title, body))
        n_notes += 1
        if fm.get("type") == "synthesis" or path.is_relative_to(SYNTH):
            sid = f"syn:{path.stem}"
            con.execute("INSERT OR REPLACE INTO syntheses VALUES(?,?,?,?)",
                        (sid, title, rel, str((fm.get("idea") or {}).get("verdict", "") if isinstance(fm.get("idea"), dict) else "")))
            for pid in fm.get("papers") or []:
                con.execute("INSERT OR IGNORE INTO links VALUES(?,?,?)", (sid, str(pid), "synthesizes"))
            node = sid
        else:
            pid = str(fm.get("paper_id") or f"note:{path.stem}")
            con.execute("INSERT OR IGNORE INTO papers(id, title, source, status) VALUES(?,?,?,?)",
                        (pid, title, "note", "deep"))
            con.execute("UPDATE papers SET note_path=?, status='deep' WHERE id=?", (rel, pid))
            for link in fm.get("links") or []:
                if isinstance(link, dict) and link.get("id"):
                    con.execute("INSERT OR IGNORE INTO links VALUES(?,?,?)", (pid, str(link["id"]), str(link.get("kind", "related"))))
            node = pid
        for c in concept_list(fm):
            add_concept(c)
            con.execute("INSERT OR IGNORE INTO paper_concept VALUES(?,?)", (node, c.lower()))
    # lessons/teach-backs live in tutor/ subfolders: index them so they feed search + future prompts
    for p in sorted(TUTOR.rglob("*.md")) + sorted(ROOT.joinpath("products").rglob("*.md")):
        fm, body = split_front_matter(p.read_text())
        title = str(fm.get("title") or fm.get("concept") or p.stem)
        con.execute("INSERT INTO notes_fts VALUES(?,?,?)", (str(p.relative_to(ROOT)), title, body))
    con.commit()
    return {"notes": n_notes}
