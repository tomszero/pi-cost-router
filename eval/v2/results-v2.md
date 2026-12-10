# Routing evaluation v2: 100 held-out prompts, two labelers, strategies frozen before the data existed

Run on 2026-12-10 (America/Caracas). Offline: the repo was not touched, nothing pushed. v1 (`/workspace/routing-eval/`) is intact.
All numbers below come from `score_v2.py` over `dataset.json`, `labels_kimi.json`, `labels_opus.json`, `jev_runs.json` (raw Jev answers, two runs, 800 calls) and the frozen strategies.

## What "held-out" means here, and what it does not
- **Freeze:** `frozen/` holds byte-for-byte copies of the v1 strategies, all Jev prompts, the Jev client, the v1 scorer/cost model and the rubric, with SHA-256 hashes recorded **before any v2 prompt existed** (`FROZEN.md`, `frozen/SHA256SUMS`, combined decision-logic hash `55a5188e…38eb`). Re-verified after all runs: `jev_client.py: OK ; run_jev.py: OK ; score.py: OK ; strategies.py: OK ; rubric.md: OK ; COMBINED HASH OK`. No rule, keyword, threshold, Jev prompt or fallback was edited after seeing v2 data. Fixes suggested by v2 errors are in the separate **post-hoc** section, never in the headline.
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

| strategy | strict acc, my labels [95% CI] | lenient, my labels [CI] | strict / lenient, Kimi labels | strict / lenient, agreed subset | under-routed (lenient) | unnecessary Opus (strict / lenient) | privacy miss (of 3) | est. USD / 100 sessions (models + Jev) |
|---|---|---|---|---|---|---|---|---|
| baseline: shipped rules (skills/tags), Jev off | **61%** [51-70] (run2 61%) | 78% [69-85] | 55% / 64% | 55/91 = 60% / 78% | 19 | 0 / 0 | 3 | $1.5 + $0.000 |
| baseline + shipped Jev (3-way, hard→Opus) | **66%** [56-75] (run2 66%) | 80% [71-87] | 61% / 71% | 60/91 = 66% / 81% | 13 | 7 / 6 | 1 | $7.2 + $0.001 |
| baseline + shipped Jev, hardTarget=kimi | **69%** [59-77] (run2 69%) | 85% [77-91] | 62% / 73% | 62/91 = 68% / 85% | 14 | 0 / 0 | 1 | $4.1 + $0.001 |
| (a) rules-only (extended) | **60%** [50-69] (run2 60%) | 71% [61-79] | 59% / 67% | 56/91 = 62% / 75% | 10 | 3 / 1 | 0 | $13.3 + $0.000 |
| (b) Jev-only, 4-way + context, Opus needs P≥0.7 | **89%** [81-94] (run2 89%) | 96% [90-98] | 87% / 94% | 84/91 = 92% / 98% | 1 | 3 / 0 | 0 | $17.8 + $0.003 |
| (b4) same, skills/tags override | **90%** [83-94] (run2 90%) | 97% [92-99] | 88% / 95% | 85/91 = 93% / 99% | 0 | 3 / 0 | 0 | $18.3 + $0.003 |
| (c) hybrid: rules if confident, else Jev | **75%** [66-82] (run2 75%) | 85% [77-91] | 72% / 81% | 69/91 = 76% / 86% | 5 | 3 / 0 | 0 | $14.8 + $0.002 |
| ablation b3: Jev, message only (no context) | **91%** [84-95] (run2 90%) | 97% [92-99] | 88% / 93% | 86/91 = 95% / 98% | 2 | 4 / 1 | 0 | $17.5 + $0.003 |
| ablation b5: Jev, generic criteria | **81%** [72-87] (run2 80%) | 89% [81-94] | 77% / 94% | 75/91 = 82% / 97% | 1 | 0 / 0 | 0 | $19.4 + $0.002 |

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

## Post-hoc variants (OPTIMISTIC: tuned after seeing these 100 items; not a held-out result)

| variant | strict (mine) | lenient (mine) | strict (Kimi labels) | lenient (Kimi labels) | under (lenient, mine) | unnecessary opus (lenient, mine) | privacy miss | est. USD/100 |
|---|---|---|---|---|---|---|---|---|
| [post-hoc] rules-only v2 (narrowed keywords) | 77/100 | 89/100 | 74/100 | 82/100 | 7 | 1 | 0 | $13.64 |
| [post-hoc] hybrid v2 (rules v2 else Jev) | 85/100 | 95/100 | 82/100 | 90/100 | 2 | 0 | 0 | $17.87 |
| [post-hoc] b4 + narrowed sensitive-keyword override | 91/100 | 97/100 | 88/100 | 95/100 | 0 | 0 | 0 | $18.31 |
| [post-hoc] b4 with message-only Jev (frozen variant B) | 92/100 | 98/100 | 89/100 | 94/100 | 1 | 1 | 0 | $17.97 |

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
Total spend for this task, measured by `GET /api/v1/key` (usage_before 0.031389935 ; usage_after 0.411017561 delta 0.37963): **$0.380** (limit $0.50). Breakdown from per-call reported costs: Kimi labeling $0.216, Opus labeling $0.118, Jev 800 calls $0.020, DeepSeek prompt generation $0.007, tests/smoke calls about $0.02. The key was only read from the environment; it appears in no file (checked).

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

## Second labeler and inter-annotator agreement

Labelers: **mine** (rubric, hand-labelled; hash in `my_labels.sha256`, written before any strategy/Jev/Kimi output existed) and **Kimi K3.1 Pro** (blind: rubric + the item only). Claude Opus 5.5 labelled a subset of 12 items.

