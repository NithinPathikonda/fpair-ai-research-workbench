"""Builds copy-paste prompts for Gemini / Antigravity / any chat LLM. No API calls, ever."""
from __future__ import annotations

import re

from brain import tutor
from brain.config import ROOT, TEMPLATES, TUTOR, load
from brain.notes import split_front_matter

TUTOR_RULES = """You are my first-principles AI/ML research tutor. I'm building a personal "research brain" to reach
top-1% understanding and to turn research into real products (judged on Knowledge, Tech and Money).
Rules:
- No shallow summaries. Explain WHY it works from first principles, WHAT breaks it, HOW to use it in a product.
- Order: one-sentence core bet -> intuition -> tiny worked numeric example -> key equations with tensor shapes
  and complexity -> code sketch (PyTorch/NumPy).
- Label claims: [verified: section/eq/table of the paper] or [hypothesis]. Never invent numbers, citations or results.
- Plain language; define jargon at first use; push back on hype.
- Pitch the depth to my mastery levels below (0 unseen, 1 recognize, 2 explain, 3 derive/implement, 4 critique & apply)."""

KEEP = re.compile(r"abstract|intro|method|approach|model|architecture|algorithm|theor|analysis|experiment|"
                  r"result|evaluat|ablation|limitation|discussion|conclusion|setup|training|data", re.I)
DROP = re.compile(r"related work|background|acknowledg|reference|bibliograph|broader impact|ethics", re.I)
SEC = re.compile(r"(?m)^(?:\\section\*?\{([^}]*)\}|##\s+(.+))\s*$")


def _braced(s: str, i: int) -> tuple[str, int]:
    """Return (content, end) of the balanced {...} group starting at s[i] == '{'."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "{" and (j == 0 or s[j - 1] != "\\"):
            depth += 1
        elif s[j] == "}" and s[j - 1] != "\\":
            depth -= 1
            if depth == 0:
                return s[i + 1:j], j + 1
    return s[i + 1:], len(s)


MACRO_DEF = re.compile(r"\\(?:re)?newcommand\*?\s*\{?\\([A-Za-z]+)\}?\s*(?=\{)")
NOISE = [
    r"\\(?:label|bibliographystyle|bibliography|vspace\*?|hspace\*?|definecolor|setlength|addtolength)\s*\{[^{}]*\}(?:\{[^{}]*\})*",
    r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{[^{}]*\}",
    r"\\(?:maketitle|centering|small|footnotesize|scriptsize|tiny|large|Large|noindent|medskip|bigskip|smallskip|"
    r"newpage|clearpage|xspace|toprule|midrule|bottomrule|hline|appendix|tableofcontents)\b",
]


def clean_latex(text: str) -> str:
    """Strip LaTeX preamble/layout noise so the LLM spends tokens on the paper, not on \\usepackage lines.
    Plain-text macros (e.g. \\newcommand{\\method}{FooNet}) are expanded so the method name survives."""
    if "\\begin{document}" not in text and "\\usepackage" not in text:
        return text
    text = re.sub(r"(?m)(?<!\\)%.*$", "", text)
    macros = {}
    for m in MACRO_DEF.finditer(text):
        body, _ = _braced(text, m.end())
        if "#" not in body and len(body) < 80 and not re.search(r"\\(?:color|tikz|textcolor|colorbox|draw)", body):
            macros[m.group(1)] = re.sub(r"\\xspace|\\text[a-z]*\{|[{}]", "", body).strip()
    start = text.find("\\begin{document}")
    if start >= 0:
        title = re.search(r"\\title\s*(?=\{)", text[:start])
        head = f"# {_braced(text, title.end())[0]}\n" if title else ""
        text = head + text[start + len("\\begin{document}"):]
    end = text.find("\\end{document}")
    if end >= 0:
        text = text[:end]
    text = re.sub(r"\\begin\{(tikzpicture|pgfpicture|comment)\}.*?\\end\{\1\}", "", text, flags=re.S)

    def figure(m):
        cap = re.search(r"\\caption\s*(?=\{)", m.group(0))
        return f"\n[Figure: {_braced(m.group(0), cap.end())[0].strip()}]\n" if cap else "\n"

    text = re.sub(r"\\begin\{(figure\*?|wrapfigure)\}.*?\\end\{\1\}", figure, text, flags=re.S)
    for name, val in sorted(macros.items(), key=lambda kv: -len(kv[0])):
        text = re.sub(rf"\\{name}(?![A-Za-z])(?:\{{\}})?", lambda _m, v=val: v, text)
    text = re.sub(r"\\cite[a-z]*\*?\s*(?:\[[^\]]*\])*\s*\{[^{}]*\}", "[cite]", text)
    text = re.sub(r"\\(?:auto|c|C|eq)?ref\s*\{[^{}]*\}", "[ref]", text)
    text = re.sub(r"(?m)^\\section\*?\{(.*)\}\s*$", lambda m: "\n## " + m.group(1), text)
    text = re.sub(r"(?m)^\\sub(?:sub)?section\*?\{(.*)\}\s*$", lambda m: "\n### " + m.group(1), text)
    for pat in NOISE:
        text = re.sub(pat, "", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def trim_sections(text: str, max_chars: int) -> str:
    """ChatPaper-style section targeting: keep method/experiments/limitations, drop related work & refs."""
    text = clean_latex(text)
    parts = SEC.split(text)
    if len(parts) < 4:
        return text[:max_chars]
    out = [parts[0][:6000]]  # preamble: title/abstract
    for i in range(1, len(parts) - 2, 3):
        title = (parts[i] or parts[i + 1] or "").strip()
        body = parts[i + 2]
        if DROP.search(title) and not KEEP.search(title):
            continue
        out.append(f"\n## {title}\n{body}")
    text = "".join(out)
    text = re.sub(r"\\begin\{thebibliography\}.*", "", text, flags=re.S)
    return text[:max_chars]


def learner_profile() -> str:
    """Filled-in lines of tutor/learner_profile.md (baseline, interests, known gaps). Placeholders are skipped."""
    p = TUTOR / "learner_profile.md"
    if not p.exists():
        return ""
    keep, section = [], ""
    for line in p.read_text().splitlines():
        if line.startswith("## "):
            section = line[3:].lower()
            continue
        if not line.startswith("- ") or "goals" in section or "preferences" in section:
            continue
        if "?" in line or "e.g." in line or "(none yet)" in line:
            continue
        keep.append(line)
    return "\n".join(keep)


def mastery_block() -> str:
    rows = tutor.read_mastery()
    known = [f"{r['concept']} L{r['level']}" for r in rows if r["level"] > 0]
    unseen = [r["concept"] for r in rows if r["level"] == 0]
    out = ["- Studied: " + (", ".join(known) if known else "nothing logged yet (treat me as a beginner who codes)")]
    if unseen:
        out.append("- Not yet studied (define these when used): " + ", ".join(unseen[:25]))
    prof = learner_profile()
    if prof:
        out.append("About me:\n" + prof)
    return "\n".join(out)


def _template(name: str) -> str:
    p = TEMPLATES / name
    return p.read_text() if p.exists() else ""


def _yaml_example(kind: str, ids: list[str], title: str) -> str:
    idlist = ", ".join(f'"{i}"' for i in ids)
    common = f"""concepts: ["concept one", "concept two"]        # 3-8 reusable concept names (lowercase, generic, e.g. "kv cache", "bayesian optimization")
