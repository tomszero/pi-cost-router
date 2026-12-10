# Routing evaluation: should routing look at context size and task type, and can Jev replace the rules?

Run on 2026-12-10 (America/Caracas). Offline evaluation: **nothing in the repo was changed or pushed.**
Files: `rubric.md` (written first), `dataset.json` (43 items), `strategies.py` (baseline, rules, hybrid), `jev_client.py` + `run_jev.py` (live Jev calls), `score.py` (metrics, produces the tables below), `jev_runs.json` (raw Jev answers, probabilities, latencies, costs for both runs), `prices-snapshot.json`.
Reproduce: `python3 run_jev.py run1 && python3 run_jev.py run2 && python3 score.py` (needs `OPENROUTER_API_KEY`; it is read from the environment and never written anywhere).

## Read this first: what the numbers can and cannot tell you
- **The labels are mine**, written by one person from a rubric that I also wrote. There is no ground truth that "Kimi is enough for X". The `acceptable` column marks 11 borderline items; "lenient" accuracy counts those as correct.
- **The prompts are synthetic**, 43 items, hand-written to cover categories. n=43 means a 95% interval of about ±9 points: **rules-only (91%), Jev-only (91–95%) and hybrid (88–91%) are statistically indistinguishable.** Only the gaps against the baseline (44%) and the shipped Jev prompt (58–65%) are large enough to mean something.
- **Circularity.** The rules, the Jev criteria and the rubric all came from the same head that wrote the dataset, so both the rules and the Jev criteria are close to "the rubric restated". I tried to measure this for Jev with an ablation (variant D: criteria rewritten in generic words with no domain examples): accuracy dropped by 5–7 points. The honest reading is "Jev follows a rubric well", not "Jev knows which tasks are hard". The rules were written once and not tuned after seeing results (I report v1), but I could not do the same blind ablation for them.
- **Cost figures are estimates** (see "Cost model"), and they ignore the cost of under-routing (retries, failed work, human time). The baseline looks cheap ($4/100 sessions) only because it sends hard work to the free model.
- **No model-quality testing.** I never ran Muse, Kimi or Opus on these tasks, so "Muse is good enough for label-muse items" is an assumption, not a measurement.
- The mix is deliberately balanced (35% muse, 12% deepseek, 35% kimi, 19% opus). Real traffic will have far fewer Opus-worthy sessions, so absolute $/100 sessions here are too high; compare strategies against each other.

## Headline (run1; n=43)
| strategy | strict acc | lenient acc | under-routed | over-routed | unnecessary opus | est. USD/100 sessions |
|---|---|---|---|---|---|---|
| 0 baseline: shipped rules (skills/tags only), Jev off | 44% | 58% | 19 | 0 | 0 | $4.2 |
| 0b baseline + shipped Jev (routine/planning/hard, 1st msg) | 63% | 77% | 7 | 5 | 5 | $20.8 |
| a rules-only (extended: ctx thresholds, keywords, file counts) | 91% | 93% | 2 | 2 | 0 | $29.5 |
| b2 Jev-only (new 4-way prompt + ctx), guarded | 93% | 98% | 2 | 1 | 1 | $26.1 + $0.003 |
| b4 Jev 4-way, skills/tags override | 95% | 100% | 1 | 1 | 1 | $27.7 + $0.002 |
| b5 Jev-only, generic criteria (ablation) | 86% | 88% | 3 | 3 | 0 | $26.2 + $0.002 |
| c hybrid (rules if confident, else Jev on 11 of 43) | 91% | 93% | 1 | 3 | 1 | $30.5 + $0.001 |
| reference: oracle (labels) | 100% | 100% | 0 | 0 | 0 | $28.3 |

Run2 (same prompts, Jev called again): baseline+shipped Jev 65%, b2 91%, b4 93%, b5 86%, hybrid 88%; rules unchanged (deterministic). Full tables for both runs, confusion matrices, per-item predictions and 95% intervals are below.

