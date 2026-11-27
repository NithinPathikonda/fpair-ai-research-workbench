"""Beginner-to-Top-1% First-Principles AI/ML Learning Roadmap synced with tutor mastery."""
from __future__ import annotations

from brain import tutor

STAGES: list[dict] = [
    {
        "id": "stage-0",
        "order": 0,
        "title": "Stage 0 · Math & Tensor Fluency",
        "subtitle": "Decode equations and tensor shapes in any paper without freezing up.",
        "goal": "Read paper notation (X ∈ R^{B×T×d}, gradients, log-likelihood) effortlessly.",
        "nodes": [
            {
                "slug": "vectors-matrices-tensors",
                "concept": "Vectors, matrices & tensor shapes",
                "prereqs": [],
                "why_papers": "90% of deep learning confusion disappears once you track tensor dimensions (B, T, d) through every equation.",
                "intuition": "Every layer in a neural net is just a structured way of reshaping, projecting, and mixing arrays of numbers.",
                "search_query": "matrix multiplication tensor dimensions deep learning",
                "target_level": 2,
                "video": {
                    "title": "Essence of Linear Algebra (3Blue1Brown)",
                    "url": "https://www.youtube.com/playlist?list=PLZHQObOWTQDPD3MizzM2xVFitgF8hE_ab",
                    "channel": "3Blue1Brown",
                    "type": "YouTube Playlist",
                },
                "blog": {
                    "title": "Tensors from First Principles",
                    "url": "https://jalammar.github.io/visual-numpy/",
                    "author": "Jay Alammar",
                    "type": "Visual Guide",
                },
            },
            {
                "slug": "probability-entropy-mle",
                "concept": "Probability, cross-entropy & KL divergence",
                "prereqs": ["vectors-matrices-tensors"],
                "why_papers": "Language models, diffusion, RLHF, and VAEs all minimize cross-entropy or KL divergence.",
                "intuition": "Cross-entropy measures how surprised a model is by the true next token; KL measures how far one distribution drifts from another.",
                "search_query": "cross entropy KL divergence language modeling",
                "target_level": 2,
                "video": {
                    "title": "A Friendly Introduction to Cross-Entropy Loss",
                    "url": "https://www.youtube.com/watch?v=6ArSys5qHAU",
                    "channel": "StatQuest",
                    "type": "YouTube Video",
                },
                "blog": {
                    "title": "Visual Information Theory: Entropy & KL Divergence",
                    "url": "https://colah.github.io/posts/2015-09-Visual-Information/",
                    "author": "Chris Olah",
                    "type": "Interactive Blog",
                },
            },
            {
                "slug": "backprop-autodiff",
                "concept": "Backprop & autodiff",
                "prereqs": ["vectors-matrices-tensors"],
                "why_papers": "Explains vanishing gradients, residual connections, activation checkpointing, and VRAM limits.",
                "intuition": "Apply the chain rule backwards along a computation graph so every parameter knows how much it caused the error.",
                "search_query": "backpropagation activation checkpointing memory",
                "target_level": 3,
                "video": {
                    "title": "Building micrograd: Backpropagation from scratch",
                    "url": "https://www.youtube.com/watch?v=VMj-3S1tku0",
                    "channel": "Andrej Karpathy",
                    "type": "YouTube Masterclass",
                },
                "blog": {
                    "title": "Calculus on Computational Graphs: Backpropagation",
                    "url": "https://colah.github.io/posts/2015-08-Backprop/",
                    "author": "Chris Olah",
                    "type": "Classic Post",
                },
            },
        ],
    },
    {
        "id": "stage-1",
        "order": 1,
        "title": "Stage 1 · Core Deep Learning Mechanics",
        "subtitle": "Understand how neural networks actually train, stabilize, and scale.",
        "goal": "Predict why training diverges or generalizes when reading Methods & Ablations.",
        "nodes": [
            {
                "slug": "optimization-adam",
                "concept": "Optimization (SGD/Adam, LR schedules)",
                "prereqs": ["backprop-autodiff"],
                "why_papers": "Almost every training paper tweaks AdamW, warmup, cosine decay, or weight decay.",
                "intuition": "Momentum smooths noisy gradient steps; Adam adapts step size per parameter using running variance.",
                "search_query": "AdamW muon learning rate schedule optimization",
                "target_level": 2,
                "video": {
                    "title": "Adam Optimizer Explained with Math & Intuition",
                    "url": "https://www.youtube.com/watch?v=JXQT_vxqwIs",
                    "channel": "StatQuest",
                    "type": "YouTube Video",
                },
                "blog": {
                    "title": "Why AdamW Matters: Decoupled Weight Decay",
                    "url": "https://www.fast.ai/posts/2018-07-02-adamw.html",
                    "author": "Sylvain Gugger & Jeremy Howard",
                    "type": "Blog Post",
                },
            },
            {
                "slug": "normalization-residuals",
                "concept": "Residual streams & LayerNorm/RMSNorm",
                "prereqs": ["backprop-autodiff"],
                "why_papers": "Modern transformers are 'residual stream' highways with Pre-Norm blocks reading/writing to them.",
                "intuition": "x + f(x) preserves a clean gradient highway; RMSNorm stops activations from exploding across 80+ layers.",
                "search_query": "residual stream RMSNorm pre-norm transformer stability",
                "target_level": 2,
                "video": {
                    "title": "Deep Residual Learning (ResNet Explained)",
                    "url": "https://www.youtube.com/watch?v=ZILIbUvp5lk",
                    "channel": "Yannic Kilcher",
                    "type": "YouTube Paper Walkthrough",
                },
                "blog": {
                    "title": "A Mathematical Framework for Transformer Circuits",
                    "url": "https://transformer-circuits.pub/2021/framework/index.html",
                    "author": "Anthropic Research",
                    "type": "Foundational Paper/Blog",
                },
            },
            {
                "slug": "attention-softmax",
                "concept": "Attention / softmax scaling",
                "prereqs": ["vectors-matrices-tensors", "probability-entropy-mle"],
                "why_papers": "The foundational building block behind LLMs, ViTs, FlashAttention, and KV caching.",
                "intuition": "Queries search Keys to compute relevance weights (via softmax), then blend Values; √d_k prevents softmax saturation.",
                "search_query": "self attention scaled dot product flashattention",
                "target_level": 3,
                "video": {
                    "title": "Attention in Transformers, Visually Explained",
                    "url": "https://www.youtube.com/watch?v=eMlx5fFNoYc",
                    "channel": "3Blue1Brown",
                    "type": "YouTube Visualizer",
                },
                "blog": {
                    "title": "The Illustrated Transformer",
                    "url": "https://jalammar.github.io/illustrated-transformer/",
                    "author": "Jay Alammar",
                    "type": "Definitive Guide",
                },
            },
        ],
    },
    {
        "id": "stage-2",
        "order": 2,
        "title": "Stage 2 · Modern LLM & Generative Architectures",
        "subtitle": "Read frontier LLM, multimodal, and diffusion papers fluently.",
        "goal": "Spot architectural trade-offs (quality vs. compute vs. memory) in Section 3.",
        "nodes": [
            {
                "slug": "transformer-kv-cache",
                "concept": "Transformer architecture, RoPE & KV cache",
                "prereqs": ["attention-softmax", "normalization-residuals"],
                "why_papers": "Decode speed and GPU memory bills in production products are dominated by KV cache size.",
                "intuition": "Instead of recomputing past tokens' Keys and Values at every generated token, cache them in VRAM.",
                "search_query": "KV cache compression GQA MLA RoPE long context",
                "target_level": 3,
                "video": {
                    "title": "Let's build GPT: from scratch, in code, spelled out",
                    "url": "https://www.youtube.com/watch?v=kCc8FmEb1nY",
                    "channel": "Andrej Karpathy",
                    "type": "YouTube Masterclass (2h)",
                },
                "blog": {
                    "title": "Transformer Inference Arithmetic & Memory",
                    "url": "https://kipp.ly/transformer-inference-arithmetic/",
                    "author": "Kipply",
                    "type": "Systems Deep Dive",
                },
            },
            {
                "slug": "moe-routing",
                "concept": "Mixture of Experts (MoE) & sparse compute",
                "prereqs": ["transformer-kv-cache"],
                "why_papers": "Frontier models decouple parameter capacity from per-token FLOPs using sparse routing.",
                "intuition": "A lightweight router sends each token to only 2 out of 64 expert MLPs—giving big-model knowledge at small-model FLOPs.",
                "search_query": "mixture of experts sparse routing load balancing",
                "target_level": 2,
                "video": {
                    "title": "Mixture of Experts (MoE) Explained",
                    "url": "https://www.youtube.com/watch?v=2tT1rYd8WnE",
                    "channel": "AI Coffee Break with Letitia",
                    "type": "YouTube Explainer",
                },
                "blog": {
                    "title": "Mixture of Experts Explained",
                    "url": "https://huggingface.co/blog/moe",
                    "author": "Hugging Face Blog",
                    "type": "Comprehensive Tutorial",
                },
            },
            {
                "slug": "scaling-laws",
                "concept": "Scaling laws",
                "prereqs": ["optimization-adam", "transformer-kv-cache"],
                "why_papers": "Separates true algorithmic breakthroughs from 'they just trained on 5x more tokens/compute'.",
                "intuition": "Loss drops predictably as a power law with compute, parameters, and tokens—Chinchilla balances params vs. data.",
                "search_query": "neural scaling laws chinchilla compute optimal",
                "target_level": 3,
                "video": {
                    "title": "Training Compute-Optimal Large Language Models (Chinchilla)",
                    "url": "https://www.youtube.com/watch?v=52K_Qv_e_h4",
                    "channel": "Yannic Kilcher",
                    "type": "YouTube Paper Review",
                },
                "blog": {
                    "title": "Chinchilla's Wild Implications",
                    "url": "https://www.lesswrong.com/posts/6Fpvch8RR2qiheb4C/chinchilla-s-wild-implications",
                    "author": "LessWrong",
                    "type": "Analysis",
                },
            },
            {
                "slug": "diffusion-flow-matching",
                "concept": "Diffusion & flow matching",
                "prereqs": ["probability-entropy-mle", "optimization-adam"],
                "why_papers": "Powers modern image, video, molecule, and robotics action generation papers.",
                "intuition": "Learn to reverse gradual Gaussian noise corruption step-by-step, turning pure noise into structured samples.",
                "search_query": "flow matching diffusion transformers DiT",
                "target_level": 2,
                "video": {
                    "title": "How Diffusion Models Work",
                    "url": "https://www.youtube.com/watch?v=1CIpzeNxIhU",
                    "channel": "Computerphile",
                    "type": "YouTube Intuition",
                },
                "blog": {
                    "title": "What are Diffusion Models?",
                    "url": "https://lilianweng.github.io/posts/2021-07-11-diffusion-models/",
                    "author": "Lilian Weng (OpenAI)",
                    "type": "Rigorous Math Guide",
                },
            },
        ],
    },
    {
        "id": "stage-3",
        "order": 3,
        "title": "Stage 3 · Post-Training, Agents & Production Systems",
        "subtitle": "What separates impressive demos from reliable, defensible AI products.",
        "goal": "Evaluate reasoning papers, retrieval systems, and inference unit economics critically.",
        "nodes": [
            {
                "slug": "post-training-rl",
                "concept": "RLHF, DPO & verifiable reasoning RL",
                "prereqs": ["probability-entropy-mle", "transformer-kv-cache"],
                "why_papers": "Reasoning models (test-time compute, GRPO, RLVR) all live here.",
                "intuition": "Pretraining teaches knowledge; post-training shapes behavior using preferences (DPO) or verifiable rewards (math/code).",
                "search_query": "GRPO DPO reinforcement learning verifiable rewards reasoning",
                "target_level": 3,
                "video": {
                    "title": "RLHF: Reinforcement Learning from Human Feedback",
                    "url": "https://www.youtube.com/watch?v=2MBJOuVq380",
                    "channel": "Hugging Face",
                    "type": "YouTube Lecture",
                },
                "blog": {
                    "title": "Illustrating Reinforcement Learning from Human Feedback (RLHF)",
                    "url": "https://huggingface.co/blog/rlhf",
                    "author": "Nathan Lambert",
                    "type": "Illustrated Guide",
                },
            },
            {
                "slug": "rag-retrieval-evals",
                "concept": "RAG / retrieval evals",
                "prereqs": ["vectors-matrices-tensors", "transformer-kv-cache"],
                "why_papers": "Most B2B AI products succeed or fail on retrieval recall, chunking, reranking, and hallucination control.",
                "intuition": "Embed queries and chunks into semantic vector space, combine with BM25 lexical search, and measure Recall@k + faithfulness.",
                "search_query": "retrieval augmented generation hybrid search reranking evaluation",
                "target_level": 3,
                "video": {
                    "title": "Advanced RAG Architecture & Evaluation",
                    "url": "https://www.youtube.com/watch?v=wd7TZ4w1mSw",
                    "channel": "DeepLearning.AI",
                    "type": "YouTube Course Preview",
                },
                "blog": {
                    "title": "A Survey on RAG for LLMs: Methods & Evals",
                    "url": "https://arxiv.org/abs/2312.10997",
                    "author": "Gao et al.",
                    "type": "Comprehensive Survey",
                },
            },
            {
                "slug": "llm-agents-tools",
                "concept": "LLM agents & tool use",
                "prereqs": ["post-training-rl", "rag-retrieval-evals"],
                "why_papers": "Turns passive chatbots into software that acts, verifies, and recovers from errors.",
                "intuition": "A loop of Observe → Plan → Call Tool → Verify State, bounded by strict evals and cost/latency budgets.",
                "search_query": "LLM agents tool use planning memory verification",
                "target_level": 3,
                "video": {
                    "title": "Introduction to AI Agents & Workflows",
                    "url": "https://www.youtube.com/watch?v=sal78ACtGTc",
                    "channel": "Andrew Ng",
                    "type": "YouTube Keynote",
                },
                "blog": {
                    "title": "LLM Powered Autonomous Agents",
                    "url": "https://lilianweng.github.io/posts/2023-06-23-agent/",
                    "author": "Lilian Weng",
                    "type": "Gold Standard Overview",
                },
            },
            {
                "slug": "efficient-inference",
                "concept": "Quantization, distillation & speculative decoding",
                "prereqs": ["transformer-kv-cache"],
                "why_papers": "Directly determines gross margin ($/1M tokens) and latency UX of your AI product.",
                "intuition": "Quantize weights (FP16 → INT4) to shrink memory bandwidth; distill big teachers into fast domain students.",
                "search_query": "quantization speculative decoding distillation inference latency",
                "target_level": 3,
                "video": {
                    "title": "Quantization in Deep Learning: INT8 / INT4 Explained",
                    "url": "https://www.youtube.com/watch?v=0VdNflU08yA",
                    "channel": "Umar Jamil",
                    "type": "YouTube Implementation",
                },
                "blog": {
                    "title": "Large Transformer Model Inference Optimization",
                    "url": "https://lilianweng.github.io/posts/2023-01-10-inference-optimization/",
                    "author": "Lilian Weng",
                    "type": "In-Depth Systems Post",
                },
            },
            {
                "slug": "evals-failure-analysis",
                "concept": "Evals & failure analysis",
                "prereqs": ["rag-retrieval-evals"],
                "why_papers": "Spots benchmark contamination, cherry-picked baselines, and production edge cases.",
                "intuition": "Build your own dirty-data test set that mirrors real users—academic MMLU scores rarely predict production failure.",
                "search_query": "LLM evaluation benchmark contamination error analysis",
                "target_level": 4,
                "video": {
                    "title": "Building Evals for LLM Applications",
                    "url": "https://www.youtube.com/watch?v=xTf-9v5n7lU",
                    "channel": "Weights & Biases",
                    "type": "YouTube Talk",
                },
                "blog": {
                    "title": "What We Learned from a Year of Building with LLMs",
                    "url": "https://applied-llms.org/",
                    "author": "Shreya Shankar, Eugene Yan et al.",
                    "type": "Production Field Guide",
                },
            },
        ],
    },
    {
        "id": "stage-4",
        "order": 4,
        "title": "Stage 4 · Cross-Domain Industrial & Scientific AI",
        "subtitle": "Apply AI/ML to real-world fields (rubber/polymers, manufacturing, materials, bio).",
        "goal": "Spot high-moat products where standard LLMs fail and specialized ML creates 10x value.",
        "nodes": [
            {
                "slug": "surrogate-models-small-data",
                "concept": "Surrogate models on small data",
                "prereqs": ["optimization-adam"],
                "why_papers": "Physical labs (rubber compounding, alloys, chemistry) have 50–500 expensive trials, not millions of rows.",
                "intuition": "Train fast ML predictors (Tree ensembles, TabPFN, GPs) to approximate slow/costly physical lab tests.",
                "search_query": "surrogate model materials formulation small dataset",
                "target_level": 3,
                "video": {
                    "title": "Surrogate Modeling & Active Learning in Engineering",
                    "url": "https://www.youtube.com/watch?v=b0pe_l4L00c",
                    "channel": "Steve Brunton",
                    "type": "YouTube Lecture",
                },
                "blog": {
                    "title": "Machine Learning for Materials Discovery",
                    "url": "https://towardsdatascience.com/machine-learning-for-materials-science-part-1-3a0595304b77",
                    "author": "Towards Data Science",
                    "type": "Domain Guide",
                },
            },
            {
                "slug": "bayesian-optimization-gp",
                "concept": "Bayesian optimization / Gaussian processes",
                "prereqs": ["probability-entropy-mle", "surrogate-models-small-data"],
                "why_papers": "The gold standard for closed-loop R&D: choosing the next best experiment under uncertainty.",
                "intuition": "GPs predict both mean AND uncertainty; an acquisition function balances exploiting good recipes vs. exploring unknowns.",
                "search_query": "bayesian optimization experimental design formulation",
                "target_level": 3,
                "video": {
                    "title": "Gaussian Processes & Bayesian Optimization Explained",
                    "url": "https://www.youtube.com/watch?v=M-NTk29_IB8",
                    "channel": "Arxiv Insights",
                    "type": "YouTube Visual Intuition",
                },
                "blog": {
                    "title": "A Visual Exploration of Gaussian Processes",
                    "url": "https://distill.pub/2019/visual-exploration-gaussian-processes/",
                    "author": "Distill.pub",
                    "type": "Interactive Visual Guide",
                },
            },
            {
                "slug": "physics-informed-ml",
                "concept": "Physics-informed ML",
                "prereqs": ["backprop-autodiff", "surrogate-models-small-data"],
                "why_papers": "Embeds conservation laws, curing kinetics, or PDEs into loss functions so models generalize outside training data.",
                "intuition": "Penalize predictions that violate physics equations—dramatically reducing data needed in engineering applications.",
                "search_query": "physics-informed neural network engineering materials",
                "target_level": 2,
                "video": {
                    "title": "Physics Informed Neural Networks (PINNs)",
                    "url": "https://www.youtube.com/watch?v=hDuY8v8B7v0",
                    "channel": "Steve Brunton",
                    "type": "YouTube Deep Dive",
                },
                "blog": {
                    "title": "Physics-Informed Neural Networks: A Primer",
                    "url": "https://maziarraissi.github.io/PINNs/",
                    "author": "Maziar Raissi (Brown Univ)",
                    "type": "Foundational Reference",
                },
            },
        ],
    },
]


