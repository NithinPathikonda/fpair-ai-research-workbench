"""Hugging Face daily papers: community upvotes = a free 'what people are talking about' signal."""
from __future__ import annotations

import httpx

from brain.config import USER_AGENT


def fetch() -> list[dict]:
    r = httpx.get("https://huggingface.co/api/daily_papers", params={"limit": 100}, headers=USER_AGENT, timeout=60)
    r.raise_for_status()
    out = []
    for item in r.json():
        p = item.get("paper") or {}
        aid = p.get("id")
        if not aid:
            continue
        out.append({
            "id": f"arxiv:{aid}",
            "title": " ".join((p.get("title") or item.get("title") or "").split()),
            "authors": [a.get("name") for a in p.get("authors", []) if a.get("name")],
            "published": (p.get("publishedAt") or "")[:10],
            "source": "arxiv",
            "url": f"https://arxiv.org/abs/{aid}",
            "pdf_url": f"https://arxiv.org/pdf/{aid}",
            "abstract": " ".join((p.get("summary") or "").split()),
            "hf_upvotes": p.get("upvotes") or 0,
            "code_repo": p.get("githubRepo"),
        })
    return out
