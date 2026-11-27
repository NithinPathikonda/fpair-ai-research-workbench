# Spaced Review Queue
Format: `- [ ] DUE | sSTEP | concept | question || answer` — steps follow +1, +3, +7, +21, +60, +120 days.
The UI (Tutor page) grades these; you can also edit by hand.

## Due
- [ ] 2026-11-28 | s0 | multimodal alignment | Predict: what happens if you enable long chain-of-thought 'thinking mode' on a multimodal medical model during image perception tasks? || Text-based medical reasoning improves (+9.62% on average), but raw visual perception stays flat or degrades (e.g., Qwen3-VL-Thinking loses perception accuracy vs. Instruct) because extra text tokens do not fix visual encoder representations.
- [ ] 2026-11-28 | s0 | catastrophic forgetting | Why does Sage-Med mix 'independent reference replay' (teacher-forced supervised loss) directly into its GRPO reinforcement learning loop? || To anchor policy updates to ground-truth clinical facts and prevent catastrophic forgetting or reward hacking as the adaptive RL sampler shifts weights toward high-variance prompts.
- [ ] 2026-11-28 | s0 | data curation pipelines | Why did pretraining on a curated 30M balanced subset beat pretraining on the full 83.8M pool by 1.56 percentage points? || Information density and modality balance matter more than raw token volume; noisy, duplicate, or modality-skewed medical data dilutes visual-semantic alignment.
- [ ] 2026-11-28 | s0 | reinforcement learning with verifiable rewards | In Sage-Med's RL data filtering, why do they keep prompts where 2 to 6 out of 8 rollouts succeed and discard 0/8 or 8/8 prompts? || Group Relative Policy Optimization (GRPO) computes advantages relative to the group mean; if all 8 rollouts get the same reward (all 0 or all 1), the advantage variance is zero and produces zero learning gradient.

## Done log
(empty)
