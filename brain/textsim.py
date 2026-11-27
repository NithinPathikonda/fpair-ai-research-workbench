"""Tiny pure-Python TF-IDF. Good enough for thousands of papers, zero heavy deps, runs on CPU instantly."""
from __future__ import annotations

import math
import re
from collections import Counter

TOKEN = re.compile(r"[a-z][a-z0-9\-]{2,}")
STOP = set("""the and for with that this from are was were our their which these those have has had not but can
into using use used based via such than then also more most less over under between within without each other
both only about across while where when what how why its they them there here been being may might will would
should could does did doing new show shows shown propose proposed proposes approach approaches method methods
paper work results result model models task tasks performance state art existing however further first two
one three different several various well large high low make makes made per all any some many much recent
achieve achieves improve improves improved significant significantly demonstrate demonstrates experiments
extensive framework novel effective efficiently effectively study present introduce introduces
principles principle reads tutor session edit level levels goals goal user wants calibrates depth known gaps""".split())


def tokens(text: str) -> list[str]:
    return [w for w in TOKEN.findall((text or "").lower()) if w not in STOP]


class TfIdf:
    def __init__(self, docs: list[str]):
        self.n = len(docs) or 1
        df = Counter()
        for d in docs:
            df.update(set(tokens(d)))
        self.df = df

    def idf(self, w: str) -> float:
        return math.log((self.n + 1) / (self.df.get(w, 0) + 1)) + 1

    def vec(self, text: str) -> dict[str, float]:
        tf = Counter(tokens(text))
        v = {w: (1 + math.log(c)) * self.idf(w) for w, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {w: x / norm for w, x in v.items()}


def cos(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(w, 0.0) for w, x in a.items())


def top_overlap(a: dict[str, float], b: dict[str, float], k: int = 3) -> list[str]:
    return [w for w, _ in sorted(((w, x * b[w]) for w, x in a.items() if w in b), key=lambda t: -t[1])[:k]]