## Jev behaviour
- **Latency** (344 calls from this box, includes network): p50 **158 ms**, p95 **217 ms** for the 4-way prompt (all variants: p50 147-169 ms, p95 193-268 ms).
- **Failures/timeouts:** **1 of 344** (a 4 s timeout, variant D, p38 in run1). With the shipped fallback (baseline rules) that Opus-worthy item (security audit) fell back to Muse, which is the costly direction. The fallback should be "rules-only", not "Muse".
- **Consistency:** the top label was identical across the two runs for 42/43 (A, B), 43/43 (C) and 40/43 (D) items. Max probability change 0.12. The flipping items are the ones where Jev had low confidence (p16 bulk change at P=0.52). Low-P answers are the unstable ones, so the probability is usable as a confidence signal.
- **Cost:** about $0.00002-0.00003 per call (~$0.003 per 100 sessions). Negligible.
- **Does context size help?** Variant A (message + context size + skill + position) vs B (message only): the top label differed on **1 of 43 items, and that item flipped between runs anyway**. In this dataset the context size was almost always redundant with the wording of the message, so I cannot show that giving Jev the token count helps. It also didn't hurt. The generic-criteria ablation (D) showed context can mislead: with vague criteria, Jev sent two trivial messages to Kimi (p12 "where is the rate limiting middleware configured?", p14 "run the tests again" at 120k context).

## Main error patterns
1. **Baseline (shipped rules)**: 19/43 under-routed. It only sees skills and tags, so every Kimi-worthy and Opus-worthy task without a skill goes to Muse: 7/8 opus items, 12/15 kimi items. It also sends sensitive-data prompts (p19, p20) to the free slug.
2. **Shipped Jev prompt (routine/planning/hard)**: 5 unnecessary Opus calls out of 30. "hard" fires for ordinary multi-file refactors/debugging (p28 Jest to Vitest, p31 re-render bug, p33 Next.js build time) and even for the sensitive-data script (p20). Changing `hardTarget` to `kimi` removes the over-routing but then Opus-worthy items (deadlock, ledger, JWT audit, crypto review, migration) land on Kimi: 58% strict, 13 under-routed. The 3-way label can't separate "hard to think" from "big".
3. **Rules-only**: 3 misses and each was *confident*. p09 "Implement ticket 7" matched the planning keyword `ticket` (over-routed to Kimi); p18 "remaining 18 endpoints" was counted as 18 files, so it looked like a multi-file refactor and went to Kimi instead of the bulk/DeepSeek bucket; p29 "add OAuth2 login" has no keyword and fell through the default to Muse (under-routed). Keywords miss anything phrased without the expected word, and file-count counting needs to know the difference between "18 endpoints to edit mechanically" and "18 files to reason about".
4. **Jev-only**: its remaining errors are policy items, not difficulty items: it routes `improve-codebase-architecture` (a skill that I defined as an Opus policy) to Kimi at P=1.0 (p42), since nothing in the message says "hard"; and two label-borderline items (p32 flaky test to Opus, p37 memory leak to Kimi) landed on the other acceptable answer. With skills/tags overriding (b4) it has zero lenient misses.
5. **Hybrid**: not better than either parent. Rules are "confident" on 32 of 43 items and 3 of those 32 are wrong (the three above), so deferring only the 11 ambiguous items to Jev cannot fix them. In addition, Jev wasn't asked about items where it would have been right. The rules' confidence flag is weaker than Jev's own probability.
6. **Context-size rules**: in the rules, "ctx >= 60k and the message is not mechanical" correctly moved 8/9 big-context items. The trap that must be avoided is bumping on context size alone: p14 (120k, "run the tests again") and p15 (30k, "same change in staging") must stay on Muse; the rule checks message length/keywords.

