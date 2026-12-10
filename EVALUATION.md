# Routing evaluation

Two offline evaluations of how this router should pick Muse, DeepSeek, Kimi, or Opus. **v2 is the one to trust.** v1's tie between keyword rules and Jev did not hold on new prompts.

Raw files live in [`eval/`](eval/). The authoritative write-up is [`eval/v2/results-v2.md`](eval/v2/results-v2.md). Spanish summary: [es/EVALUATION.md](es/EVALUATION.md).

## What was compared

Labels mean "the cheapest model that would very likely finish the task without a retry." `muse` and `deepseek` are the same capability tier (a lateral choice). `kimi` is above them. `opus` is above Kimi. Strict accuracy must match the single label. Lenient accuracy also accepts the item's `acceptable` set.

| Set | Prompts | How the prompts were written | Strategies |
|---|---|---|---|
| v1 | 43 | Written by the same person who wrote the keyword rules and the rubric | Tuned to those prompts, then frozen |
| v2 | 100, held out | Drafted by another model from slot specs, after the strategies were frozen. Max text overlap with v1 is 0.55 on one generic phrase | Byte-for-byte copies in `eval/v2/frozen/`, hashed before any v2 prompt existed |

v2 labels: the author's labels, plus a blind second labeler (Kimi K3.1 Pro, rubric and item only) on all 100, and Opus 5.5 on the 12 items where that mattered. Exact agreement with Kimi was 91/100 (Cohen's kappa 0.85). Both labelers apply the same rubric, so agreement measures how clear the rubric is, not whether the policy is the right one.

## Headline

v1, n=43, strict accuracy. Rules-only and Jev-only were inside each other's noise:

| Strategy | Strict |
|---|---|
| Shipped rules (skills and tags only), Jev off | 44% |
| Shipped 3-way Jev, first message only | 63% |
| Keyword rules | 91% |
| Jev 4-way, skills/tags override (b4) | 95% |

v2, n=100, author's labels, Jev run 1. Wilson intervals are about ±9 points.

| Strategy | Strict | Lenient | Under-routed (lenient) | Unnecessary Opus (strict) |
|---|---|---|---|---|
| Shipped rules, Jev off | 61% | 78% | 19 | 0 |
| Shipped 3-way Jev, first message only | 66% | 80% | 13 | 7 |
| Keyword rules (the v1 91% system) | **60%** | 71% | 10 | 3 |
| Jev 4-way, skills/tags override (b4) | **90%** | **97%** | 0 | 3 |
| Jev 4-way, message only, no context size (b3) | 91% | 97% | 2 | 4 |

On the 91 items where the two labelers agreed, b4 was 93% strict / 99% lenient. A paired test of keyword rules vs b4 was significant (b4 right and rules wrong on 33 items, the reverse on 3).

Keyword rules fell from 91% on the prompts they were written beside to 60% on held-out prompts. Ordinary words (`secret`, `customer`, `password`, `spec`, `design`, `across`) fired the wrong rule. Jev's frozen 4-way prompt did not.

Other results that the router now follows:

- Passing the context size into Jev did not help (message-only was as accurate, and a few long read-only questions were pushed up when the size was included).
- The old 3-way prompt (`routine` / `planning` / `hard`) sent ordinary large tasks to Opus.
- Skill and tag overrides are required: without them, `improve-codebase-architecture` went to Kimi.
- Jev answered 800 calls with 0 failures and a median latency of about 150 ms.
- Classifying follow-ups mattered (42 of 100 items). The evaluation gave Jev a one-line session summary on those. This repo classifies the message text alone. A summary is a possible later improvement; it was not ablated.

Post-hoc keyword tweaks, fit on these same 100 items, reached 77% strict for rules and 91% for b4 plus a narrower privacy regex. Those numbers are optimistic. They are not a reason to ship a keyword policy.

## What the router does with this

Jev stays **off** unless `costRouter.jevClassifier.enabled` is true or `PI_COST_ROUTER_JEV=1`.

When it is on, the code is strategy b4 with two deliberate differences from the frozen scorer, both called out in the v2 recommendation:

1. The classifier sees the message only. No context size, no session summary.
2. A narrow privacy rule forces the paid DeepSeek slug for a pasted live key, the phrase "real customer data" / "real user data", or a production export. It does not match `STRIPE_WEBHOOK_SECRET`, `CustomerAccount`, or the word `password`. Explicit skills and tags (`#kimi`, `#opus`, `/cheap`) still win.

Muse remains the default. Two consecutive tool errors still move a cheap executor to Kimi, and four move to Opus. If Jev errors or times out, the message goes to Muse and that escalation still applies. Details are in the model-selection section of [README.md](README.md).

## Limitations

- Labels are a judgment. 31 of 100 v2 items were marked borderline by the author.
- Prompts are synthetic. Opus-worthy items name the problem more plainly than a real message might. Seven Opus items and seven DeepSeek items are too few for a per-class claim.
- The 4-way criteria are the rubric restated. A generic-criteria ablation lost about 8 strict points, so the prompt text is part of the behavior.
- Nobody measured whether Muse, Kimi, or Opus actually solved the tasks. The label is "a cheap model would be enough," not a quality score.
- Cost figures in the raw reports are estimates. They leave out the cost of doing the work again after an under-route, which is why "always Muse" looks cheap.
- The one-line session summary used for v2 follow-ups is not what the extension sends.

## Run it again

Scripts read `OPENROUTER_API_KEY` from the environment and do not write it. Do not put the key in a file in this repo.

v1, from `eval/`:

```bash
export OPENROUTER_API_KEY=...
python3 run_jev.py run1
python3 run_jev.py run2
python3 score.py
```

v2, from `eval/v2/` (the frozen client and strategies stay hashed; `verify_freeze.sh` checks them):

```bash
export OPENROUTER_API_KEY=...
python3 frozen/run_jev.py run1
python3 score_v2.py
bash verify_freeze.sh
```

`score_v2.py` rewrites `results_frozen_format.md` from the frozen scorer. The narrative report is `results-v2.md`.

To score your own traffic, log classifications with `PI_COST_ROUTER_LOG` (one JSON line per call) and build a `dataset.json` in the same shape as `eval/v2/dataset.json`: `id`, `prompt`, `skill`, `position` (`first` or `follow-up`), `ctx_tokens`, `target`, `acceptable`, `est_requests`, `est_out_tokens`. Point a copy of the scorer at that file. Label before you look at the router's choice. A fresh sample is required before treating any rule tuned on v2 as evidence.
