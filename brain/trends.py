"""Topic Trends & Breakthrough Radar: query live free sources (arXiv + OpenAlex + local DB) for any topic."""
from __future__ import annotations

import datetime as dt
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx

from brain import db
from brain.config import USER_AGENT
from brain.fetchers import arxiv, openalex

BREAKTHROUGH_RE = re.compile(
    r"\b(breakthrough|state[- ]of[- ]the[- ]art|sota|outperforms?|surpass(?:es|ing)?|"
    r"speedup|faster|first[- ]principles|novel|unified|scalable|open[- ]source|open[- ]weights|"
    r"zero[- ]shot|test[- ]time|inverse design|benchmark)\b",
    re.I,
)

STOP = {
    "the", "and", "for", "with", "that", "this", "from", "into", "using", "based", "via",
    "towards", "toward", "approach", "method", "model", "models", "learning", "machine",
    "neural", "network", "networks", "paper", "study", "analysis", "system", "systems",
    "results", "show", "propose", "proposed", "present", "demonstrate", "performance",
    "data", "training", "over", "under", "high", "large", "deep", "new", "novel",
    # generic English / academic filler that otherwise tops the "recurring terms" chips
    "which", "both", "their", "there", "these", "those", "while", "where", "when", "than", "then", "them", "they",
    "have", "has", "had", "been", "being", "were", "was", "are", "also", "such", "other", "more", "most", "many",
    "much", "some", "each", "between", "across", "through", "within", "without", "during", "about", "after",
    "before", "among", "against", "provides", "provide", "provided", "problem", "problems", "framework",
    "information", "methods", "approaches", "existing", "however", "further", "often", "while", "well", "can",
    "may", "will", "would", "could", "should", "does", "doing", "make", "makes", "made", "use", "used", "uses",
    "enable", "enables", "enabling", "achieve", "achieves", "achieved", "improve", "improves", "improved",
    "improving", "introduce", "introduces", "introduced", "develop", "developed", "design", "designed",
    "evaluate", "evaluated", "evaluation", "experiments", "experimental", "extensive", "significant",
    "significantly", "effective", "effectively", "efficient", "efficiently", "recent", "recently", "task",
    "tasks", "work", "works", "key", "first", "second", "different", "various", "several", "multiple",
    "single", "general", "specific", "robust", "state-of-the-art", "outperforms", "outperform", "compared",
    "compare", "baseline", "baselines", "benchmark", "benchmarks", "our", "its", "one", "two", "three",
    "like", "e.g", "i.e", "etc", "yet", "still", "only", "even", "just", "whether", "what", "why", "how",
}

SUGGESTED_TOPICS = [
    "reasoning models test-time compute",
    "AI agents tool use memory",
    "KV cache efficient inference",
    "bayesian optimization formulation",
    "rubber polymer machine learning",
    "physics-informed neural networks",
    "multimodal vision language models",
    "synthetic data curation evals",
]


def _norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def _search_arxiv_topic(query: str, max_results: int = 18) -> list[dict]:
    terms = [t.strip() for t in query.split() if len(t.strip()) > 1][:6]
    if not terms:
        return []
    q = " AND ".join(f'all:"{t}"' if "-" in t else f"all:{t}" for t in terms)
    r = httpx.get(
        arxiv.API,
        params={"search_query": q, "sortBy": "submittedDate", "sortOrder": "descending", "max_results": max_results},
        headers=USER_AGENT,
        timeout=25,
    )
    r.raise_for_status()
    return arxiv._parse(r.text)


def _search_openalex_topic(query: str, days_back: int = 180, per_page: int = 18) -> list[dict]:
    return openalex.search(query, days_back=days_back, per_page=per_page)


def _search_local(con, query: str, limit: int = 15) -> list[dict]:
    terms = [t.lower() for t in re.findall(r"[a-zA-Z0-9_-]{2,}", query)]
    if not terms:
        return []
    rows = con.execute("SELECT * FROM papers ORDER BY fetched_at DESC LIMIT 600").fetchall()
    hits = []
    for r in rows:
        blob = f"{r['title']} {r['abstract'] or ''} {r['categories'] or ''}".lower()
        matched = sum(1 for t in terms if t in blob)
        if matched:
            d = dict(r)
            d["_local_hits"] = matched
            hits.append(d)
    hits.sort(key=lambda x: (x["_local_hits"], x.get("hf_upvotes") or 0, x.get("citations") or 0), reverse=True)
    return hits[:limit]