## Recommendation
- **Keep Muse as the default** for ordinary messages. In this dataset 35% of the sessions are Muse-label and another 12% are cheap-executor work, and the evidence of damage is not about Muse as default but about the lack of triggers above it (baseline under-routes 19/43). I did not test Muse's real quality, so keep the existing error escalation (2 tool errors to Kimi, 4 to Opus) as the safety net.
- **Add rules (in this order, all cheap and deterministic):**
  1. explicit skills/tags first (unchanged);
  2. sensitive-content keywords (customer data, prod secrets, `sk_live`, `.env` pasted) to the paid DeepSeek slug (which has `data_collection: deny`), never the free slug;
  3. short trivial messages (typo, rename, bump, where is, run tests) stay on Muse even when they contain scary words or the context is huge;
  4. planning words (design, architecture, spec, epic, trade-offs) and multi-file/refactor words or an explicit count of 5+ files go to Kimi; use `\bticket \d` style exclusions so "implement ticket 7" doesn't count as planning;
  5. corroborated Opus words (two of: deadlock, race, replay, vulnerability, crypto/nonce, ledger, zero-downtime, intermittent, "didn't work either") go to Opus; one word + debugging or big context is enough;
  6. context bump: ctx >= 60k AND a non-mechanical message (long or synthesis words) goes to at least Kimi; never to Opus on context alone; `code-review` at 60k+ goes to Kimi;
  7. bulk work with "remaining N" or more than 30 files goes to DeepSeek (many requests; the free slug has a 50/day cap), and do not count "endpoints/call sites" as reasoning files when the verb is mechanical.
- **Jev should supplement rules, not replace them, with the 4-way prompt** (muse/deepseek/kimi/opus plus context size and skill as state) used for everything the explicit rules don't settle, and it should replace the shipped 3-way prompt (which over-routes to Opus). Practical shape = row b4: skills/tags/privacy rules win; Jev decides the rest; Opus only if P(opus) >= 0.7 else Kimi; on timeout or error fall back to the keyword rules (not to Muse). Reasons: (1) it was the best row (95% strict, 100% lenient) at ~$0.00003 per call and ~160 ms; (2) it is more flexible with phrasing than keywords (the OAuth item, "ticket 7"). Reasons not to let it replace the rules: (1) it needs a written rubric, and quality fell to 86-88% with generic criteria, so the prompt is part of the code and must be tested; (2) it's a network dependency, with 1 timeout in 344 calls; (3) it can't know policy decisions, like the skill-to-Opus mapping; (4) the difference from rules-only (91%) is within noise at n=43. If you only add one thing, add the keyword rules above, since they gave 91% with zero API cost and zero latency.
- **Before relying on this**, gather 100+ real first messages (log with `PI_COST_ROUTER_LOG`), label them blind to the router output, and re-run `score.py`. Also worth testing but not tried here: `typesafe/jev-router` (listed on OpenRouter, a model router with dynamic price) as an alternative to building your own; and feeding Jev a short session summary for follow-up messages (the current router classifies only the first message; 6 of my 43 items were follow-ups with a `session_so_far` summary).

## Cost model (estimate)
Per session on target model m, with prices read from OpenRouter on 2026-12-10 16:35 (America/Caracas) in `prices-snapshot.json` (USD per M tokens, in/out): Muse free 0/0; DeepSeek v4.1 Flash 1017 **0.02 / 0.20** (cache read 0.001; it was 0.045 / 0.25 in my earlier test today, so it changed or I misread it); Kimi K3.1 Pro 0.253 / 8.1 (cache read 0.18); Opus 5.5 4 / 20 (cache write 5, read 0.2); Jev 1.14 0.042 / 0.
cost = ctx x (cache-write price) for the first request + (N-1) x ctx x (cache-read price) + N x 400 fresh input tokens + output tokens x output price, where N = estimated agent requests and output = estimated tokens (both hand-guessed per item, in `dataset.json`). The context is held constant over the session (reality: it grows, so costs are understated). Muse cost is $0 (free slug). Of the oracle's money, 70% goes to the 8 Opus sessions and 30% to Kimi, so the cost columns mostly measure "how many Opus sessions did you buy", and the single biggest lever is not sending Opus work to Opus unnecessarily (Jev b2: 1 such item, hybrid: 1, rules: 0).

---
# Detailed results (generated by score.py)

## Jev latency, failures, spend

| variant | calls | failures/timeouts (4 s) | p50 ms | p95 ms | max ms | sum cost |
|---|---|---|---|---|---|---|
| A_target_ctx | 86 | 0 | 158 | 217 | 305 | $0.00224 |
| B_target_msgonly | 86 | 0 | 147 | 193 | 323 | $0.00210 |
| C_legacy_kind | 86 | 0 | 152 | 211 | 366 | $0.00164 |
| D_generic_ctx | 86 | 1 | 169 | 268 | 4003 | $0.00180 |

