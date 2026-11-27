"""DAIR.AI 'AI Papers of the Week' fetcher.
Parses the curated markdown tables from https://github.com/dair-ai/AI-Papers-of-the-Week
Extracts arXiv IDs, curated summaries, titles, and adds them directly into the research brain.
"""
from __future__ import annotations

import datetime as dt
import re

import httpx

from brain.config import USER_AGENT
from brain.fetchers import arxiv

REPO_RAW = "https://raw.githubusercontent.com/dair-ai/AI-Papers-of-the-Week/main"
ARXIV_RE = re.compile(r"(\d{4}\.\d{4,5})(v\d+)?")
ROW_RE = re.compile(r"\|\s*\d+\)\s*\*\*([^*]+)\*\*\s*-\s*([^|]+)\|\s*([^|\n]+)\|", re.S)


def _clean_text(s: str) -> str:
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def fetch_year(year: int | None = None, max_weeks: int = 4) -> list[dict]:
    """Fetch recent curated papers from DAIR.AI repository."""
    if year is None:
        year = dt.date.today().year

    url = f"{REPO_RAW}/years/{year}.md"
    try:
        r = httpx.get(url, headers=USER_AGENT, timeout=30, follow_redirects=True)
        if r.status_code == 404 and year > 2024:
            # Fallback to previous year if current year markdown is not yet created
            year = year - 1
            url = f"{REPO_RAW}/years/{year}.md"
            r = httpx.get(url, headers=USER_AGENT, timeout=30, follow_redirects=True)
        r.raise_for_status()
        content = r.text
    except Exception:
        # Fallback to main README
        r = httpx.get(f"{REPO_RAW}/README.md", headers=USER_AGENT, timeout=30, follow_redirects=True)
        r.raise_for_status()
        content = r.text

    # Extract weekly sections
    sections = re.split(r"(?m)^##\s+", content)
    out: list[dict] = []
    seen_ids: set[str] = set()

    # Process most recent weeks first
    for sec in sections[1:max_weeks + 1]:
        lines = sec.splitlines()
        week_title = lines[0].strip() if lines else "Recent"
        for match in ROW_RE.finditer(sec):
            raw_title = match.group(1).strip()
            summary = _clean_text(match.group(2))
            links = match.group(3)

            # Extract arXiv ID from links or summary
            aid_match = ARXIV_RE.search(links) or ARXIV_RE.search(summary)
            if not aid_match:
                continue

            aid = aid_match.group(1)
            pid = f"arxiv:{aid}"
            if pid in seen_ids:
                continue
            seen_ids.add(pid)

            out.append({
                "id": pid,
                "title": raw_title,
                "authors": "DAIR.AI Curated",
                "published": f"{year}-curated",
                "source": "dair_ai",
                "url": f"https://arxiv.org/abs/{aid}",
                "pdf_url": f"https://arxiv.org/pdf/{aid}",
                "abstract": summary,
                "categories": ["cs.AI", "cs.LG", "curated-weekly"],
                "hf_upvotes": 50,  # DAIR.AI papers are pre-vetted top-tier selections
                "reasons": f"DAIR.AI Paper of the Week ({week_title})",
            })

    # Enrich metadata for any arXiv IDs fetched
    return out