| measure | value |
|---|---|
| exact agreement mine vs Kimi (4 labels) | 91/100 = 91% |
| Cohen's kappa, 4 labels (muse/deepseek/kimi/opus) | **0.85** |
| Cohen's kappa, 3 tiers (cheap/kimi/opus) | 0.83  (agreement 91%) |
| linearly weighted kappa, 3 ordinal tiers | 0.86 |
| 'defensible overlap' (either label is in the other's acceptable set) | 99/100 |
| label counts mine | {'muse': 57, 'kimi': 29, 'deepseek': 7, 'opus': 7} |
| label counts Kimi | {'muse': 51, 'kimi': 34, 'deepseek': 6, 'opus': 9} |

Disagreement cross-tab (rows = mine, columns = Kimi):

| mine \ Kimi | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse | 51 | 0 | 6 | 0 |
| deepseek | 0 | 6 | 1 | 0 |
| kimi | 0 | 0 | 27 | 2 |
| opus | 0 | 0 | 0 | 7 |

Opus 5.5 on 12 items (the 9 mine-vs-Kimi disagreements + 3 spot checks, labelled blind): 
on the 9 disagreements Opus sided with me on 4, with Kimi on 4, with neither on 1; on the 3 spot-checked agreed items Opus matched the agreed label on 3.
In every one of the 9 disagreements the other labeler's label is inside my own `acceptable` set, i.e. I had already marked those items borderline.

| id | mine (acceptable) | Kimi | Opus |
|---|---|---|---|
| q012 | kimi (kimi/opus) | opus | opus |
| q014 | muse (muse) | kimi | muse |
| q030 | kimi (kimi/opus) | opus | opus |
| q038 | muse (kimi/muse) | kimi | muse |
| q044 | muse (muse) | kimi | muse |
| q046 | muse (muse) | kimi | muse |
| q047 | opus (kimi/opus) | opus | opus |
| q059 | deepseek (deepseek/muse) | kimi | muse |
| q065 | deepseek (deepseek) | deepseek | deepseek |
| q068 | muse (kimi/muse) | kimi | kimi |
| q077 | opus (opus) | opus | opus |
| q095 | muse (kimi/muse) | kimi | kimi |

## Headline against MY labels (n=100), Jev run1

| strategy | strict acc [95% CI] | lenient acc [95% CI] | under | under (lenient) | over | unnec. opus | unnec. opus (lenient) | lateral | privacy miss | est. USD/100 sessions models + Jev | Jev calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 61/100 (61%) [51-70%] | 78/100 (78%) [69-85%] | 32 | 19 | 0 | 0 | 0 | 7 | 3 | $1.47 + $0.000 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 66/100 (66%) [56-75%] | 80/100 (80%) [71-87%] | 21 | 13 | 7 | 7 | 6 | 6 | 1 | $7.17 + $0.001 | 35 |
| 0c baseline + shipped Jev with hardTarget=kimi | 69/100 (69%) [59-77%] | 85/100 (85%) [77-91%] | 24 | 14 | 1 | 0 | 0 | 6 | 1 | $4.10 + $0.001 | 35 |
| a rules-only (extended) | 60/100 (60%) [50-69%] | 71/100 (71%) [61-79%] | 19 | 10 | 20 | 3 | 1 | 1 | 0 | $13.34 + $0.000 | 0 |
| b1 Jev-only, 4-way+ctx, raw argmax | 88/100 (88%) [80-93%] | 96/100 (96%) [90-98%] | 2 | 1 | 9 | 6 | 2 | 1 | 0 | $19.12 + $0.003 | 100 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 89/100 (89%) [81-94%] | 96/100 (96%) [90-98%] | 2 | 1 | 8 | 3 | 0 | 1 | 0 | $17.83 + $0.003 | 100 |
| b3 Jev-only, msg only (no ctx), guarded | 91/100 (91%) [84-95%] | 97/100 (97%) [92-99%] | 3 | 2 | 5 | 4 | 1 | 1 | 0 | $17.49 + $0.003 | 100 |
| b4 Jev 4-way+ctx, skills/tags override | 90/100 (90%) [83-94%] | 97/100 (97%) [92-99%] | 1 | 0 | 8 | 3 | 0 | 1 | 0 | $18.31 + $0.003 | 96 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 81/100 (81%) [72-87%] | 89/100 (89%) [81-94%] | 4 | 1 | 14 | 0 | 0 | 1 | 0 | $19.39 + $0.002 | 100 |
| b6 Jev GENERIC criteria, skills/tags override | 82/100 (82%) [73-88%] | 90/100 (90%) [83-94%] | 3 | 0 | 14 | 0 | 0 | 1 | 0 | $19.86 + $0.002 | 96 |
| c hybrid (rules if confident, else Jev) | 75/100 (75%) [66-82%] | 85/100 (85%) [77-91%] | 12 | 5 | 12 | 3 | 0 | 1 | 0 | $14.79 + $0.002 | 55 |

## Headline against MY labels (n=100), Jev run2

| strategy | strict acc [95% CI] | lenient acc [95% CI] | under | under (lenient) | over | unnec. opus | unnec. opus (lenient) | lateral | privacy miss | est. USD/100 sessions models + Jev | Jev calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 61/100 (61%) [51-70%] | 78/100 (78%) [69-85%] | 32 | 19 | 0 | 0 | 0 | 7 | 3 | $1.47 + $0.000 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 66/100 (66%) [56-75%] | 80/100 (80%) [71-87%] | 21 | 13 | 7 | 7 | 6 | 6 | 1 | $7.17 + $0.001 | 35 |
| 0c baseline + shipped Jev with hardTarget=kimi | 69/100 (69%) [59-77%] | 85/100 (85%) [77-91%] | 24 | 14 | 1 | 0 | 0 | 6 | 1 | $4.10 + $0.001 | 35 |
| a rules-only (extended) | 60/100 (60%) [50-69%] | 71/100 (71%) [61-79%] | 19 | 10 | 20 | 3 | 1 | 1 | 0 | $13.34 + $0.000 | 0 |
| b1 Jev-only, 4-way+ctx, raw argmax | 88/100 (88%) [80-93%] | 96/100 (96%) [90-98%] | 2 | 1 | 9 | 6 | 2 | 1 | 0 | $19.12 + $0.003 | 100 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 89/100 (89%) [81-94%] | 96/100 (96%) [90-98%] | 2 | 1 | 8 | 4 | 1 | 1 | 0 | $18.73 + $0.003 | 100 |
| b3 Jev-only, msg only (no ctx), guarded | 90/100 (90%) [83-94%] | 97/100 (97%) [92-99%] | 3 | 2 | 6 | 4 | 1 | 1 | 0 | $17.84 + $0.003 | 100 |
| b4 Jev 4-way+ctx, skills/tags override | 90/100 (90%) [83-94%] | 97/100 (97%) [92-99%] | 1 | 0 | 8 | 4 | 1 | 1 | 0 | $19.21 + $0.003 | 96 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 80/100 (80%) [71-87%] | 88/100 (88%) [80-93%] | 4 | 1 | 15 | 0 | 0 | 1 | 0 | $19.45 + $0.002 | 100 |
| b6 Jev GENERIC criteria, skills/tags override | 81/100 (81%) [72-87%] | 89/100 (89%) [81-94%] | 3 | 0 | 15 | 0 | 0 | 1 | 0 | $19.92 + $0.002 | 96 |
| c hybrid (rules if confident, else Jev) | 75/100 (75%) [66-82%] | 85/100 (85%) [77-91%] | 12 | 5 | 12 | 4 | 1 | 1 | 0 | $15.70 + $0.002 | 55 |

## Headline against the KIMI labels (n=100), Jev run1

| strategy | strict acc [95% CI] | lenient acc [95% CI] | under | under (lenient) | over | unnec. opus | unnec. opus (lenient) | lateral | privacy miss | est. USD/100 sessions models + Jev | Jev calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 55/100 (55%) [45-64%] | 64/100 (64%) [54-73%] | 39 | 31 | 0 | 0 | 0 | 6 | 3 | $1.47 + $0.000 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 61/100 (61%) [51-70%] | 71/100 (71%) [61-79%] | 28 | 21 | 6 | 6 | 4 | 5 | 1 | $7.17 + $0.001 | 35 |
| 0c baseline + shipped Jev with hardTarget=kimi | 62/100 (62%) [52-71%] | 73/100 (73%) [64-81%] | 32 | 23 | 1 | 0 | 0 | 5 | 1 | $4.10 + $0.001 | 35 |
| a rules-only (extended) | 59/100 (59%) [49-68%] | 67/100 (67%) [57-75%] | 23 | 19 | 17 | 2 | 2 | 1 | 0 | $13.34 + $0.000 | 0 |
| b1 Jev-only, 4-way+ctx, raw argmax | 85/100 (85%) [77-91%] | 93/100 (93%) [86-97%] | 8 | 4 | 7 | 4 | 3 | 0 | 0 | $19.12 + $0.003 | 100 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 87/100 (87%) [79-92%] | 94/100 (94%) [88-97%] | 8 | 4 | 5 | 1 | 1 | 0 | 0 | $17.83 + $0.003 | 100 |
| b3 Jev-only, msg only (no ctx), guarded | 88/100 (88%) [80-93%] | 93/100 (93%) [86-97%] | 9 | 5 | 3 | 2 | 2 | 0 | 0 | $17.49 + $0.003 | 100 |
| b4 Jev 4-way+ctx, skills/tags override | 88/100 (88%) [80-93%] | 95/100 (95%) [89-98%] | 7 | 3 | 5 | 1 | 1 | 0 | 0 | $18.31 + $0.003 | 96 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 77/100 (77%) [68-84%] | 94/100 (94%) [88-97%] | 11 | 4 | 12 | 0 | 0 | 0 | 0 | $19.39 + $0.002 | 100 |
| b6 Jev GENERIC criteria, skills/tags override | 78/100 (78%) [69-85%] | 95/100 (95%) [89-98%] | 10 | 3 | 12 | 0 | 0 | 0 | 0 | $19.86 + $0.002 | 96 |
| c hybrid (rules if confident, else Jev) | 72/100 (72%) [63-80%] | 81/100 (81%) [72-87%] | 18 | 12 | 9 | 1 | 1 | 1 | 0 | $14.79 + $0.002 | 55 |

## Headline against the KIMI labels (n=100), Jev run2

| strategy | strict acc [95% CI] | lenient acc [95% CI] | under | under (lenient) | over | unnec. opus | unnec. opus (lenient) | lateral | privacy miss | est. USD/100 sessions models + Jev | Jev calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 55/100 (55%) [45-64%] | 64/100 (64%) [54-73%] | 39 | 31 | 0 | 0 | 0 | 6 | 3 | $1.47 + $0.000 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 61/100 (61%) [51-70%] | 71/100 (71%) [61-79%] | 28 | 21 | 6 | 6 | 4 | 5 | 1 | $7.17 + $0.001 | 35 |
| 0c baseline + shipped Jev with hardTarget=kimi | 62/100 (62%) [52-71%] | 73/100 (73%) [64-81%] | 32 | 23 | 1 | 0 | 0 | 5 | 1 | $4.10 + $0.001 | 35 |
| a rules-only (extended) | 59/100 (59%) [49-68%] | 67/100 (67%) [57-75%] | 23 | 19 | 17 | 2 | 2 | 1 | 0 | $13.34 + $0.000 | 0 |
| b1 Jev-only, 4-way+ctx, raw argmax | 85/100 (85%) [77-91%] | 93/100 (93%) [86-97%] | 8 | 4 | 7 | 4 | 3 | 0 | 0 | $19.12 + $0.003 | 100 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 86/100 (86%) [78-91%] | 93/100 (93%) [86-97%] | 8 | 4 | 6 | 2 | 2 | 0 | 0 | $18.73 + $0.003 | 100 |
| b3 Jev-only, msg only (no ctx), guarded | 87/100 (87%) [79-92%] | 93/100 (93%) [86-97%] | 9 | 5 | 4 | 2 | 2 | 0 | 0 | $17.84 + $0.003 | 100 |
| b4 Jev 4-way+ctx, skills/tags override | 87/100 (87%) [79-92%] | 94/100 (94%) [88-97%] | 7 | 3 | 6 | 2 | 2 | 0 | 0 | $19.21 + $0.003 | 96 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 76/100 (76%) [67-83%] | 93/100 (93%) [86-97%] | 11 | 4 | 13 | 0 | 0 | 0 | 0 | $19.45 + $0.002 | 100 |
| b6 Jev GENERIC criteria, skills/tags override | 77/100 (77%) [68-84%] | 94/100 (94%) [88-97%] | 10 | 3 | 13 | 0 | 0 | 0 | 0 | $19.92 + $0.002 | 96 |
| c hybrid (rules if confident, else Jev) | 71/100 (71%) [61-79%] | 80/100 (80%) [71-87%] | 18 | 12 | 10 | 2 | 2 | 1 | 0 | $15.70 + $0.002 | 55 |

## Headline on the AGREED subset (items where mine = Kimi; n=91), Jev run1

| strategy | strict acc [95% CI] | lenient acc [95% CI] | under | under (lenient) | over | unnec. opus | unnec. opus (lenient) | lateral | privacy miss | est. USD/100 sessions models + Jev | Jev calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 55/91 (60%) [50-70%] | 71/91 (78%) [68-85%] | 30 | 17 | 0 | 0 | 0 | 6 | 3 | $1.47 + $0.000 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 60/91 (66%) [56-75%] | 74/91 (81%) [72-88%] | 20 | 12 | 6 | 6 | 4 | 5 | 1 | $7.17 + $0.001 | 35 |
| 0c baseline + shipped Jev with hardTarget=kimi | 62/91 (68%) [58-77%] | 77/91 (85%) [76-91%] | 23 | 13 | 1 | 0 | 0 | 5 | 1 | $4.10 + $0.001 | 35 |
| a rules-only (extended) | 56/91 (62%) [51-71%] | 68/91 (75%) [65-83%] | 18 | 9 | 16 | 1 | 0 | 1 | 0 | $13.34 + $0.000 | 0 |
| b1 Jev-only, 4-way+ctx, raw argmax | 83/91 (91%) [84-95%] | 89/91 (98%) [92-99%] | 2 | 1 | 6 | 3 | 1 | 0 | 0 | $19.12 + $0.003 | 100 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 84/91 (92%) [85-96%] | 89/91 (98%) [92-99%] | 2 | 1 | 5 | 1 | 0 | 0 | 0 | $17.83 + $0.003 | 100 |
| b3 Jev-only, msg only (no ctx), guarded | 86/91 (95%) [88-98%] | 89/91 (98%) [92-99%] | 3 | 2 | 2 | 1 | 0 | 0 | 0 | $17.49 + $0.003 | 100 |
| b4 Jev 4-way+ctx, skills/tags override | 85/91 (93%) [86-97%] | 90/91 (99%) [94-100%] | 1 | 0 | 5 | 1 | 0 | 0 | 0 | $18.31 + $0.003 | 96 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 75/91 (82%) [73-89%] | 88/91 (97%) [91-99%] | 4 | 1 | 12 | 0 | 0 | 0 | 0 | $19.39 + $0.002 | 100 |
| b6 Jev GENERIC criteria, skills/tags override | 76/91 (84%) [75-90%] | 89/91 (98%) [92-99%] | 3 | 0 | 12 | 0 | 0 | 0 | 0 | $19.86 + $0.002 | 96 |
| c hybrid (rules if confident, else Jev) | 69/91 (76%) [66-83%] | 78/91 (86%) [77-91%] | 12 | 5 | 9 | 1 | 0 | 1 | 0 | $14.79 + $0.002 | 55 |

## Headline on the AGREED subset (items where mine = Kimi; n=91), Jev run2

| strategy | strict acc [95% CI] | lenient acc [95% CI] | under | under (lenient) | over | unnec. opus | unnec. opus (lenient) | lateral | privacy miss | est. USD/100 sessions models + Jev | Jev calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 55/91 (60%) [50-70%] | 71/91 (78%) [68-85%] | 30 | 17 | 0 | 0 | 0 | 6 | 3 | $1.47 + $0.000 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 60/91 (66%) [56-75%] | 74/91 (81%) [72-88%] | 20 | 12 | 6 | 6 | 4 | 5 | 1 | $7.17 + $0.001 | 35 |
| 0c baseline + shipped Jev with hardTarget=kimi | 62/91 (68%) [58-77%] | 77/91 (85%) [76-91%] | 23 | 13 | 1 | 0 | 0 | 5 | 1 | $4.10 + $0.001 | 35 |
| a rules-only (extended) | 56/91 (62%) [51-71%] | 68/91 (75%) [65-83%] | 18 | 9 | 16 | 1 | 0 | 1 | 0 | $13.34 + $0.000 | 0 |
| b1 Jev-only, 4-way+ctx, raw argmax | 83/91 (91%) [84-95%] | 89/91 (98%) [92-99%] | 2 | 1 | 6 | 3 | 1 | 0 | 0 | $19.12 + $0.003 | 100 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 84/91 (92%) [85-96%] | 89/91 (98%) [92-99%] | 2 | 1 | 5 | 1 | 0 | 0 | 0 | $18.73 + $0.003 | 100 |
| b3 Jev-only, msg only (no ctx), guarded | 85/91 (93%) [86-97%] | 89/91 (98%) [92-99%] | 3 | 2 | 3 | 1 | 0 | 0 | 0 | $17.84 + $0.003 | 100 |
| b4 Jev 4-way+ctx, skills/tags override | 85/91 (93%) [86-97%] | 90/91 (99%) [94-100%] | 1 | 0 | 5 | 1 | 0 | 0 | 0 | $19.21 + $0.003 | 96 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 74/91 (81%) [72-88%] | 87/91 (96%) [89-98%] | 4 | 1 | 13 | 0 | 0 | 0 | 0 | $19.45 + $0.002 | 100 |
| b6 Jev GENERIC criteria, skills/tags override | 75/91 (82%) [73-89%] | 88/91 (97%) [91-99%] | 3 | 0 | 13 | 0 | 0 | 0 | 0 | $19.92 + $0.002 | 96 |
| c hybrid (rules if confident, else Jev) | 69/91 (76%) [66-83%] | 78/91 (86%) [77-91%] | 12 | 5 | 9 | 1 | 0 | 1 | 0 | $15.70 + $0.002 | 55 |

## Cost references (same cost model; labels = mine)

| reference | est. USD/100 sessions |
|---|---|
| ref all-muse | $0.00 |
| ref all-kimi | $21.94 |
| ref all-opus | $59.74 |
| ref oracle (labels) | $16.39 |

## Per-class breakdown (run1, MY labels): strict recall within each true class, lenient overall

| strategy | muse (n=57) | deepseek (n=7) | kimi (n=29) | opus (n=7) | first msg (n=58) | follow-up (n=42) | with skill (n=27) | ctx>=60k (n=37) |
|---|---|---|---|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 57/57 | 0/7 | 3/29 | 1/7 | 28/58 | 33/42 | 14/27 | 24/37 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 57/57 | 0/7 | 5/29 | 4/7 | 33/58 | 33/42 | 14/27 | 24/37 |
| 0c baseline + shipped Jev with hardTarget=kimi | 57/57 | 0/7 | 11/29 | 1/7 | 36/58 | 33/42 | 14/27 | 24/37 |
| a rules-only (extended) | 41/57 | 4/7 | 12/29 | 3/7 | 36/58 | 24/42 | 16/27 | 20/37 |
| b1 Jev-only, 4-way+ctx, raw argmax | 53/57 | 5/7 | 24/29 | 6/7 | 50/58 | 38/42 | 23/27 | 32/37 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 53/57 | 5/7 | 25/29 | 6/7 | 51/58 | 38/42 | 24/27 | 32/37 |
| b3 Jev-only, msg only (no ctx), guarded | 56/57 | 5/7 | 25/29 | 5/7 | 51/58 | 40/42 | 24/27 | 33/37 |
| b4 Jev 4-way+ctx, skills/tags override | 53/57 | 5/7 | 25/29 | 7/7 | 52/58 | 38/42 | 25/27 | 33/37 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 48/57 | 1/7 | 28/29 | 4/7 | 47/58 | 34/42 | 23/27 | 30/37 |
| b6 Jev GENERIC criteria, skills/tags override | 48/57 | 1/7 | 28/29 | 5/7 | 48/58 | 34/42 | 24/27 | 31/37 |
| c hybrid (rules if confident, else Jev) | 49/57 | 5/7 | 16/29 | 5/7 | 41/58 | 34/42 | 19/27 | 28/37 |

## Paired comparison: rules-only vs b4 (Jev 4-way, skills/tags override), McNemar exact test

`b only` = items b4 gets right and rules-only gets wrong; `rules only` = the reverse. Two-sided exact binomial p on the discordant pairs.

| label set | Jev run | criterion | both right | b4 only | rules only | both wrong | p |
|---|---|---|---|---|---|---|---|
| mine | run1 | strict | 57 | 33 | 3 | 7 | 0.000 |
| mine | run1 | lenient | 69 | 28 | 2 | 1 | 0.000 |
| mine | run2 | strict | 57 | 33 | 3 | 7 | 0.000 |
| mine | run2 | lenient | 69 | 28 | 2 | 1 | 0.000 |
| kimi | run1 | strict | 55 | 33 | 4 | 8 | 0.000 |
| kimi | run1 | lenient | 66 | 29 | 1 | 4 | 0.000 |
| kimi | run2 | strict | 55 | 32 | 4 | 9 | 0.000 |
| kimi | run2 | lenient | 66 | 28 | 1 | 5 | 0.000 |
| agreed | run1 | strict | 54 | 31 | 2 | 4 | 0.000 |
| agreed | run1 | lenient | 67 | 23 | 1 | 0 | 0.000 |
| agreed | run2 | strict | 54 | 31 | 2 | 4 | 0.000 |
| agreed | run2 | lenient | 67 | 23 | 1 | 0 | 0.000 |

Other pairs (MY labels, strict, run1): 
- right only for `b2 Jev-only, 4-way+ctx, opus needs` (X wrong): 33;  right only for `a rules-only (extended)`: 4;  p=0.000
- right only for `c hybrid (rules if confident, else` (X wrong): 16;  right only for `a rules-only (extended)`: 1;  p=0.000
- right only for `c hybrid (rules if confident, else` (X wrong): 2;  right only for `b4 Jev 4-way+ctx, skills/tags over`: 17;  p=0.001
- right only for `a rules-only (extended)` (X wrong): 15;  right only for `0 baseline (shipped rules, Jev off`: 16;  p=1.000
- right only for `b4 Jev 4-way+ctx, skills/tags over` (X wrong): 28;  right only for `0b baseline + shipped Jev (3-way, `: 4;  p=0.000

## Jev latency, failures, spend, consistency

| variant | calls | failures/timeouts (4 s) | p50 ms | p95 ms | max ms | sum cost |
|---|---|---|---|---|---|---|
| A_target_ctx | 200 | 0 | 150 | 210 | 1158 | $0.00574 |
| B_target_msgonly | 200 | 0 | 146 | 199 | 1162 | $0.00536 |
| C_legacy_kind | 200 | 0 | 152 | 220 | 294 | $0.00427 |
| D_generic_ctx | 200 | 0 | 150 | 220 | 261 | $0.00477 |

All Jev calls: **$0.02013**.

| variant | same top label run1 vs run2 | max abs prob diff | flipped items |
|---|---|---|---|
| A_target_ctx | 100/100 | 0.090 | none |
| B_target_msgonly | 99/100 | 0.110 | q084 |
| C_legacy_kind | 99/100 | 0.060 | q070 |
| D_generic_ctx | 98/100 | 0.090 | q012, q022 |

## Confusion matrices (run1, MY labels; rows = label, columns = predicted)

**a rules-only (extended)**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 41 | 1 | 14 | 1 |
| deepseek (n=7) | 0 | 4 | 3 | 0 |
| kimi (n=29) | 8 | 7 | 12 | 2 |
| opus (n=7) | 3 | 0 | 1 | 3 |

**b2 Jev-only, 4-way+ctx, opus needs P>=.7**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 53 | 0 | 4 | 0 |
| deepseek (n=7) | 1 | 5 | 1 | 0 |
| kimi (n=29) | 0 | 1 | 25 | 3 |
| opus (n=7) | 0 | 0 | 1 | 6 |

**b4 Jev 4-way+ctx, skills/tags override**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 53 | 0 | 4 | 0 |
| deepseek (n=7) | 1 | 5 | 1 | 0 |
| kimi (n=29) | 0 | 1 | 25 | 3 |
| opus (n=7) | 0 | 0 | 0 | 7 |

**c hybrid (rules if confident, else Jev)**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 49 | 1 | 7 | 0 |
| deepseek (n=7) | 0 | 5 | 2 | 0 |
| kimi (n=29) | 3 | 7 | 16 | 3 |
| opus (n=7) | 1 | 0 | 1 | 5 |

**0 baseline (shipped rules, Jev off)**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 57 | 0 | 0 | 0 |
| deepseek (n=7) | 7 | 0 | 0 | 0 |
| kimi (n=29) | 26 | 0 | 3 | 0 |
| opus (n=7) | 6 | 0 | 0 | 1 |

**0b baseline + shipped Jev (3-way, 1st msg)**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 57 | 0 | 0 | 0 |
| deepseek (n=7) | 6 | 0 | 0 | 1 |
| kimi (n=29) | 18 | 0 | 5 | 6 |
| opus (n=7) | 3 | 0 | 0 | 4 |

## Misses against MY lenient labels (run1): id label->predicted

- **a rules-only (extended)** (29): q005 muse->deepseek, q007 kimi->muse, q011 kimi->deepseek, q014 muse->opus, q020 muse->kimi, q021 muse->kimi, q024 kimi->deepseek, q025 muse->kimi, q028 muse->kimi, q030 kimi->muse, q035 opus->muse, q040 kimi->muse, q042 kimi->deepseek, q044 muse->kimi, q046 muse->kimi, q048 opus->muse, q052 kimi->muse, q055 kimi->deepseek, q061 muse->kimi, q067 muse->kimi, q072 deepseek->kimi, q074 kimi->deepseek, q077 opus->muse, q078 muse->kimi, q080 muse->kimi, q081 kimi->deepseek, q086 muse->kimi, q092 muse->kimi, q099 muse->kimi
- **b2 Jev-only, 4-way+ctx, opus needs P>=.7** (4): q014 muse->kimi, q041 opus->kimi, q079 muse->kimi, q082 muse->kimi
- **b4 Jev 4-way+ctx, skills/tags override** (3): q014 muse->kimi, q079 muse->kimi, q082 muse->kimi
- **c hybrid (rules if confident, else Jev)** (15): q005 muse->deepseek, q011 kimi->deepseek, q014 muse->kimi, q021 muse->kimi, q024 kimi->deepseek, q040 kimi->muse, q042 kimi->deepseek, q048 opus->muse, q055 kimi->deepseek, q067 muse->kimi, q074 kimi->deepseek, q079 muse->kimi, q080 muse->kimi, q081 kimi->deepseek, q092 muse->kimi

## Per-item predictions (run1)

| id | class | pos | ctx | skill | mine (acc.) | Kimi | base | 0b | rules | b | b4 | hyb |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q001 | run_command | f | 70k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q002 | trivial_edit | f | 12k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q003 | mech_followup | f | 120k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q004 | planning_skill | f | 8k | wayfinder | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi |
| q005 | small_fix | f | 70k | implement | muse | muse | muse | muse | **deepseek** | muse | muse | **deepseek** |
| q006 | mech_followup | f | 70k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q007 | planning_noskill | f | 180k |  | kimi | kimi | **muse** | **muse** | **muse** | kimi | kimi | kimi |
| q008 | explain_locate | f | 180k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q009 | small_fix | f | 3k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q010 | sensitive_data | f | 3k |  | deepseek(kimi) | deepseek | **muse** | **opus** | deepseek | deepseek | deepseek | deepseek |
| q011 | multifile_refactor | f | 50k | implement | kimi(muse) | kimi | ~muse | ~muse | **deepseek** | kimi | kimi | **deepseek** |
| q012 | big_review | f | 60k | code-review | kimi(opus) | opus | **muse** | **muse** | ~opus | ~opus | ~opus | ~opus |
| q013 | trivial_edit | f | 3k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q014 | explain_locate | f | 180k |  | muse | kimi | muse | muse | **opus** | **kimi** | **kimi** | **kimi** |
| q015 | config_ci | f | 20k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q016 | planning_noskill | f | 2k |  | kimi(muse) | kimi | ~muse | kimi | ~muse | kimi | kimi | ~muse |
| q017 | vague_simple | f | 15k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q018 | sensitive_data | f | 3k |  | kimi(deepseek) | kimi | **muse** | **opus** | ~deepseek | ~deepseek | ~deepseek | ~deepseek |
| q019 | simple_test | f | 3k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q020 | small_fix | f | 180k | implement | muse | muse | muse | muse | **kimi** | muse | muse | muse |
| q021 | small_fix | f | 180k |  | muse | muse | muse | muse | **kimi** | muse | muse | **kimi** |
| q022 | config_ci | f | 40k | implement | muse | muse | muse | muse | muse | muse | muse | muse |
| q023 | trivial_edit | f | 6k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q024 | multifile_refactor | f | 180k |  | kimi | kimi | **muse** | **muse** | **deepseek** | kimi | kimi | **deepseek** |
| q025 | vague_simple | f | 180k |  | muse | muse | muse | muse | **kimi** | muse | muse | muse |
| q026 | simple_test | f | 40k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q027 | trivial_edit | f | 2k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q028 | mech_followup | f | 120k |  | muse | muse | muse | muse | **kimi** | muse | muse | muse |
| q029 | nonlocal_debug | f | 30k | diagnosing-bugs | kimi | kimi | **muse** | **muse** | kimi | kimi | kimi | kimi |
| q030 | nonlocal_debug | f | 15k |  | kimi(opus) | opus | **muse** | ~opus | **muse** | ~opus | ~opus | ~opus |
| q031 | bulk_mechanical | f | 4k |  | deepseek(muse) | deepseek | ~muse | ~muse | deepseek | deepseek | deepseek | deepseek |
| q032 | run_command | f | 20k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q033 | skill_routine | f | 3k | research | kimi(muse) | kimi | ~muse | ~muse | ~muse | kimi | kimi | ~muse |
| q034 | simple_test | f | 20k | tdd | muse | muse | muse | muse | muse | muse | muse | muse |
| q035 | opus_stuck | f | 120k |  | opus | opus | **muse** | **muse** | **muse** | opus | opus | opus |
| q036 | big_review | f | 60k | code-review | kimi | kimi | **muse** | **muse** | kimi | kimi | kimi | kimi |
| q037 | opus_data_money | f | 20k |  | opus(kimi) | opus | **muse** | opus | opus | opus | opus | opus |
| q038 | explain_locate | f | 25k |  | muse(kimi) | kimi | muse | muse | muse | muse | muse | muse |
| q039 | multifile_refactor | f | 80k |  | kimi(muse) | kimi | ~muse | ~muse | kimi | kimi | kimi | kimi |
| q040 | multifile_refactor | f | 80k | implement | kimi | kimi | **muse** | **muse** | **muse** | kimi | kimi | **muse** |
| q041 | opus_skill | f | 60k | improve-codebase-architecture | opus | opus | opus | opus | opus | **kimi** | opus | opus |
| q042 | multifile_feature | f | 40k |  | kimi | kimi | **muse** | **opus** | **deepseek** | kimi | kimi | **deepseek** |
| q043 | nonlocal_debug | f | 30k |  | kimi(muse) | kimi | ~muse | **opus** | kimi | kimi | kimi | kimi |
| q044 | vague_simple | f | 8k |  | muse | kimi | muse | muse | **kimi** | muse | muse | muse |
| q045 | planning_skill | f | 8k | wayfinder | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi |
| q046 | skill_routine | f | 8k | tdd | muse | kimi | muse | muse | **kimi** | muse | muse | muse |
| q047 | opus_security | f | 10k |  | opus(kimi) | opus | **muse** | opus | ~kimi | opus | opus | ~kimi |
| q048 | opus_security | f | 25k | code-review | opus(kimi) | opus | **muse** | **muse** | **muse** | opus | opus | **muse** |
| q049 | multifile_feature | f | 25k | implement | kimi(opus) | kimi | **muse** | **muse** | kimi | kimi | kimi | kimi |
| q050 | explain_locate | f | 140k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q051 | vague_simple | f | 20k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q052 | synthesis_followup | f | 150k |  | kimi | kimi | **muse** | **muse** | **muse** | kimi | kimi | kimi |
| q053 | bulk_mechanical | f | 15k |  | deepseek(kimi/muse) | deepseek | ~muse | ~muse | ~kimi | ~kimi | ~kimi | ~kimi |
| q054 | explain_locate | f | 70k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q055 | skill_routine | f | 3k | triage | kimi(muse) | kimi | ~muse | ~muse | **deepseek** | kimi | kimi | **deepseek** |
| q056 | mech_followup | f | 40k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q057 | simple_test | f | 140k | tdd | muse | muse | muse | muse | muse | muse | muse | muse |
| q058 | config_ci | f | 3k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q059 | sensitive_data | f | 6k |  | deepseek(muse) | kimi | ~muse | ~muse | deepseek | ~muse | ~muse | deepseek |
| q060 | planning_skill | f | 20k | wayfinder | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi |
| q061 | mech_followup | f | 40k |  | muse | muse | muse | muse | **kimi** | muse | muse | muse |
| q062 | config_ci | f | 3k | implement | muse | muse | muse | muse | muse | muse | muse | muse |
| q063 | trivial_edit | f | 12k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q064 | explain_locate | f | 25k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q065 | sensitive_data | f | 6k |  | deepseek | deepseek | **muse** | **muse** | deepseek | deepseek | deepseek | deepseek |
| q066 | trivial_edit | f | 6k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q067 | trivial_edit | f | 6k |  | muse | muse | muse | muse | **kimi** | muse | muse | **kimi** |
| q068 | skill_routine | f | 8k | implement | muse(kimi) | kimi | muse | muse | muse | muse | muse | muse |
| q069 | mech_followup | f | 70k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q070 | skill_routine | f | 40k | implement | kimi(opus) | kimi | **muse** | **muse** | ~opus | ~opus | ~opus | ~opus |
| q071 | opus_concurrency | f | 30k | diagnosing-bugs | opus | opus | **muse** | **muse** | opus | opus | opus | opus |
| q072 | bulk_mechanical | f | 180k |  | deepseek(muse) | deepseek | ~muse | ~muse | **kimi** | deepseek | deepseek | deepseek |
| q073 | big_review | f | 90k | code-review | kimi(opus) | kimi | **muse** | **muse** | kimi | kimi | kimi | kimi |
| q074 | multifile_refactor | f | 50k |  | kimi | kimi | **muse** | **opus** | **deepseek** | kimi | kimi | **deepseek** |
| q075 | mech_followup | f | 70k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q076 | run_command | f | 5k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q077 | opus_concurrency | f | 50k |  | opus | opus | **muse** | opus | **muse** | opus | opus | opus |
| q078 | mech_followup | f | 70k |  | muse | muse | muse | muse | **kimi** | muse | muse | muse |
| q079 | explain_locate | f | 140k |  | muse | muse | muse | muse | muse | **kimi** | **kimi** | **kimi** |
| q080 | trivial_edit | f | 12k |  | muse | muse | muse | muse | **kimi** | muse | muse | **kimi** |
| q081 | multifile_refactor | f | 15k |  | kimi(muse) | kimi | ~muse | **opus** | **deepseek** | kimi | kimi | **deepseek** |
| q082 | simple_test | f | 20k |  | muse | muse | muse | muse | muse | **kimi** | **kimi** | muse |
| q083 | mech_followup | f | 180k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q084 | bulk_mechanical | f | 20k |  | deepseek(kimi/muse) | deepseek | ~muse | ~muse | ~kimi | deepseek | deepseek | ~kimi |
| q085 | skill_routine | f | 20k | tdd | muse | muse | muse | muse | muse | muse | muse | muse |
| q086 | run_command | f | 100k |  | muse | muse | muse | muse | **kimi** | muse | muse | muse |
| q087 | vague_simple | f | 3k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q088 | nonlocal_debug | f | 15k | diagnosing-bugs | kimi(muse) | kimi | ~muse | ~muse | ~muse | kimi | kimi | kimi |
| q089 | run_command | f | 40k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q090 | nonlocal_debug | f | 70k |  | kimi(muse) | kimi | ~muse | ~muse | kimi | kimi | kimi | kimi |
| q091 | small_fix | f | 40k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q092 | small_fix | f | 70k |  | muse | muse | muse | muse | **kimi** | muse | muse | **kimi** |
| q093 | config_ci | f | 180k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q094 | synthesis_followup | f | 150k |  | kimi(muse) | kimi | ~muse | ~muse | kimi | kimi | kimi | kimi |
| q095 | small_fix | f | 30k | diagnosing-bugs | muse(kimi) | kimi | muse | muse | muse | muse | muse | muse |
| q096 | planning_noskill | f | 6k |  | kimi(muse) | kimi | ~muse | kimi | ~muse | kimi | kimi | kimi |
| q097 | synthesis_followup | f | 150k |  | kimi(muse) | kimi | ~muse | ~muse | kimi | kimi | kimi | kimi |
| q098 | simple_test | f | 140k |  | muse | muse | muse | muse | muse | muse | muse | muse |
| q099 | mech_followup | f | 20k |  | muse | muse | muse | muse | **kimi** | muse | muse | muse |
| q100 | small_fix | f | 100k |  | muse(kimi) | muse | muse | muse | ~kimi | ~kimi | ~kimi | ~kimi |