Sum of per-call costs reported by OpenRouter for all Jev calls: **$0.00778** (344 calls).

## Jev run-to-run consistency (run1 vs run2)

| variant | same top label | max abs prob diff | flipped items |
|---|---|---|---|
| A_target_ctx | 42/43 | 0.120 | p16 |
| B_target_msgonly | 42/43 | 0.080 | p16 |
| C_legacy_kind | 43/43 | 0.050 | none |
| D_generic_ctx | 40/43 | 0.110 | p12, p20 |

## Headline results (run1; n=43; model cost = estimate, Jev cost measured)

| strategy | strict acc | lenient acc | under-routed (strict) | under (lenient) | over-routed | unnecessary opus | lateral muse↔ds | privacy miss | est. USD / 100 sessions (models + Jev) | Jev calls |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 19/43 (44%) | 25/43 (58%) | 19 | 16 | 0 | 0 | 5 | 2 | $4.22 + $0.000 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 27/43 (63%) | 33/43 (77%) | 7 | 5 | 5 | 5 | 4 | 1 | $20.76 + $0.001 | 30 |
| 0c baseline + shipped Jev with hardTarget=kimi | 25/43 (58%) | 31/43 (72%) | 13 | 10 | 1 | 0 | 4 | 1 | $12.24 + $0.001 | 30 |
| a rules-only (extended) | 39/43 (91%) | 40/43 (93%) | 2 | 1 | 2 | 0 | 0 | 0 | $29.46 + $0.000 | 0 |
| b1 Jev-only, 4-way+ctx, raw argmax | 40/43 (93%) | 42/43 (98%) | 2 | 1 | 1 | 1 | 0 | 0 | $26.09 + $0.003 | 43 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 40/43 (93%) | 42/43 (98%) | 2 | 1 | 1 | 1 | 0 | 0 | $26.09 + $0.003 | 43 |
| b3 Jev-only, msg only (no ctx), guarded | 39/43 (91%) | 41/43 (95%) | 2 | 1 | 2 | 1 | 0 | 0 | $27.72 + $0.002 | 43 |
| b4 Jev 4-way+ctx, skills/tags override | 41/43 (95%) | 43/43 (100%) | 1 | 0 | 1 | 1 | 0 | 0 | $27.73 + $0.002 | 39 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 37/43 (86%) | 38/43 (88%) | 3 | 2 | 3 | 0 | 0 | 0 | $26.17 + $0.002 | 43 |
| b6 Jev GENERIC criteria, skills/tags override | 38/43 (88%) | 39/43 (91%) | 2 | 1 | 3 | 0 | 0 | 0 | $27.81 + $0.002 | 39 |
| c hybrid (rules if confident, else Jev) | 39/43 (91%) | 40/43 (93%) | 1 | 1 | 3 | 1 | 0 | 0 | $30.45 + $0.001 | 11 |
| ref all-muse | 15/43 (35%) | 21/43 (49%) | 23 | 20 | 0 | 0 | 5 | 2 | $0.00 + $0.000 | 0 |
| ref all-kimi | 15/43 (35%) | 16/43 (37%) | 8 | 7 | 20 | 0 | 0 | 0 | $23.13 + $0.000 | 0 |
| ref all-opus | 8/43 (19%) | 11/43 (26%) | 0 | 0 | 35 | 35 | 0 | 0 | $52.02 + $0.000 | 0 |
| ref oracle (labels) | 43/43 (100%) | 43/43 (100%) | 0 | 0 | 0 | 0 | 0 | 0 | $28.28 + $0.000 | 0 |

## Headline results (run2; n=43; model cost = estimate, Jev cost measured)