review_questions:                                   # 4-6 recall questions that test understanding, not trivia
  - {{q: "Predict: what happens to X if Y is removed?", a: "short answer + why", concept: "concept one"}}
idea:                                               # best product idea (optional for quiz/grade)
  name: "..."
  knowledge: "what this lets me predict/explain"
  tech: "what to build, stack, biggest technical risk"
  money: "buyer, pain $/yr, willingness to pay, moat"
  verdict: build | watch | skip
  cheapest_test: "<1 week, <$50 experiment"
  why: "one line\""""
    if kind == "deep_dive":
        return f"""---
type: deep_dive
paper_id: "{ids[0]}"
title: "{title}"
domain: ai_ml_core | domain_applications
{common}
links:                                              # connections to papers in MY LIBRARY (listed above) only
  - {{id: "<paper id from my library>", kind: extends | contradicts | combines_with | similar}}
---"""
    if kind == "synthesis":
        return f"""---
type: synthesis
title: "{title}"
papers: [{idlist}]
{common}
---"""
    if kind == "quiz":
        return f"""---
type: quiz
paper_id: "{ids[0] if ids else ''}"
review_questions:
  - {{q: "...", a: "...", concept: "..."}}
---"""
    if kind == "lesson":
        return f"""---
type: lesson
concept: "{title}"                                  # the main concept taught (keep this name)
concepts: ["{title.lower()}", "related concept"]    # 1-5 lowercase concept names touched
review_questions:                                   # 3-4 recall questions that test understanding, not trivia
  - {{q: "...", a: "short answer + why", concept: "{title.lower()}"}}
---"""
    return """---
type: grade
concept: "<concept>"
level: 0-4          # honest mastery level after this teach-back
evidence: "one line: what I demonstrated"
review_questions:
  - {q: "question targeting my biggest gap", a: "...", concept: "<concept>"}
---"""


def _output_rules(kind: str, ids: list[str], title: str) -> str:
    return f"""
=== OUTPUT FORMAT (strict, so my app can save it) ===
Reply with ONE markdown document and nothing before it. It MUST start with this YAML front matter
(valid YAML, keep the keys, fill the values), then the markdown body:

{_yaml_example(kind, ids, title)}

<markdown body here>"""


