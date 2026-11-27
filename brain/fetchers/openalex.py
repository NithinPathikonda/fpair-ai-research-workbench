"""OpenAlex: cross-domain works (journals, conferences) for 'all tech' coverage."""
from __future__ import annotations

import datetime as dt

import httpx

from brain.config import USER_AGENT


def _abstract(inv: dict | None) -> str:
    if not inv:
        return ""
    pos = sorted((i, w) for w, idxs in inv.items() for i in idxs)
    return " ".join(w for _, w in pos)


def search(query: str, days_back: int = 30, per_page: int = 10) -> list[dict]:
    since = (dt.date.today() - dt.timedelta(days=days_back)).isoformat()
    r = httpx.get("https://api.openalex.org/works", headers=USER_AGENT, timeout=60, params={
        "search": query, "filter": f"from_publication_date:{since},has_abstract:true",
        "sort": "cited_by_count:desc", "per-page": per_page})
    r.raise_for_status()
    out = []
    for w in r.json().get("results", []):
        doi = (w.get("doi") or "").replace("https://doi.org/", "")
        loc = w.get("primary_location") or {}
        venue = ((loc.get("source") or {}).get("display_name")) or ""
        out.append({
            "id": f"doi:{doi}" if doi else f"openalex:{w['id'].rsplit('/', 1)[-1]}",
            "title": w.get("title") or w.get("display_name") or "",
            "authors": [a["author"]["display_name"] for a in w.get("authorships", [])[:12]],
            "published": w.get("publication_date") or "",
            "source": "openalex",
            "url": w.get("doi") or loc.get("landing_page_url") or w["id"],
            "pdf_url": loc.get("pdf_url"),
            "abstract": _abstract(w.get("abstract_inverted_index")),
            "categories": ["domain", venue] if venue else ["domain"],
            "citations": w.get("cited_by_count") or 0,
        })
    return out
