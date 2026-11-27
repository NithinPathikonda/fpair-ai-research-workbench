"""arXiv: recent papers by category, single papers by id, and LaTeX-first full text."""
from __future__ import annotations

import gzip
import io
import re
import tarfile
import xml.etree.ElementTree as ET

import httpx

from brain.config import USER_AGENT

API = "https://export.arxiv.org/api/query"
A = "{http://www.w3.org/2005/Atom}"
GITHUB = re.compile(r"https?://github\.com/[\w.-]+/[\w.-]+")
ID_RE = re.compile(r"(\d{4}\.\d{4,5})(v\d+)?")


def parse_id(text: str) -> str | None:
    m = ID_RE.search(text)
    return m.group(1) if m else None


def _parse(xml: str) -> list[dict]:
    out = []
    for e in ET.fromstring(xml).findall(A + "entry"):
        raw = e.findtext(A + "id") or ""
        aid = parse_id(raw)
        if not aid:
            continue
        abstract = " ".join((e.findtext(A + "summary") or "").split())
        code = GITHUB.search(abstract)
        out.append({
            "id": f"arxiv:{aid}",
            "title": " ".join((e.findtext(A + "title") or "").split()),
            "authors": [a.findtext(A + "name") for a in e.findall(A + "author")],
            "published": (e.findtext(A + "published") or "")[:10],
            "source": "arxiv",
            "url": f"https://arxiv.org/abs/{aid}",
            "pdf_url": f"https://arxiv.org/pdf/{aid}",
            "abstract": abstract,
            "categories": [c.get("term") for c in e.findall(A + "category")],
            "code_repo": code.group(0).rstrip(".") if code else None,
        })
    return out


def fetch_recent(categories: list[str], max_results: int = 200) -> list[dict]:
    q = " OR ".join(f"cat:{c}" for c in categories)
    r = httpx.get(API, params={"search_query": q, "sortBy": "submittedDate", "sortOrder": "descending",
                               "max_results": max_results}, headers=USER_AGENT, timeout=90)
    r.raise_for_status()
    return _parse(r.text)


def fetch_ids(ids: list[str]) -> list[dict]:
    r = httpx.get(API, params={"id_list": ",".join(ids), "max_results": len(ids)}, headers=USER_AGENT, timeout=60)
    r.raise_for_status()
    return _parse(r.text)


# ---------- full text (LaTeX first, like gpt_academic; PDF fallback) ----------
INPUT_RE = re.compile(r"\\(?:input|include)\{([^}]+)\}")


def _strip_comments(tex: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*", "", line) for line in tex.splitlines())


def _tex_from_archive(data: bytes) -> str | None:
    """Read .tex files from the e-print archive IN MEMORY (never extracted to disk)."""
    files: dict[str, str] = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
            for m in tf.getmembers():
                if m.isfile() and m.name.endswith(".tex") and m.size < 3_000_000:
                    f = tf.extractfile(m)
                    if f:
                        files[m.name] = f.read().decode("utf-8", "ignore")
    except tarfile.ReadError:
        try:  # single gzipped .tex
            files["main.tex"] = gzip.decompress(data).decode("utf-8", "ignore")
        except OSError:
            return None
    mains = [n for n, t in files.items() if "\\documentclass" in t]
    if not mains:
        return None
    main = max(mains, key=lambda n: len(files[n]))

    def resolve(text: str, depth: int = 0) -> str:
        if depth > 4:
            return text

        def sub(m):
            name = m.group(1).strip()
            for cand in (name, name + ".tex"):
                for fname, body in files.items():
                    if fname == cand or fname.endswith("/" + cand):
                        return resolve(_strip_comments(body), depth + 1)
            return ""
        return INPUT_RE.sub(sub, text)

    return resolve(_strip_comments(files[main]))


def fetch_fulltext(aid: str, pdf_url: str | None = None) -> tuple[str, str]:
    """Returns (text, kind) where kind is 'tex' or 'pdf'."""
    try:
        r = httpx.get(f"https://arxiv.org/e-print/{aid}", headers=USER_AGENT, timeout=120, follow_redirects=True)
        if r.status_code == 200:
            tex = _tex_from_archive(r.content)
            if tex and len(tex) > 2000:
                return tex, "tex"
    except httpx.HTTPError:
        pass
    from brain.fetchers.local_pdf import pdf_bytes_to_text
    r = httpx.get(pdf_url or f"https://arxiv.org/pdf/{aid}", headers=USER_AGENT, timeout=120, follow_redirects=True)
    r.raise_for_status()
    return pdf_bytes_to_text(r.content), "pdf"