| strategy | strict acc | lenient acc | under-routed (strict) | under (lenient) | over-routed | unnecessary opus | lateral muse↔ds | privacy miss | est. USD / 100 sessions (models + Jev) | Jev calls |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 19/43 (44%) | 25/43 (58%) | 19 | 16 | 0 | 0 | 5 | 2 | $4.22 + $0.000 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 28/43 (65%) | 34/43 (79%) | 7 | 5 | 4 | 4 | 4 | 1 | $19.73 + $0.001 | 30 |
| 0c baseline + shipped Jev with hardTarget=kimi | 25/43 (58%) | 31/43 (72%) | 13 | 10 | 1 | 0 | 4 | 1 | $12.24 + $0.001 | 30 |
| a rules-only (extended) | 39/43 (91%) | 40/43 (93%) | 2 | 1 | 2 | 0 | 0 | 0 | $29.46 + $0.000 | 0 |
| b1 Jev-only, 4-way+ctx, raw argmax | 39/43 (91%) | 41/43 (95%) | 2 | 1 | 2 | 1 | 0 | 0 | $27.72 + $0.003 | 43 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 39/43 (91%) | 41/43 (95%) | 2 | 1 | 2 | 1 | 0 | 0 | $27.72 + $0.003 | 43 |
| b3 Jev-only, msg only (no ctx), guarded | 40/43 (93%) | 42/43 (98%) | 2 | 1 | 1 | 1 | 0 | 0 | $26.09 + $0.002 | 43 |
| b4 Jev 4-way+ctx, skills/tags override | 40/43 (93%) | 42/43 (98%) | 1 | 0 | 2 | 1 | 0 | 0 | $29.36 + $0.002 | 39 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 37/43 (86%) | 38/43 (88%) | 3 | 2 | 2 | 0 | 1 | 1 | $26.59 + $0.002 | 43 |
| b6 Jev GENERIC criteria, skills/tags override | 38/43 (88%) | 39/43 (91%) | 2 | 1 | 2 | 0 | 1 | 1 | $28.23 + $0.002 | 39 |
| c hybrid (rules if confident, else Jev) | 38/43 (88%) | 39/43 (91%) | 1 | 1 | 4 | 1 | 0 | 0 | $32.08 + $0.001 | 11 |
| ref all-muse | 15/43 (35%) | 21/43 (49%) | 23 | 20 | 0 | 0 | 5 | 2 | $0.00 + $0.000 | 0 |
| ref all-kimi | 15/43 (35%) | 16/43 (37%) | 8 | 7 | 20 | 0 | 0 | 0 | $23.13 + $0.000 | 0 |
| ref all-opus | 8/43 (19%) | 11/43 (26%) | 0 | 0 | 35 | 35 | 0 | 0 | $52.02 + $0.000 | 0 |
| ref oracle (labels) | 43/43 (100%) | 43/43 (100%) | 0 | 0 | 0 | 0 | 0 | 0 | $28.28 + $0.000 | 0 |

## 95% Wilson intervals on strict accuracy (run1, n=43)

| strategy | strict acc | 95% CI |
|---|---|---|
| 0 baseline (shipped rules, Jev off) | 44% | 30–59% |
| 0b baseline + shipped Jev (3-way, 1st msg) | 63% | 48–76% |
| 0c baseline + shipped Jev with hardTarget=kimi | 58% | 43–72% |
| a rules-only (extended) | 91% | 78–96% |
| b1 Jev-only, 4-way+ctx, raw argmax | 93% | 81–98% |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 93% | 81–98% |
| b3 Jev-only, msg only (no ctx), guarded | 91% | 78–96% |
| b4 Jev 4-way+ctx, skills/tags override | 95% | 85–99% |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 86% | 73–93% |
| b6 Jev GENERIC criteria, skills/tags override | 88% | 76–95% |
| c hybrid (rules if confident, else Jev) | 91% | 78–96% |

## Confusion matrices (run1; rows = label, columns = predicted)

**0 baseline (shipped rules, Jev off)**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=15) | 15 | 0 | 0 | 0 |
| deepseek (n=5) | 5 | 0 | 0 | 0 |
| kimi (n=15) | 12 | 0 | 3 | 0 |
| opus (n=8) | 7 | 0 | 0 | 1 |

**0b baseline + shipped Jev (3-way, 1st msg)**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=15) | 15 | 0 | 0 | 0 |
| deepseek (n=5) | 4 | 0 | 0 | 1 |
| kimi (n=15) | 6 | 0 | 5 | 4 |
| opus (n=8) | 1 | 0 | 0 | 7 |