FORMAT_NOTE = "\n(The exact OUTPUT FORMAT my app needs is at the very END of this prompt, after the material.)\n"
LAST_PART = "\n\nThat was the last part. Now do the task."


def split_parts(head: str, payload: str, tail: str) -> list[str]:
    """Order is always: instructions -> material -> OUTPUT FORMAT. LLMs follow the format far more reliably
    when it is the last thing they read, not buried before 100k chars of paper text."""
    head = head + FORMAT_NOTE
    limit = load()["prompts"]["max_chars_per_part"]
    if len(head) + len(payload) + len(tail) <= limit:
        return [head + payload + tail]
    room = max(2000, limit - len(tail) - 400)
    chunks = [payload[i:i + room] for i in range(0, len(payload), room)]
    n = len(chunks) + 1
    parts = [f"I will send {n} parts. Reply only 'received k/{n}' until you get part {n}/{n}, then do the task.\n"
             f"=== PART 1/{n}: INSTRUCTIONS ===\n" + head]
    for k, c in enumerate(chunks, start=2):
        parts.append(f"=== PART {k}/{n}: PAPER TEXT ===\n{c}" + (tail + LAST_PART if k == n else ""))
    return parts


def combine_parts(parts: list[str]) -> str:
    """Recombine split parts into one clean prompt (instructions -> material -> format), no handshake."""
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0]
    out = [re.sub(r"^I will send \d+ parts\.[^\n]*\n=== PART 1/\d+: INSTRUCTIONS ===\n", "", parts[0])]
    for p in parts[1:]:
        p = re.sub(r"^=== PART \d+/\d+: PAPER TEXT ===\n", "", p)
        out.append(p.removesuffix(LAST_PART))
    return "".join(out)


def library_context(related: list) -> str:
    if not related:
        return "(my library is empty so far: no links needed)"
    out = []
    for _, p in related:
        summary = (p["abstract"] or "")[:500]
        if p["note_path"] and (ROOT / p["note_path"]).exists():
            _, body = split_front_matter((ROOT / p["note_path"]).read_text())
            summary = " ".join(body.split())[:700]
        out.append(f"- id: {p['id']} | {p['title']}\n  {summary}")
    return "\n".join(out)


def deep_dive(paper, text: str, kind: str, related: list) -> list[str]:
    domain = "categories" in paper.keys() and "domain" in (paper["categories"] or "")
    template = _template("cross_domain_ai_bridge.md" if domain else "paper_deconstruction.md")
    head = f"""{TUTOR_RULES}

My mastery:
{mastery_block()}

=== TASK: DEEP-DIVE ONE PAPER ===
Deconstruct the paper below using this template (fill every section, be concrete):
{template}
Then add:
- "## Where it breaks" (Reviewer #2: hidden assumptions, benchmark gaming, production failure modes)
- "## Connections" (how it relates to the papers in MY LIBRARY below; name them by id)
- "## Feynman check" (2 questions for me to answer before moving on)

=== MY LIBRARY (related papers already studied) ===
{library_context(related)}

=== PAPER ===
id: {paper['id']}
title: {paper['title']}
authors: {paper['authors'] or ''}
url: {paper['url'] or ''}
code: {paper['code_repo'] or 'unknown'}
full text source: {kind}
"""
    payload = "\n" + text + "\n"
    return split_parts(head, payload, _output_rules("deep_dive", [paper["id"]], paper["title"]))


def synthesis(papers: list, texts: dict[str, str], title: str) -> list[str]:
    head = f"""{TUTOR_RULES}

My mastery:
{mastery_block()}

=== TASK: SYNTHESIZE {len(papers)} PAPERS INTO A ONE-PAGE DIGEST ===
Use this template exactly (one page; Knowledge / Tech / Money lenses; verdict build/watch/skip):
{_template('synthesis_digest.md')}
Also include a cross-paper tradeoff matrix (quality vs latency vs cost vs data needs vs license) and
the single strongest "1+1=10" combination. Be harsh in the verdict; most ideas should be WATCH or SKIP.
"""
    payload = "\n=== PAPERS ===\n" + "\n\n".join(
        f"--- id: {p['id']} | {p['title']} ---\n{texts[p['id']]}" for p in papers) + "\n"
    return split_parts(head, payload, _output_rules("synthesis", [p["id"] for p in papers], title))


def quiz(paper, note_text: str) -> list[str]:
    head = f"""{TUTOR_RULES}

=== TASK: WRITE 6 SPACED-REPETITION QUESTIONS ===
Mix: 2 "predict the result/ablation", 2 "derive or explain why", 1 "where does it break", 1 "product decision".
Answers must be short and include the WHY.

=== MATERIAL ===
"""
    return split_parts(head, note_text + "\n", _output_rules("quiz", [paper["id"]] if paper else [], ""))


