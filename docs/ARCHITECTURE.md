# Architecture

1. **Collection:** reads configured public Telegram channel pages.
2. **Persistence:** stores posts and analysis in local JSON under `data/`.
3. **Analysis:** sends bounded post batches to Gemini and validates structured output.
4. **Scoring:** computes deterministic scores and policy decisions in Python.
5. **Selection:** prioritizes eligible content while avoiding starvation.
6. **Optional delivery:** Telegram and Bale sender modules exist, but no delivery workflow is included in this public preview.

Model output and source posts are untrusted data. Schema validation, deterministic policy, and human review remain necessary. Scores are prioritization signals, not factuality guarantees.

The initial public CI runs offline tests only. It has no scheduled collection, Gemini call, or real-message delivery job.