def _score_and_annotate(items: list[dict], query: str, days_back: int) -> list[dict]:
    today = dt.date.today()
    q_terms = {t.lower() for t in re.findall(r"[a-zA-Z0-9_-]{2,}", query)}
    out = []
    for p in items:
        title = p.get("title") or ""
        abstract = p.get("abstract") or ""
        blob = f"{title} {abstract}".lower()

        # Recency score (0..1)
        recency = 0.3
        pub = (p.get("published") or "")[:10]
        if len(pub) == 10:
            try:
                age = max(0, (today - dt.date.fromisoformat(pub)).days)
                recency = max(0.05, 1.0 - age / max(days_back, 30))
            except ValueError:
                pass

        cites = int(p.get("citations") or 0)
        upvotes = int(p.get("hf_upvotes") or 0)
        has_code = bool(p.get("code_repo"))
        bt_hits = list({m.group(1).lower() for m in BREAKTHROUGH_RE.finditer(f"{title} {abstract}")})
        q_match = sum(1 for t in q_terms if t in blob) / max(len(q_terms), 1)

        trend_score = (
            0.35 * q_match
            + 0.25 * recency
            + 0.20 * min(1.0, (upvotes / 50.0) + (cites / 40.0))
            + 0.10 * (1.0 if has_code else 0.0)
            + 0.10 * min(1.0, len(bt_hits) / 3.0)
        )

        # Pick 1-2 concrete finding/breakthrough sentences from abstract
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", abstract) if len(s.strip()) > 35]
        finding = next((s for s in sentences if BREAKTHROUGH_RE.search(s)), sentences[0] if sentences else "")

        signals = []
        if upvotes:
            signals.append(f"{upvotes} HF upvotes")
        if cites:
            signals.append(f"{cites} citations")
        if has_code:
            signals.append("open code")
        if bt_hits:
            signals.append("breakthrough cues: " + ", ".join(bt_hits[:3]))

        out.append({
            **p,
            "trend_score": round(trend_score, 3),
            "finding": finding[:280] + ("…" if len(finding) > 280 else ""),
            "signals": signals,
            "is_breakthrough": bool(upvotes >= 20 or cites >= 15 or (has_code and bt_hits)),
        })

    out.sort(key=lambda x: x["trend_score"], reverse=True)
    return out


def _extract_themes(items: list[dict], query: str, top_n: int = 10) -> list[tuple[str, int]]:
    q_words = set(re.findall(r"[a-z0-9]{2,}", query.lower()))
    counts: Counter[str] = Counter()
    for p in items:
        words = set(re.findall(r"[a-z][a-z0-9-]{3,}", f"{p.get('title', '')} {p.get('abstract', '')}".lower()))
        for w in words:
            if w not in STOP and w not in q_words and not w.isdigit():
                counts[w] += 1
    return counts.most_common(top_n)


def explore_topic(con, query: str, source_mode: str = "all", days_back: int = 180) -> dict:
    """Query arXiv + OpenAlex + local DB in parallel, deduplicate, score trends & breakthroughs."""
    query = " ".join(query.split())
    if not query:
        return {"query": "", "items": [], "themes": [], "errors": [], "stats": {}}

    results: list[dict] = []
    errors: list[str] = []

    # Local matches first (instant)
    local_hits = _search_local(con, query)
    results.extend(local_hits)

    tasks = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        if source_mode in ("all", "arxiv"):
            tasks["arXiv"] = pool.submit(_search_arxiv_topic, query, 18)
        if source_mode in ("all", "openalex"):
            tasks["OpenAlex"] = pool.submit(_search_openalex_topic, query, days_back, 18)
        for name, fut in tasks.items():
            try:
                fetched = fut.result()
                for p in fetched:
                    db.upsert_paper(con, p)
                results.extend(fetched)
            except Exception as e:
                errors.append(f"{name}: {e}")
    if tasks:
        con.commit()

    # Deduplicate by id and normalized title, preserving richest record
    by_id: dict[str, dict] = {}
    seen_titles: set[str] = set()
    for p in results:
        pid = p["id"]
        nt = _norm_title(p.get("title", ""))
        if pid in by_id:
            prev = by_id[pid]
            prev["citations"] = max(int(prev.get("citations") or 0), int(p.get("citations") or 0))
            prev["hf_upvotes"] = max(int(prev.get("hf_upvotes") or 0), int(p.get("hf_upvotes") or 0))
            prev["code_repo"] = prev.get("code_repo") or p.get("code_repo")
            continue
        if nt and nt in seen_titles:
            continue
        if nt:
            seen_titles.add(nt)
        row = db.get_paper(con, pid)
        merged = dict(row) if row else dict(p)
        by_id[pid] = merged

    ranked = _score_and_annotate(list(by_id.values()), query, days_back)
    themes = _extract_themes(ranked[:25], query)
    stats = {
        "total": len(ranked),
        "with_code": sum(1 for x in ranked if x.get("code_repo")),
        "breakthroughs": sum(1 for x in ranked if x.get("is_breakthrough")),
        "sources": len({x.get("source") for x in ranked if x.get("source")}),
    }
    return {
        "query": query,
        "items": ranked[:30],
        "themes": themes,
        "errors": errors,
        "stats": stats,
    }
