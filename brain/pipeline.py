"""fetch -> enrich -> rank. Also single-paper add and cached full-text extraction."""
from __future__ import annotations

import json
import re

from brain import config, db, notes, rank
from brain.config import INBOX, RAW, safe_id
from brain.fetchers import arxiv, crossref, dair_ai, hf_daily, local_pdf, openalex, semantic_scholar


def _save_raw(meta: dict, text: str | None = None, kind: str = "") -> None:
    d = RAW / safe_id(meta["id"])
    d.mkdir(parents=True, exist_ok=True)
    (d / "metadata.json").write_text(json.dumps({**meta, "fulltext_kind": kind or None}, indent=2, default=str))
    if text:
        (d / "extracted.md").write_text(text)


def fetch_all(con, log=print) -> dict:
    cfg = config.load()
    stats = {}
    try:
        papers = arxiv.fetch_recent(cfg["arxiv"]["categories"], cfg["arxiv"]["max_results"])
        for p in papers:
            db.upsert_paper(con, p)
        stats["arxiv"] = len(papers)
        log(f"arxiv: {len(papers)}")
    except Exception as e:  # network trouble shouldn't kill the whole run
        log(f"arxiv failed: {e}")
    if cfg.get("hf_daily"):
        try:
            hf = hf_daily.fetch()
            for p in hf:
                db.upsert_paper(con, p)
            stats["hf_daily"] = len(hf)
            log(f"hf daily: {len(hf)}")
        except Exception as e:
            log(f"hf daily failed: {e}")
    if cfg.get("dair_ai"):
        try:
            dair = dair_ai.fetch_year(max_weeks=4)
            for p in dair:
                db.upsert_paper(con, p)
            stats["dair_ai"] = len(dair)
            log(f"dair_ai weekly: {len(dair)}")
        except Exception as e:
            log(f"dair_ai failed: {e}")
    oa = cfg.get("openalex") or {}
    n = 0
    for q in oa.get("queries", []):
        try:
            for p in openalex.search(q, oa.get("days_back", 30), oa.get("per_query", 10)):
                db.upsert_paper(con, p)
                n += 1
        except Exception as e:
            log(f"openalex '{q}' failed: {e}")
    stats["openalex"] = n
    log(f"openalex: {n}")
    stats["inbox_pdfs"] = ingest_inbox(con, log)
    con.commit()
    if cfg.get("semantic_scholar"):
        ids = [r["id"][6:] for r in con.execute(
            "SELECT id FROM papers WHERE id LIKE 'arxiv:%' AND status='new' ORDER BY fetched_at DESC LIMIT 400")]
        cites = semantic_scholar.citations(ids)
        for aid, c in cites.items():
            con.execute("UPDATE papers SET citations=max(citations, ?) WHERE id=?", (c, f"arxiv:{aid}"))
        log(f"semantic scholar: {len(cites)} citation counts")
    notes.index_all(con)
    stats["ranked"] = rank.rank(con)
    db.set_meta(con, "last_fetch", db.now())
    log(f"ranked {stats['ranked']} candidates")
    return stats


def ingest_inbox(con, log=print) -> int:
    n = 0
    for pdf in sorted(INBOX.glob("*.pdf")):
        meta, text = local_pdf.load_pdf(pdf)
        if db.get_paper(con, meta["id"]):
            continue
        db.upsert_paper(con, meta)
        _save_raw(meta, text, "pdf")
        n += 1
        log(f"inbox pdf: {pdf.name}")
    return n


def add(con, ref: str) -> str:
    """Add one paper by arXiv id/URL, DOI, or local PDF path. Returns the paper id."""
    ref = ref.strip()
    if ref.lower().endswith(".pdf") and not ref.startswith("http"):
        from pathlib import Path
        meta, text = local_pdf.load_pdf(Path(ref).expanduser())
        db.upsert_paper(con, meta)
        _save_raw(meta, text, "pdf")
        pid = meta["id"]
    elif (doi := re.search(r"10\.\d{4,9}/\S+", ref)) and "arxiv" not in ref.lower():
        meta = crossref.fetch_doi(doi.group(0).rstrip("."))
        db.upsert_paper(con, meta)
        pid = meta["id"]
    elif aid := arxiv.parse_id(ref):
        got = arxiv.fetch_ids([aid])
        if not got:
            raise ValueError(f"arXiv id not found: {aid}")
        db.upsert_paper(con, got[0])
        pid = got[0]["id"]
    else:
        raise ValueError("Give an arXiv id/URL, a DOI, or a local .pdf path")
    con.execute("UPDATE papers SET status='new', fetched_at=? WHERE id=? AND status='skip'", (db.now(), pid))
    con.commit()
    return pid


def fulltext(con, pid: str) -> tuple[str, str]:
    """Cached full text: (text, kind). LaTeX-first for arXiv; abstract-only fallback."""
    p = db.get_paper(con, pid)
    d = RAW / safe_id(pid)
    cached = d / "extracted.md"
    if cached.exists():
        kind = json.loads((d / "metadata.json").read_text()).get("fulltext_kind") or "cached"
        return cached.read_text(), kind
    meta = dict(p)
    if pid.startswith("arxiv:"):
        text, kind = arxiv.fetch_fulltext(pid[6:], p["pdf_url"])
        _save_raw(meta, text, kind)
        return text, kind
    if p["pdf_url"]:
        try:
            import httpx
            from brain.config import USER_AGENT
            r = httpx.get(p["pdf_url"], headers=USER_AGENT, timeout=120, follow_redirects=True)
            if r.status_code == 200 and r.content[:4] == b"%PDF":
                text = local_pdf.pdf_bytes_to_text(r.content)
                _save_raw(meta, text, "pdf")
                return text, "pdf"
        except Exception:
            pass
    return f"# {p['title']}\n\n## Abstract\n{p['abstract'] or ''}", "abstract-only"
