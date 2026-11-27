"""Crossref DOI resolver for adding any journal paper by DOI."""
from __future__ import annotations

import re

import httpx

from brain.config import USER_AGENT


def fetch_doi(doi: str) -> dict:
    r = httpx.get(f"https://api.crossref.org/works/{doi}", headers=USER_AGENT, timeout=60)
    r.raise_for_status()
    m = r.json()["message"]
    parts = (m.get("published") or m.get("issued") or {}).get("date-parts", [[None]])[0]
    return {
        "id": f"doi:{doi.lower()}",
        "title": " ".join((m.get("title") or [""])[0].split()),
        "authors": [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in m.get("author", [])[:12]],
        "published": "-".join(f"{p:02d}" if i else str(p) for i, p in enumerate(parts) if p),
        "source": "crossref",
        "url": f"https://doi.org/{doi}",
        "abstract": re.sub(r"<[^>]+>", " ", m.get("abstract") or "").strip(),
        "categories": ["domain"] + (m.get("container-title") or [])[:1],
        "citations": m.get("is-referenced-by-count") or 0,
    }