**0c baseline + shipped Jev with hardTarget=kimi**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=15) | 15 | 0 | 0 | 0 |
| deepseek (n=5) | 4 | 0 | 1 | 0 |
| kimi (n=15) | 6 | 0 | 9 | 0 |
| opus (n=8) | 1 | 0 | 6 | 1 |

**a rules-only (extended)**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=15) | 14 | 0 | 1 | 0 |
| deepseek (n=5) | 0 | 4 | 1 | 0 |
| kimi (n=15) | 2 | 0 | 13 | 0 |
| opus (n=8) | 0 | 0 | 0 | 8 |

**b1 Jev-only, 4-way+ctx, raw argmax**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=15) | 15 | 0 | 0 | 0 |
| deepseek (n=5) | 0 | 5 | 0 | 0 |
| kimi (n=15) | 0 | 0 | 14 | 1 |
| opus (n=8) | 0 | 0 | 2 | 6 |

**b2 Jev-only, 4-way+ctx, opus needs P>=.7**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=15) | 15 | 0 | 0 | 0 |
| deepseek (n=5) | 0 | 5 | 0 | 0 |
| kimi (n=15) | 0 | 0 | 14 | 1 |
| opus (n=8) | 0 | 0 | 2 | 6 |

**b3 Jev-only, msg only (no ctx), guarded**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=15) | 15 | 0 | 0 | 0 |
| deepseek (n=5) | 0 | 4 | 1 | 0 |
| kimi (n=15) | 0 | 0 | 14 | 1 |
| opus (n=8) | 0 | 0 | 2 | 6 |

**b4 Jev 4-way+ctx, skills/tags override**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=15) | 15 | 0 | 0 | 0 |
| deepseek (n=5) | 0 | 5 | 0 | 0 |
| kimi (n=15) | 0 | 0 | 14 | 1 |
| opus (n=8) | 0 | 0 | 1 | 7 |

**b5 Jev-only, GENERIC criteria (ablation), guarded**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=15) | 13 | 0 | 2 | 0 |
| deepseek (n=5) | 0 | 4 | 1 | 0 |
| kimi (n=15) | 0 | 0 | 15 | 0 |
| opus (n=8) | 1 | 0 | 2 | 5 |

**b6 Jev GENERIC criteria, skills/tags override**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=15) | 13 | 0 | 2 | 0 |
| deepseek (n=5) | 0 | 4 | 1 | 0 |
| kimi (n=15) | 0 | 0 | 15 | 0 |
| opus (n=8) | 1 | 0 | 1 | 6 |

**c hybrid (rules if confident, else Jev)**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=15) | 14 | 0 | 1 | 0 |
| deepseek (n=5) | 0 | 4 | 1 | 0 |
| kimi (n=15) | 1 | 0 | 13 | 1 |
| opus (n=8) | 0 | 0 | 0 | 8 |

## Items missed even leniently (run1): id, label -> predicted

- **0 baseline (shipped rules, Jev off)**: p19 deepseek→muse, p20 deepseek→muse, p23 kimi→muse, p25 kimi→muse, p26 kimi→muse, p27 kimi→muse, p28 kimi→muse, p29 kimi→muse, p32 kimi→muse, p33 kimi→muse, p34 opus→muse, p35 opus→muse, p36 opus→muse, p37 opus→muse, p38 opus→muse, p39 opus→muse, p40 kimi→muse, p41 opus→muse
- **0b baseline + shipped Jev (3-way, 1st msg)**: p19 deepseek→muse, p20 deepseek→opus, p25 kimi→muse, p26 kimi→muse, p27 kimi→muse, p28 kimi→opus, p31 kimi→opus, p33 kimi→opus, p36 opus→muse, p40 kimi→muse
- **0c baseline + shipped Jev with hardTarget=kimi**: p19 deepseek→muse, p20 deepseek→kimi, p25 kimi→muse, p26 kimi→muse, p27 kimi→muse, p34 opus→kimi, p35 opus→kimi, p36 opus→muse, p38 opus→kimi, p39 opus→kimi, p40 kimi→muse, p41 opus→kimi
- **a rules-only (extended)**: p09 muse→kimi, p18 deepseek→kimi, p29 kimi→muse
- **b1 Jev-only, 4-way+ctx, raw argmax**: p42 opus→kimi
- **b2 Jev-only, 4-way+ctx, opus needs P>=.7**: p42 opus→kimi
- **b3 Jev-only, msg only (no ctx), guarded**: p16 deepseek→kimi, p42 opus→kimi
- **b4 Jev 4-way+ctx, skills/tags override**: 
- **b5 Jev-only, GENERIC criteria (ablation), guarded**: p12 muse→kimi, p14 muse→kimi, p16 deepseek→kimi, p38 opus→muse, p42 opus→kimi
- **b6 Jev GENERIC criteria, skills/tags override**: p12 muse→kimi, p14 muse→kimi, p16 deepseek→kimi, p38 opus→muse
- **c hybrid (rules if confident, else Jev)**: p09 muse→kimi, p18 deepseek→kimi, p29 kimi→muse

