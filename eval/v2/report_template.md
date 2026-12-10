# Routing evaluation v2: 100 held-out prompts, two labelers, strategies frozen before the data existed

Run on 2026-12-10 (America/Caracas). Offline: the repo was not touched, nothing pushed. v1 (`/workspace/routing-eval/`) is intact.
All numbers below come from `score_v2.py` over `dataset.json`, `labels_kimi.json`, `labels_opus.json`, `jev_runs.json` (raw Jev answers, two runs, 800 calls) and the frozen strategies.

## What "held-out" means here, and what it does not
- **Freeze:** `frozen/` holds byte-for-byte copies of the v1 strategies, all Jev prompts, the Jev client, the v1 scorer/cost model and the rubric, with SHA-256 hashes recorded **before any v2 prompt existed** (`FROZEN.md`, `frozen/SHA256SUMS`, combined decision-logic hash `55a5188e…38eb`). Re-verified after all runs: `{{FREEZE}}`. No rule, keyword, threshold, Jev prompt or fallback was edited after seeing v2 data. Fixes suggested by v2 errors are in the separate **post-hoc** section, never in the headline.
- **New prompts, written by a different author than the rules.** `mix.md` (the mix target) was written first. The 100 prompt texts were drafted by `deepseek/deepseek-v4.1-flash-1017` from slot specs (situation + style + position + context + skill), so neither I nor the rules wrote the wording. The generator never saw the rules, the rubric labels or the Jev prompts. I hand-edited one prompt (q023, too close to v1 p02; see `EDITS.md`). Max text similarity to any v1 prompt is 0.55 on one generic phrase ("run the tests again"), so there is no overlap.
- **Labels:** mine (hand-labelled, hash in `my_labels.sha256`, written before any strategy, Jev or second-labeler output existed), plus a blind second labeler (`moonshotai/kimi-k3.1-pro`, sees only the rubric's definitions and the item) on all 100, and `anthropic/claude-opus-5.5` on 12 items (the 9 disagreements + 3 spot checks).
- **What is still circular:** the slot descriptions I gave the generator, the rubric, the Jev criteria, and the keyword rules all come from the same author, and both labelers apply that same rubric. So agreement between labelers measures how clear the rubric is, not whether it is the *right* policy. The generator was told, e.g., "an intermittent deadlock after failed attempts", so the Opus-worthy prompts name their problem more explicitly than real users might.

## Dataset (n=100)
- Label mix (mine): muse 57, kimi 29, deepseek 7, opus 7 (target was ~58/27/8/7). 58 first messages, 42 mid-session follow-ups; 27 items with an AI Hero skill (implement, tdd, diagnosing-bugs, triage, research, code-review, wayfinder, to-spec... ); context 2k to 200k tokens (25 items under 10k, 27 at 10-40k, 26 at 40-100k, 22 at 100k+); 31 items flagged borderline (`acceptable` has a second answer); 3 definitely-sensitive items (privacy-miss check).
- Style: terse/typo'd one-liners, polite paragraphs, pasted stack traces and logs, vague asks, "same as before" follow-ups. Full text in `dataset.json`; per-item rationale included.

## Second labeler and agreement
- Exact agreement mine vs Kimi: **91/100**. **Cohen's kappa = 0.85** (4 labels); 0.83 on 3 tiers (cheap/kimi/opus); linearly weighted 0.86. In 99/100 items at least one labeler's answer was in the other's acceptable set, and all 9 disagreements fall inside my own `acceptable` sets.
- Kimi labels slightly higher than me: 6 muse→kimi (explain/debug items it thought needed investigation) and 2 kimi→opus (large payment PR review, intermittent token-rotation test). It also gives more Kimi labels (34 vs 29), which may be a self-preference bias.
- Opus 5.5 on the 9 disagreements: sided with me 4, with Kimi 4, neither 1 (q059, said muse; I had marked muse acceptable); on 3 spot-checked agreed items it matched all 3. Cost of Opus labeling $0.118.
- Details and the disagreement list are in "Second labeler and inter-annotator agreement" below.

## Headline (Jev run 1; n=100; model prices read from OpenRouter today 16:52 Caracas: DeepSeek v4.1 Flash 1017 is now $0.02 / $0.20 per M tokens, same as the v1 snapshot taken at 16:35; an earlier check today had shown $0.045 / $0.25)
Strict = must equal the single label; lenient = a label in the item's `acceptable` set also counts. Under-routing = predicted tier below the label's tier (the costly failure). Cost is the same estimate model as v1 (cache read/write prices, hand-guessed request counts) with the **realistic mix** (7% Opus-worthy). 95% CIs are Wilson intervals (n=100, about ±9 points).

{{HEADLINE}}

Reference costs for this mix (est. USD / 100 sessions): oracle $16.4, all-Kimi $21.9, all-Opus $59.7, all-Muse $0.0. Of the oracle cost, 65% is the 29 Kimi sessions and 35% the 7 Opus sessions.
Run 2 changed nothing material (the 4-way prompt gave the same top label on 100/100 items; every strict score moved by at most 1 point).

**Paired test, rules-only vs b4 (McNemar, exact):** against my labels, strict: b4 right and rules wrong on **33** items, rules right and b4 wrong on **3** (p < 0.001); lenient: 28 vs 2 (p < 0.001). Same conclusion, p < 0.001, against Kimi's labels (33 vs 4 strict) and on the agreed subset (31 vs 2), in both Jev runs. Jev-only vs hybrid: Jev right-only 17, hybrid right-only 2 (p = 0.001).

## Do v1's conclusions hold?
| v1 conclusion | v2 verdict |
|---|---|
| Rules-only (91%) and Jev-only (93-95%) are statistically tied | **No.** Rules-only fell to 60% strict / 71% lenient; Jev kept 89-90% / 96-97%. The v1 rules were tuned (by construction) to prompts I wrote. On new prompts the keywords misfire. Jev's frozen prompt generalized. |
| Hybrid is not better than either parent | **Partly.** Hybrid (75% / 85%) beats rules-only but is clearly worse than Jev alone (p = 0.001), because the rules were "confident" on 45 items and 13 of those were wrong. The hybrid is limited by its rules gate. |
| Giving Jev the context size doesn't help | **Holds.** Jev with context vs message only differ in top label on 5-6 of 100 items, 2-3 improved and 3 got worse (message-only b3: 91% / 97%, vs 90% / 97%). In this data it's a wash. |
| Shipped 3-way Jev prompt over-routes to Opus | **Holds.** 66% / 80%; 7 unnecessary Opus in 35 calls (20%). With `hardTarget: kimi` there are 0 unnecessary Opus but only 69% / 85%, because ordinary Opus-worthy items land on Kimi. The 4-way prompt is far better. |
| Generic criteria cost accuracy | **Holds, larger.** 81-82% / 89-90% vs 89-90% / 96-97%, and 14 over-routed items. The prompt text is part of the code and needs testing. |
| Skill/tag policy must override Jev | **Holds.** Without the override, the `improve-codebase-architecture` item (q041, policy: Opus) went to Kimi; b4 gets it. b4's under-routing (lenient) is 0 vs 1. |
| Keep Muse as the default | **Holds.** 57 of 100 items are Muse-labelled and Jev sends 53 of those to Muse. But a Muse-only world under-routes 36 items (23 even leniently). |
| Jev should supplement rules, not replace them | **Revised: reverse it.** Jev (4-way) is the main classifier; the deterministic part should be tiny (explicit skills/tags, a narrow privacy rule), not a keyword policy. |

## Per-class breakdown and subsets (my labels, run 1; strict recall within each class)
| strategy | muse (57) | deepseek (7) | kimi (29) | opus (7) | first msg (58) | follow-up (42) | with skill (27) | ctx >= 60k (37) |
|---|---|---|---|---|---|---|---|---|
| baseline (shipped) | 57/57 | 0/7 | 3/29 | 1/7 | 28 | 33 | 14 | 24 |
| baseline + shipped Jev | 57/57 | 0/7 | 5/29 | 4/7 | 33 | 33 | 14 | 24 |
| (a) rules-only | 41/57 | 4/7 | 12/29 | 3/7 | 36 | 24 | 16 | 20 |
| (b) Jev-only | 53/57 | 5/7 | 25/29 | 6/7 | 51 | 38 | 24 | 32 |
| (b4) Jev + override | 53/57 | 5/7 | 25/29 | 7/7 | 52 | 38 | 25 | 33 |
| (c) hybrid | 49/57 | 5/7 | 16/29 | 5/7 | 41 | 34 | 19 | 28 |

By context bucket (strict-correct / lenient-correct, run 1):

| session context | n | rules-only | b4 (Jev + override) |
|---|---|---|---|
| under 10k | 25 | 17 / 21 | 23 / 25 |
| 10k-40k | 27 | 18 / 22 | 24 / 26 |
| 40k-100k | 26 | 15 / 17 | 24 / 26 |
| 100k+ | 22 | 10 / 11 | 19 / 20 |

Jev holds at 86-92% strict at every context size. The rules decline with context (68%, 67%, 58%, 45% strict), because the context bump and debug rules fire on mechanical follow-ups.

## Main error patterns
1. **Baseline (shipped):** 32 under-routed of 100: 26 of 29 Kimi-labelled and 6 of 7 Opus-labelled go to Muse, and all 3 definitely-sensitive prompts go to the free slug. It never over-routes (0), its errors are all under-routing.
2. **Keyword rules misfire on ordinary words.** 29 lenient misses: 1 from the keyword `ledger` in a plain explain question (sent to Opus); 7 from the sensitive-content regex (`secret`, `customer`, `password` matched code identifiers such as `STRIPE_WEBHOOK_SECRET`, `CustomerAccount`, `customer_id`, "password account" and sent them to DeepSeek); 6 "debugging + context >= 30k" bumps of trivial errors to Kimi (missing env var, TypeScript import error); 4 planning keywords hit by non-planning words ("spec" in a test spec, "design" in "design has asked for..."); 5 refactor words ("across", "migrate") on small items; and 6 hard items with no matching word (decision questions, "going in circles", SSRF review, deadlock phrased as "deadlocks"). 13 of the 45 items the rules called "confident" were wrong, so confidence is not informative.
3. **Shipped Jev (3-way):** "hard" fires on big but ordinary work (multi-file refactors, auth migrations): 7 unnecessary Opus of 35 calls; only the first message is classified, so 42 follow-ups never get any help (follow-up recall 33/42, all Muse).
4. **Jev 4-way (b4), 3 strict-only errors that matter, all over-routing, none under:** q014, q079 (explain/locate a function at 180k/140k tokens: sent to Kimi, label muse) and q082 (add a test for a rounding helper: Kimi). Seven more are borderline calls where Jev picked my alternate label (q012 Opus, q030 Opus, q070 Opus (payments idempotency), q018 DeepSeek (sensitive), q053 Kimi, q100 Kimi) or sent a sensitive-but-mild webhook debug (q059) to Muse. Its confidence carries some information: the mean top probability is 0.86 on correct answers and 0.72 on strict errors; 24% of answers with top P < 0.8 are strict errors (7/29) vs 7% above it (5/71). That's usable as a tie-break signal but not a reliable gate.
5. **Context-size sensitivity:** Jev with context sometimes over-reads long context as "needs Kimi" for read-only questions (q014, q079, q100), and under message-only input those are right. It helped on the stuck item (q035: Opus with context, Kimi without).
6. **Cost:** b4 costs about $18.3/100 sessions vs $16.4 for perfect routing (+12%, i.e. about $1.9, all from muse→kimi over-routing and a few borderline Opus calls), vs rules-only $13.3 (cheaper only because it under-routes 10 items even leniently) and baseline $1.5 (19 under-routed leniently). Jev's own cost is $0.003/100 sessions.

## Jev reliability (800 calls, 2 runs, 4 prompt variants)
Latency from this box: p50 **150 ms**, p95 **210 ms** for the 4-way prompt (max 1,158 ms; other variants p50 146-152, p95 199-220). Failures/timeouts (4 s): **0 of 800**. Run-to-run: 100/100 identical top labels (4-way), 98-99/100 for the other variants; largest probability change 0.11. Total Jev spend $0.0201.

{{POSTHOC}}
Reading: narrowing the privacy regex, dropping loose planning and refactor words, requiring "intermittent/flaky/upstream" before a context-based debug bump, and adding SSRF/deserialization/"going in circles" lifts rules-only from 60% to 77% strict and the hybrid to 85%, which still doesn't beat plain Jev (90-91%). These numbers are optimistic (tuned on this very set) and would need a fresh sample (a "v3") to mean anything.

## Limitations
- **Labels are subjective.** Mine and Kimi's agree at kappa 0.85, but both apply my rubric; kappa measures rubric clarity, not policy correctness. 31 of 100 items are borderline by my own marking. Kimi may favor Kimi (34 labels vs my 29).
- **Synthetic prompts** drafted by one model (DeepSeek) in my slot categories. They are more varied than v1 but are still a model's idea of what developers type; the slots name the problem, so Opus-worthy prompts are probably more obvious than real ones. n=100 gives CIs of about ±9 points; the 7 Opus and 7 DeepSeek items are too few for class-level claims (one item = 14 points).
- **Jev prompts mirror the rubric** (same author). The generic-criteria ablation (-8 points) says the rubric text matters; it does not prove Jev would do as well with a rubric it didn't get.
- **Jev was given a `session_so_far` line for follow-ups.** Pi's router doesn't have such a line today; an extension would have to build one (for example the last assistant message's opening). Not ablated.
- **Quality of Muse/Kimi/Opus was not tested.** "muse" means "a cheap model would be enough" by rubric, not measured.
- **Costs are estimates** (hand-guessed request counts, constant context, cache assumptions); they exclude the price of rework from under-routing, which is why the baseline looks cheap. Output of reasoning is folded into `est_out_tokens`.
- The frozen-format scorer's "privacy miss" column (`results_frozen_format.md`) counts only `category == sensitive` (a v1 convention) and reads 0 for v2; the corrected count (3 definitely-sensitive items) is in the headline table.
- Post-hoc results are tuned on the same data and are not evidence of generalization.

## Spend
Total spend for this task, measured by `GET /api/v1/key` ({{USAGE}}): **$0.380** (limit $0.50). Breakdown from per-call reported costs: Kimi labeling $0.216, Opus labeling $0.118, Jev 800 calls $0.020, DeepSeek prompt generation $0.007, tests/smoke calls about $0.02. The key was only read from the environment; it appears in no file (checked).

## Recommendation (updated)
1. **Keep Muse as the default** for messages Jev calls routine (57% of this mix) and keep the existing 2/4 tool-error escalation as the safety net. Do not conclude anything about Muse's real quality from this.
2. **Make the Jev 4-way classifier the main router, replacing the shipped 3-way prompt** and replacing the broad keyword rules. Shape = row b4: explicit skills/tags win; otherwise Jev picks muse/deepseek/kimi/opus; Opus only if P(opus) >= 0.7, else Kimi. It scored 90% strict / 97% lenient on new prompts with 1 under-routed item (lenient: 0), and the gap over rules-only is significant (p < 0.001). If you keep the 3-way prompt, at least set `hardTarget: kimi`.
3. **Classify every user message, not only the first.** 42% of this set are follow-ups and Jev handled them well (38/42) when it saw a one-line session summary. Needs a cheap way to build that summary in the extension; test without it first.
4. **Drop the context-size input** (or keep it only as informational): no measurable benefit, a few harmful flips (read-only questions at 100k+ context pushed up to Kimi), and the message alone gives 91% / 97%.
5. **Keep a tiny deterministic layer, not a keyword policy:** (a) explicit skills/tags; (b) a narrow privacy rule (pasted live keys, "real customer/user data", production exports; not the words `secret`, `customer` or `password`) that forces the paid DeepSeek slug with `data_collection: deny`; (c) optionally the trivial-and-short rule (typo/rename, 6/6 right). Do not ship the context bump or the broad refactor/planning/opus word lists: on new prompts they were wrong more often than right.
6. **On Jev failure/timeout, fall back to Muse plus the escalation** (not the keyword rules): 0 failures in 800 calls, so it rarely matters, and the old keyword rules score about the same as plain Muse on this data (60% vs 57% strict, 71% vs 74% lenient) while over-routing 20 items.
7. **Before approving for real use:** log 100+ real first messages and follow-ups (`PI_COST_ROUTER_LOG`), label them blind, and re-run `score_v2.py`; test Jev without the session-summary line; and re-run the post-hoc rules on a fresh v3 sample if you still want deterministic rules.

(No git operations were performed. When this does go to a repo, use conventional commit messages: a short imperative subject (<=72 chars) with a type such as `feat:`/`fix:`/`docs:`/`test:`, a body that explains why, and one logical change per commit.)

---
# Full tables (generated by score_v2.py)

{{TABLES}}