def _match_mastery(concept: str, mastery_rows: list[dict]) -> dict | None:
    key = concept.strip().lower()
    for r in mastery_rows:
        rk = r["concept"].strip().lower()
        if rk == key or key in rk or rk in key:
            return r
    return None


def all_nodes() -> list[dict]:
    return [n for s in STAGES for n in s["nodes"]]


def find_node(slug: str) -> tuple[dict, dict] | tuple[None, None]:
    for s in STAGES:
        for n in s["nodes"]:
            if n["slug"] == slug:
                return s, n
    return None, None


def build_roadmap() -> dict:
    """Return stages enriched with live mastery levels, readiness status, and overall progress."""
    mastery_rows = tutor.read_mastery()
    level_by_slug: dict[str, int] = {}
    enriched_stages = []

    total_nodes = 0
    started_nodes = 0
    mastered_nodes = 0

    for stage in STAGES:
        nodes_out = []
        stage_pts = 0
        for n in stage["nodes"]:
            m = _match_mastery(n["concept"], mastery_rows)
            lvl = int(m["level"]) if m else 0
            level_by_slug[n["slug"]] = lvl
            total_nodes += 1
            if lvl >= 1:
                started_nodes += 1
            if lvl >= n["target_level"]:
                mastered_nodes += 1
            stage_pts += min(lvl, 4)

            prereq_missing = [p for p in n["prereqs"] if level_by_slug.get(p, 0) < 1]
            status = "mastered" if lvl >= n["target_level"] else ("learning" if lvl >= 1 else ("ready" if not prereq_missing else "locked"))
            nodes_out.append({
                **n,
                "level": lvl,
                "evidence": m["evidence"] if m else "",
                "touched": m["touched"] if m else "",
                "papers": m["papers"] if m else "",
                "status": status,
                "prereq_missing": prereq_missing,
            })
        max_pts = len(stage["nodes"]) * 4
        pct = round(100 * stage_pts / max_pts) if max_pts else 0
        enriched_stages.append({**stage, "nodes": nodes_out, "pct": pct})

    overall_pct = round(100 * sum(s["pct"] for s in enriched_stages) / len(enriched_stages)) if enriched_stages else 0
    return {
        "stages": enriched_stages,
        "total": total_nodes,
        "started": started_nodes,
        "mastered": mastered_nodes,
        "overall_pct": overall_pct,
    }