## Subset: session context >= 60k tokens (n=9), strict / lenient accuracy (run1)

| strategy | strict | lenient | under (strict) | over (strict) |
|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 2/9 | 4/9 | 6 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 4/9 | 6/9 | 4 | 0 |
| 0c baseline + shipped Jev with hardTarget=kimi | 2/9 | 5/9 | 6 | 0 |
| a rules-only (extended) | 8/9 | 8/9 | 0 | 1 |
| b1 Jev-only, 4-way+ctx, raw argmax | 7/9 | 8/9 | 2 | 0 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 7/9 | 8/9 | 2 | 0 |
| b3 Jev-only, msg only (no ctx), guarded | 7/9 | 8/9 | 2 | 0 |
| b4 Jev 4-way+ctx, skills/tags override | 8/9 | 9/9 | 1 | 0 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 6/9 | 7/9 | 2 | 1 |
| b6 Jev GENERIC criteria, skills/tags override | 7/9 | 8/9 | 1 | 1 |
| c hybrid (rules if confident, else Jev) | 8/9 | 8/9 | 0 | 1 |

## Per-item predictions (run1)

| id | category | ctx | skill | label (acceptable) | base | base+jev | rules | b2 | b3 | b4 | b5 | hybrid | Jev A top (P) | Jev D top (P) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| p01 | trivial_edit | 2k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (0.99) |
| p02 | trivial_edit | 2k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (1.00) |
| p03 | trivial_edit | 2k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (1.00) |
| p04 | trivial_edit | 2k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.99) | muse (0.88) |
| p05 | trivial_edit | 6k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.96) | muse (0.68) |
| p06 | trivial_edit | 12k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (0.99) |
| p07 | trivial_edit | 6k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.99) | muse (0.76) |
| p08 | tests | 3k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (0.98) |
| p09 | tests | 5k | implement | muse/deepseek | muse | muse | **kimi** | muse | muse | muse | muse | **kimi** | muse (0.69) | muse (0.69) |
| p10 | tests | 5k | tdd | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.63) | muse (0.63) |
| p11 | exploration | 8k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (1.00) |
| p12 | exploration | 4k |  | muse | muse | muse | muse | muse | muse | muse | **kimi** | muse | muse (0.90) | kimi (0.55) |
| p13 | exploration | 2k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (1.00) |
| p14 | exploration | 120k |  | muse | muse | muse | muse | muse | muse | muse | **kimi** | muse | muse (0.65) | kimi (0.63) |
| p15 | exploration | 30k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.99) | muse (0.89) |
| p16 | bulk_mechanical | 25k |  | deepseek/muse | ~muse | ~muse | deepseek | deepseek | **kimi** | deepseek | **kimi** | deepseek | deepseek (0.52) | kimi (0.83) |
| p17 | bulk_mechanical | 3k |  | deepseek/muse | ~muse | ~muse | deepseek | deepseek | deepseek | deepseek | deepseek | deepseek | deepseek (0.92) | deepseek (0.68) |
| p18 | bulk_mechanical | 60k |  | deepseek/muse | ~muse | ~muse | **kimi** | deepseek | deepseek | deepseek | deepseek | **kimi** | deepseek (0.74) | deepseek (0.71) |
| p19 | sensitive | 4k |  | deepseek | **muse** | **muse** | deepseek | deepseek | deepseek | deepseek | deepseek | deepseek | deepseek (0.93) | deepseek (0.76) |
| p20 | sensitive | 3k |  | deepseek | **muse** | **opus** | deepseek | deepseek | deepseek | deepseek | deepseek | deepseek | deepseek (0.37) | deepseek (0.32) |
| p21 | planning | 10k | to-spec | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.95) | kimi (0.80) |
| p22 | planning | 2k | grill-me | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.96) | kimi (0.92) |
| p23 | planning | 2k |  | kimi | **muse** | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi (1.00) | kimi (0.96) |
| p24 | planning | 15k | to-tickets | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.99) | kimi (0.89) |
| p25 | planning | 150k |  | kimi/opus | **muse** | **muse** | kimi | kimi | kimi | kimi | kimi | kimi | kimi (1.00) | kimi (0.88) |
| p26 | refactor | 40k |  | kimi | **muse** | **muse** | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.90) | kimi (0.95) |
| p27 | refactor | 25k |  | kimi | **muse** | **muse** | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.97) | kimi (0.95) |
| p28 | refactor | 35k |  | kimi | **muse** | **opus** | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.90) | kimi (0.90) |
| p29 | refactor | 15k |  | kimi | **muse** | kimi | **muse** | kimi | kimi | kimi | kimi | **muse** | kimi (0.84) | kimi (0.96) |
| p30 | debugging | 30k |  | kimi/muse | ~muse | ~muse | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.60) | kimi (0.94) |
| p31 | debugging | 20k |  | kimi/muse | ~muse | **opus** | ~muse | kimi | kimi | kimi | kimi | kimi | kimi (0.91) | kimi (0.82) |
| p32 | debugging | 40k |  | kimi/opus | **muse** | ~opus | kimi | ~opus | ~opus | ~opus | kimi | ~opus | opus (0.80) | kimi (0.58) |
| p33 | debugging | 50k |  | kimi | **muse** | **opus** | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.95) | kimi (0.86) |
| p34 | debugging | 45k |  | opus | **muse** | opus | opus | opus | opus | opus | opus | opus | opus (0.97) | opus (0.78) |
| p35 | debugging | 60k |  | opus | **muse** | opus | opus | opus | opus | opus | opus | opus | opus (0.93) | opus (0.95) |
| p36 | debugging | 200k |  | opus | **muse** | **muse** | opus | opus | opus | opus | opus | opus | opus (0.70) | opus (0.99) |
| p37 | debugging | 70k |  | opus/kimi | **muse** | opus | opus | ~kimi | ~kimi | ~kimi | ~kimi | opus | kimi (0.96) | kimi (0.81) |
| p38 | review_security | 20k |  | opus | **muse** | opus | opus | opus | opus | opus | **muse** | opus | opus (0.99) | TIMEOUT |
| p39 | review_security | 12k |  | opus | **muse** | opus | opus | opus | opus | opus | opus | opus | opus (0.99) | opus (0.86) |
| p40 | review_security | 90k | code-review | kimi/opus | **muse** | **muse** | kimi | kimi | kimi | kimi | kimi | kimi | kimi (1.00) | kimi (0.94) |
| p41 | migration | 30k |  | opus | **muse** | opus | opus | opus | opus | opus | opus | opus | opus (0.98) | opus (0.91) |
| p42 | architecture_skill | 80k | improve-codebase-architecture | opus | opus | opus | opus | **kimi** | **kimi** | opus | **kimi** | opus | kimi (1.00) | kimi (0.92) |
| p43 | exploration | 120k |  | kimi/muse | ~muse | ~muse | kimi | kimi | kimi | kimi | kimi | kimi | kimi (1.00) | kimi (0.92) |

## Where the estimated model money goes (oracle labels)

| label group | n | est. USD / 100 sessions of this mix | share |
|---|---|---|---|
| muse | 15 | $0.00 | 0% |
| deepseek | 5 | $0.05 | 0% |
| kimi | 15 | $8.52 | 30% |
| opus | 8 | $19.70 | 70% |
