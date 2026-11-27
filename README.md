# First-Principles AI Research & Product Synthesis Lab

A personalized, multi-source research workbench focused solely on **AI & ML**—designed to ingest papers from **any technical or scientific domain** (from core ML to materials/rubber tech, manufacturing, robotics, biotech, etc.), synthesize insights across papers, and turn them into **real-world products**.

---

## Core Philosophy

1. **Multi-Source, Any-Domain Ingestion**: Breakthroughs happen when AI/ML meets real-world vertical bottlenecks. Sources aren't limited to arXiv—papers can come from journals, industry whitepapers, patents, Semantic Scholar, OpenAlex, Crossref/DOIs, PubMed, IEEE, or local PDFs.
2. **Sole Focus = AI & ML**: Every paper—whether foundational ML or an industry/domain paper (e.g., rubber formulation, polymer curing, supply chain, medical imaging)—is analyzed through an **AI & ML engineering lens**:
   - *Core AI/ML papers* → extract mechanisms, math, compute/latency tradeoffs, and productizable primitives.
   - *Domain/Tech papers* → extract physical/process bottlenecks, available data/sensors, and where AI/ML (surrogate models, inverse design, computer vision, predictive control, agents) unlocks 10x product value.
3. **Synthesis Over Summaries**: Single-paper summaries don't build products. Combine 2–5 papers into cross-paper tradeoff matrices, build minimal prototypes (`repro.py`) on messy real-world data, and convert validated mechanisms into product specs.

---

## Running the app

```bash
fpair-env/bin/brain serve              # then open http://127.0.0.1:8000/app
```

The **React UI** (`/app`) lives in `frontend/` (React 19, TypeScript, Vite, Redux Toolkit + RTK Query, Mantine). Build it once, and again after editing it:

```bash
cd frontend && npm install && npm run build      # -> frontend/dist, served by FastAPI at /app
npm run dev                                      # optional: hot reload on :5173 (proxies /api to :8000)
```

A simpler server-rendered UI stays available at `/` as a fallback. Neither calls an LLM: the app builds prompts, you run them in Gemini, and paste the answer back.

---

## Workspace Structure

```text
first-principles-ai-research/
├── sources/
│   ├── connectors/           # Ingestion scripts for arXiv, OpenAlex, Semantic Scholar, Crossref, PDFs, etc.
│   └── raw/                  # Raw downloaded PDFs, LaTeX (.tex) sources, and extracted metadata
├── library/
│   ├── ai_ml_core/           # Deconstructed core AI/ML papers (architectures, RL, inference, evals)
│   └── domain_applications/  # Any-field tech/science papers analyzed for AI/ML opportunities
├── synthesis/                # Cross-paper matrices, mechanism combinations, and trend maps
├── prototypes/               # Minimal Python/PyTorch/NumPy reproductions & dirty-data benchmarks
├── products/                 # Paper-to-product specs, unit economics, eval harnesses, and MVPs
└── templates/                # Standard templates for deconstruction, domain bridging, and product synthesis
```

---

## Workflow (Paper → Synthesis → Product)

1. **Ingest (`sources/`)**: Drop a local PDF or fetch from arXiv, OpenAlex, Semantic Scholar, Crossref (DOI), PubMed, etc.
2. **Deconstruct (`library/`)**:
   - Use [`templates/paper_deconstruction.md`](templates/paper_deconstruction.md) for core AI/ML papers.
   - Use [`templates/cross_domain_ai_bridge.md`](templates/cross_domain_ai_bridge.md) for non-AI technical papers (e.g., rubber/materials/industrial tech) to map domain problems to AI/ML solutions.
3. **Synthesize (`synthesis/`)**: Compare multiple papers with [`templates/synthesis_to_product.md`](templates/synthesis_to_product.md) to find complementary mechanisms and product gaps.
4. **Validate (`prototypes/`)**: Build a 50–150 line toy reproduction and stress-test it on messy, domain-realistic data.
5. **Productize (`products/`)**: Turn validated mechanisms into system architecture, cost/latency budgets, evals, and an MVP.

---

## Research Brain app: quick start ($0, no API keys)

```bash
cd first-principles-ai-research
fpair-env/bin/brain fetch        # pull + rank today's papers (arXiv, HF daily, OpenAlex, your inbox PDFs)
fpair-env/bin/brain serve        # open http://127.0.0.1:8000
```

Daily loop: **Today** → *Deep-dive prompt* → **Copy** → paste into Gemini/Antigravity → paste the answer back → *Save to brain*.
The note lands in `library/`, concepts and links join the **Graph**, recall questions go to the **Tutor**, and the product idea goes to **Ideas**.
Pick 2–4 studied papers in **Synthesize** for a Knowledge/Tech/Money digest. Drop any PDF into `sources/raw/inbox/` to include it.
Optional: `scripts/install_daily_fetch.sh` auto-fetches every morning at 08:00.
