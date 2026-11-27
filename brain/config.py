from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "sources" / "raw"
INBOX = RAW / "inbox"
LIB_CORE = ROOT / "library" / "ai_ml_core"
LIB_DOMAIN = ROOT / "library" / "domain_applications"
SYNTH = ROOT / "synthesis"
TUTOR = ROOT / "tutor"
TEMPLATES = ROOT / "templates"
USER_AGENT = {"User-Agent": "research-brain/0.1 (personal research tool)"}


@lru_cache
def load() -> dict:
    return yaml.safe_load((Path(__file__).parent / "config.yaml").read_text())


def safe_id(pid: str) -> str:
    """Filesystem-safe version of a paper id (arxiv:2511.01234, doi:10.1/x ...)."""
    return "".join(c if c.isalnum() or c in "-." else "_" for c in pid)