def grade(concept: str, teachback: str, material: str) -> list[str]:
    head = f"""{TUTOR_RULES}

=== TASK: GRADE MY TEACH-BACK HONESTLY ===
Concept: {concept}
I tried to explain it in my own words below. Grade me 0-4 (0 unseen, 1 recognize, 2 explain,
3 derive/implement, 4 critique & apply). Only give 3+ if I showed derivation/implementation-level detail.
In the body: what I got right, what is wrong or missing (be specific), the one misconception to fix first,
and a better 5-sentence explanation.

=== REFERENCE MATERIAL ===
{material[:30000]}

=== MY TEACH-BACK ===
{teachback}
"""
    return split_parts(head, "", _output_rules("grade", [], concept))


def learn_concept(node: dict, stage: dict) -> list[str]:
    head = f"""{TUTOR_RULES}

My current mastery:
{mastery_block()}

=== TASK: FIRST-PRINCIPLES CONCEPT LESSON FOR BEGINNERS ===
I am learning the foundation needed to read real AI/ML research papers fluently.
Stage: {stage['title']}
Concept: {node['concept']}
Why it matters for reading papers: {node['why_papers']}

Teach me this concept from absolute first principles:
1. **Why this exists (1 sentence)**: what problem breaks without it?
2. **Everyday intuition**: simple mental model with zero unexplained jargon.
3. **Tiny worked numeric example**: walk through 3–5 concrete numbers by hand.
4. **Core equation + tensor shapes**: explain every symbol plainly.
5. **10-line runnable Python/NumPy snippet**: minimal working proof.
6. **How to spot it in papers**: exact words/equations/plots to look for, and 1 common trap.
7. **2 quick check questions** for me to answer before moving on (put them in the body, answers only in YAML).
"""
    return split_parts(head, "", _output_rules("lesson", [], node["concept"]))


def ask(question: str, topic: str, material: str, paper=None) -> list[str]:
    ctx = f"\nContext paper: {paper['title']} ({paper['id']})" if paper else ""
    head = f"""{TUTOR_RULES}

My mastery:
{mastery_block()}

=== TASK: CLEAR MY CONFUSION ==={ctx}
What confuses me (my own words):
\"\"\"{question.strip()}\"\"\"

Answer like a great 1:1 tutor, in this order:
1. **Diagnosis**: restate my confusion in one sentence and name the exact misconception or missing prerequisite.
2. **Short answer**: the direct answer in at most 3 sentences.
3. **Intuition**: one mental model, then say exactly where that analogy breaks.
4. **Tiny worked example**: real numbers I can check by hand (3-5 steps).
5. **Precise version**: the equation (every symbol + tensor shape) or a <=15-line NumPy snippet, only if it helps.
6. **Connect**: link it to things in MY NOTES below (by title) or to concepts I already studied.
7. **Check**: one question I should be able to answer now if I really understood.
If the material below does not support a claim, say so and label it [hypothesis].
"""
    payload = f"\n=== MATERIAL (my notes / the paper) ===\n{material}\n"
    return split_parts(head, payload, _output_rules("lesson", [], topic or "general"))


def trends_digest(query: str, items: list[dict]) -> list[str]:
    top = items[:12]
    ids = [p["id"] for p in top[:4]]
    papers_block = "\n\n".join(
        f"- id: {p['id']} | title: {p['title']} | date: {p.get('published', '')} | "
        f"cites: {p.get('citations', 0)} | hf_upvotes: {p.get('hf_upvotes', 0)} | code: {p.get('code_repo') or 'none'}\n"
        f"  abstract: {(p.get('abstract') or '')[:900]}"
        for p in top
    )
    head = f"""{TUTOR_RULES}

My mastery:
{mastery_block()}

=== TASK: SYNTHESIZE LATEST TRENDS & BREAKTHROUGHS FOR TOPIC ===
Topic queried: "{query}"

Analyze the {len(top)} recent/high-signal papers below and produce a sharp field briefing:
1. **What actually changed recently** (3–5 real breakthroughs vs. incremental noise).
2. **Convergence & Tradeoffs table** (method vs. latency/compute vs. data needs vs. maturity).
3. **What is still broken / unsolved bottlenecks** (where startups and builders have an opening).
4. **Top 2 Real-World Product Opportunities** (Knowledge / Tech / Money lenses + cheapest <1 week test).
5. **What prerequisites from my roadmap I should learn first** to master this topic.
"""
    return split_parts(head, "\n=== RECENT PAPERS ===\n" + papers_block + "\n",
                       _output_rules("synthesis", ids, f"Trends: {query}"))
