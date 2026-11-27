# Running the brain from an agent (Claude Code / Antigravity), $0

The app never calls a paid LLM. An agent chat can stand in for the copy-paste step:

1. `fpair-env/bin/brain today` — see today's must-know list (ids like `arxiv:2611.34923`).
2. Open `http://127.0.0.1:8000/prompt/deep/<id>` (or ask the agent to build it with `brain.prompts`).
3. The agent writes its answer — in the exact YAML-front-matter format the prompt specifies — to a file,
   e.g. `/tmp/answer.md`, then runs `fpair-env/bin/brain ingest /tmp/answer.md`.
4. `brain ingest` validates, files the note into library/ or synthesis/, updates tutor/ (mastery, reviews, ideas),
   and re-indexes the graph. If it prints problems, fix the YAML and retry.
