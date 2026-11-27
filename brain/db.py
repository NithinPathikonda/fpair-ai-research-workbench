"""SQLite index. Markdown files are the source of truth; `brain index` rebuilds derived tables."""
from __future__ import annotations

import datetime as dt
import sqlite3

from brain.config import ROOT

DB_PATH = ROOT / "brain.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS papers(
  id TEXT PRIMARY KEY, title TEXT, authors TEXT, published TEXT, source TEXT, url TEXT,
  pdf_url TEXT, abstract TEXT, categories TEXT, code_repo TEXT,
  citations INTEGER DEFAULT 0, hf_upvotes INTEGER DEFAULT 0,
  score REAL DEFAULT 0, reasons TEXT DEFAULT '', status TEXT DEFAULT 'new',
  note_path TEXT, fetched_at TEXT);
CREATE TABLE IF NOT EXISTS concepts(key TEXT PRIMARY KEY, name TEXT, level INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS paper_concept(paper_id TEXT, concept TEXT, PRIMARY KEY(paper_id, concept));
CREATE TABLE IF NOT EXISTS links(src TEXT, dst TEXT, kind TEXT, PRIMARY KEY(src, dst, kind));
CREATE TABLE IF NOT EXISTS syntheses(id TEXT PRIMARY KEY, title TEXT, path TEXT, verdict TEXT);
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
CREATE VIRTUAL TABLE IF NOT EXISTS notes_fts USING fts5(path UNINDEXED, title, body);
"""

PAPER_COLS = ["id", "title", "authors", "published", "source", "url", "pdf_url", "abstract",
              "categories", "code_repo", "citations", "hf_upvotes"]


def connect(path=None) -> sqlite3.Connection:
    con = sqlite3.connect(path or DB_PATH, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def upsert_paper(con: sqlite3.Connection, p: dict) -> None:
    """Insert or refresh metadata. Never clobbers triage status, notes, or higher signal counts."""
    row = {c: p.get(c) for c in PAPER_COLS}
    for k in ("authors", "categories"):
        if isinstance(row[k], list):
            row[k] = ", ".join(row[k])
    row["citations"] = int(row["citations"] or 0)
    row["hf_upvotes"] = int(row["hf_upvotes"] or 0)
    row["fetched_at"] = now()
    cols = list(row)
    con.execute(
        f"INSERT INTO papers({','.join(cols)}) VALUES({','.join('?' * len(cols))}) "
        "ON CONFLICT(id) DO UPDATE SET "
        "title=coalesce(excluded.title, title), authors=coalesce(excluded.authors, authors), "
        "published=coalesce(excluded.published, published), url=coalesce(excluded.url, url), "
        "pdf_url=coalesce(excluded.pdf_url, pdf_url), abstract=coalesce(excluded.abstract, abstract), "
        "categories=coalesce(excluded.categories, categories), code_repo=coalesce(excluded.code_repo, code_repo), "
        "citations=max(citations, excluded.citations), hf_upvotes=max(hf_upvotes, excluded.hf_upvotes)",
        [row[c] for c in cols],
    )


def get_paper(con, pid: str):
    return con.execute("SELECT * FROM papers WHERE id=?", (pid,)).fetchone()


def set_meta(con, k: str, v: str) -> None:
    con.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (k, v))
    con.commit()


def get_meta(con, k: str, default: str = "") -> str:
    r = con.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
    return r["v"] if r else default
