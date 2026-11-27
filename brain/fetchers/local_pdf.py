"""Local PDFs (journals, patents, datasheets) -> text with ChatPaper-style heading detection."""
from __future__ import annotations

import re
from pathlib import Path

import pymupdf

HEADING = re.compile(r"^((\d+(\.\d+)*\.?)|([IVX]+\.))\s+[A-Z][^.]{2,80}$")


def _doc_to_text(doc) -> str:
    """Font-size heuristic: lines noticeably larger than body text (or numbered) become '## ' headings."""
    sizes = []
    for page in doc:
        for b in page.get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                for s in ln["spans"]:
                    sizes.append(round(s["size"], 1))
    body = max(set(sizes), key=sizes.count) if sizes else 10
    out = []
    for page in doc:
        for b in page.get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                text = "".join(s["text"] for s in ln["spans"]).strip()
                if not text:
                    continue
                size = max(s["size"] for s in ln["spans"])
                if (size >= body + 1.5 and len(text) < 120) or HEADING.match(text):
                    out.append(f"\n## {text}\n")
                else:
                    out.append(text)
    return "\n".join(out)


def pdf_bytes_to_text(data: bytes) -> str:
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return _doc_to_text(doc)


def load_pdf(path: Path) -> tuple[dict, str]:
    with pymupdf.open(path) as doc:
        text = _doc_to_text(doc)
        title = (doc.metadata or {}).get("title") or path.stem.replace("_", " ")
    abstract = ""
    m = re.search(r"abstract\s*\n?(.{200,2000}?)\n\s*\n?## ", text, re.I | re.S)
    if m:
        abstract = " ".join(m.group(1).split())
    slug = re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")[:60]
    meta = {"id": f"pdf:{slug}", "title": title, "source": "local_pdf", "url": str(path),
            "abstract": abstract or " ".join(text[:1500].split()), "categories": ["domain"]}
    return meta, text
