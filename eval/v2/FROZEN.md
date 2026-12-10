# Freeze record (written 2026-12-10 ~16:52 America/Caracas, BEFORE any v2 prompt existed)

Copied byte-for-byte from /workspace/routing-eval/ (v1) into ./frozen/:
`strategies.py` (baseline, baseline+shipped Jev, rules-only, Jev-only b1-b6, b4 skills/tags override, hybrid),
`run_jev.py` (all Jev prompts: A 4-way+ctx, B msg-only, C shipped 3-way, D generic), `jev_client.py`, `score.py` (v1 scorer/cost model), `rubric.md`.

SHA-256 per file: see frozen/SHA256SUMS. Combined hash of strategies.py+run_jev.py+jev_client.py (the decision logic):
`55a5188e72c270691c8873a181e5994ea9108092bd72a8d70af603ec502d38eb`

Rules for this evaluation:
- No rule, threshold, keyword, Jev prompt or fallback in frozen/ is edited after v2 data exists. `verify_freeze.sh` re-checks the hashes and is run again at the end (output recorded in results-v2.md).
- v2 scoring code (`score_v2.py`) is new analysis code (labels, CIs, kappa, McNemar); it imports the frozen strategies unchanged.
- Any fix suggested by v2 errors is reported separately as "post-hoc" in results-v2.md, never in the headline.
- Prices re-fetched at 16:52 (prices-snapshot.json): identical to v1 (DeepSeek $0.02/$0.20 per M, the "new" price).
