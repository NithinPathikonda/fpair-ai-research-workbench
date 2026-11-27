"""Semantic Scholar (keyless): citation counts for momentum. Failures are non-fatal."""
from __future__ import annotations

import httpx

from brain.config import USER_AGENT


def citations(arxiv_ids: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for i in range(0, len(arxiv_ids), 400):
        chunk = arxiv_ids[i:i + 400]
        try:
            r = httpx.post("https://api.semanticscholar.org/graph/v1/paper/batch",
                           params={"fields": "citationCount,externalIds"},
                           json={"ids": [f"ARXIV:{a}" for a in chunk]}, headers=USER_AGENT, timeout=60)
            if r.status_code != 200:
                break  # rate limited without a key; momentum just uses other signals
            for aid, rec in zip(chunk, r.json()):
                if rec:
                    out[aid] = rec.get("citationCount") or 0
        except httpx.HTTPError:
            break
    return out
