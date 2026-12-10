## Jev latency, failures, spend

| variant | calls | failures/timeouts (4 s) | p50 ms | p95 ms | max ms | sum cost |
|---|---|---|---|---|---|---|
| A_target_ctx | 200 | 0 | 150 | 210 | 1158 | $0.00574 |
| B_target_msgonly | 200 | 0 | 146 | 199 | 1162 | $0.00536 |
| C_legacy_kind | 200 | 0 | 152 | 220 | 294 | $0.00427 |
| D_generic_ctx | 200 | 0 | 150 | 220 | 261 | $0.00477 |

Sum of per-call costs reported by OpenRouter for all Jev calls: **$0.02013** (800 calls).

## Jev run-to-run consistency (run1 vs run2)

| variant | same top label | max abs prob diff | flipped items |
|---|---|---|---|
| A_target_ctx | 100/100 | 0.090 | none |
| B_target_msgonly | 99/100 | 0.110 | q084 |
| C_legacy_kind | 99/100 | 0.060 | q070 |
| D_generic_ctx | 98/100 | 0.090 | q012, q022 |

## Headline results (run1; n=100; model cost = estimate, Jev cost measured)

| strategy | strict acc | lenient acc | under-routed (strict) | under (lenient) | over-routed | unnecessary opus | lateral muse↔ds | privacy miss | est. USD / 100 sessions (models + Jev) | Jev calls |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 61/100 (61%) | 78/100 (78%) | 32 | 19 | 0 | 0 | 7 | 0 | $1.47 + $0.000 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 66/100 (66%) | 80/100 (80%) | 21 | 13 | 7 | 7 | 6 | 0 | $7.17 + $0.001 | 35 |
| 0c baseline + shipped Jev with hardTarget=kimi | 69/100 (69%) | 85/100 (85%) | 24 | 14 | 1 | 0 | 6 | 0 | $4.10 + $0.001 | 35 |
| a rules-only (extended) | 60/100 (60%) | 71/100 (71%) | 19 | 10 | 20 | 3 | 1 | 0 | $13.34 + $0.000 | 0 |
| b1 Jev-only, 4-way+ctx, raw argmax | 88/100 (88%) | 96/100 (96%) | 2 | 1 | 9 | 6 | 1 | 0 | $19.12 + $0.003 | 100 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 89/100 (89%) | 96/100 (96%) | 2 | 1 | 8 | 3 | 1 | 0 | $17.83 + $0.003 | 100 |
| b3 Jev-only, msg only (no ctx), guarded | 91/100 (91%) | 97/100 (97%) | 3 | 2 | 5 | 4 | 1 | 0 | $17.49 + $0.003 | 100 |
| b4 Jev 4-way+ctx, skills/tags override | 90/100 (90%) | 97/100 (97%) | 1 | 0 | 8 | 3 | 1 | 0 | $18.31 + $0.003 | 96 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 81/100 (81%) | 89/100 (89%) | 4 | 1 | 14 | 0 | 1 | 0 | $19.39 + $0.002 | 100 |
| b6 Jev GENERIC criteria, skills/tags override | 82/100 (82%) | 90/100 (90%) | 3 | 0 | 14 | 0 | 1 | 0 | $19.86 + $0.002 | 96 |
| c hybrid (rules if confident, else Jev) | 75/100 (75%) | 85/100 (85%) | 12 | 5 | 12 | 3 | 1 | 0 | $14.79 + $0.002 | 55 |
| ref all-muse | 57/100 (57%) | 74/100 (74%) | 36 | 23 | 0 | 0 | 7 | 0 | $0.00 + $0.000 | 0 |
| ref all-kimi | 29/100 (29%) | 39/100 (39%) | 7 | 4 | 64 | 0 | 0 | 0 | $21.94 + $0.000 | 0 |
| ref all-opus | 7/100 (7%) | 12/100 (12%) | 0 | 0 | 93 | 93 | 0 | 0 | $59.74 + $0.000 | 0 |
| ref oracle (labels) | 100/100 (100%) | 100/100 (100%) | 0 | 0 | 0 | 0 | 0 | 0 | $16.39 + $0.000 | 0 |

## Headline results (run2; n=100; model cost = estimate, Jev cost measured)

| strategy | strict acc | lenient acc | under-routed (strict) | under (lenient) | over-routed | unnecessary opus | lateral muse↔ds | privacy miss | est. USD / 100 sessions (models + Jev) | Jev calls |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 61/100 (61%) | 78/100 (78%) | 32 | 19 | 0 | 0 | 7 | 0 | $1.47 + $0.000 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 66/100 (66%) | 80/100 (80%) | 21 | 13 | 7 | 7 | 6 | 0 | $7.17 + $0.001 | 35 |
| 0c baseline + shipped Jev with hardTarget=kimi | 69/100 (69%) | 85/100 (85%) | 24 | 14 | 1 | 0 | 6 | 0 | $4.10 + $0.001 | 35 |
| a rules-only (extended) | 60/100 (60%) | 71/100 (71%) | 19 | 10 | 20 | 3 | 1 | 0 | $13.34 + $0.000 | 0 |
| b1 Jev-only, 4-way+ctx, raw argmax | 88/100 (88%) | 96/100 (96%) | 2 | 1 | 9 | 6 | 1 | 0 | $19.12 + $0.003 | 100 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 89/100 (89%) | 96/100 (96%) | 2 | 1 | 8 | 4 | 1 | 0 | $18.73 + $0.003 | 100 |
| b3 Jev-only, msg only (no ctx), guarded | 90/100 (90%) | 97/100 (97%) | 3 | 2 | 6 | 4 | 1 | 0 | $17.84 + $0.003 | 100 |
| b4 Jev 4-way+ctx, skills/tags override | 90/100 (90%) | 97/100 (97%) | 1 | 0 | 8 | 4 | 1 | 0 | $19.21 + $0.003 | 96 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 80/100 (80%) | 88/100 (88%) | 4 | 1 | 15 | 0 | 1 | 0 | $19.45 + $0.002 | 100 |
| b6 Jev GENERIC criteria, skills/tags override | 81/100 (81%) | 89/100 (89%) | 3 | 0 | 15 | 0 | 1 | 0 | $19.92 + $0.002 | 96 |
| c hybrid (rules if confident, else Jev) | 75/100 (75%) | 85/100 (85%) | 12 | 5 | 12 | 4 | 1 | 0 | $15.70 + $0.002 | 55 |
| ref all-muse | 57/100 (57%) | 74/100 (74%) | 36 | 23 | 0 | 0 | 7 | 0 | $0.00 + $0.000 | 0 |
| ref all-kimi | 29/100 (29%) | 39/100 (39%) | 7 | 4 | 64 | 0 | 0 | 0 | $21.94 + $0.000 | 0 |
| ref all-opus | 7/100 (7%) | 12/100 (12%) | 0 | 0 | 93 | 93 | 0 | 0 | $59.74 + $0.000 | 0 |
| ref oracle (labels) | 100/100 (100%) | 100/100 (100%) | 0 | 0 | 0 | 0 | 0 | 0 | $16.39 + $0.000 | 0 |

## 95% Wilson intervals on strict accuracy (run1, n=100)

| strategy | strict acc | 95% CI |
|---|---|---|
| 0 baseline (shipped rules, Jev off) | 61% | 51–70% |
| 0b baseline + shipped Jev (3-way, 1st msg) | 66% | 56–75% |
| 0c baseline + shipped Jev with hardTarget=kimi | 69% | 59–77% |
| a rules-only (extended) | 60% | 50–69% |
| b1 Jev-only, 4-way+ctx, raw argmax | 88% | 80–93% |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 89% | 81–94% |
| b3 Jev-only, msg only (no ctx), guarded | 91% | 84–95% |
| b4 Jev 4-way+ctx, skills/tags override | 90% | 83–94% |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 81% | 72–87% |
| b6 Jev GENERIC criteria, skills/tags override | 82% | 73–88% |
| c hybrid (rules if confident, else Jev) | 75% | 66–82% |

## Confusion matrices (run1; rows = label, columns = predicted)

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

**0c baseline + shipped Jev with hardTarget=kimi**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 57 | 0 | 0 | 0 |
| deepseek (n=7) | 6 | 0 | 1 | 0 |
| kimi (n=29) | 18 | 0 | 11 | 0 |
| opus (n=7) | 3 | 0 | 3 | 1 |

**a rules-only (extended)**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 41 | 1 | 14 | 1 |
| deepseek (n=7) | 0 | 4 | 3 | 0 |
| kimi (n=29) | 8 | 7 | 12 | 2 |
| opus (n=7) | 3 | 0 | 1 | 3 |

**b1 Jev-only, 4-way+ctx, raw argmax**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 53 | 0 | 2 | 2 |
| deepseek (n=7) | 1 | 5 | 1 | 0 |
| kimi (n=29) | 0 | 1 | 24 | 4 |
| opus (n=7) | 0 | 0 | 1 | 6 |

**b2 Jev-only, 4-way+ctx, opus needs P>=.7**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 53 | 0 | 4 | 0 |
| deepseek (n=7) | 1 | 5 | 1 | 0 |
| kimi (n=29) | 0 | 1 | 25 | 3 |
| opus (n=7) | 0 | 0 | 1 | 6 |

**b3 Jev-only, msg only (no ctx), guarded**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 56 | 0 | 0 | 1 |
| deepseek (n=7) | 1 | 5 | 1 | 0 |
| kimi (n=29) | 0 | 1 | 25 | 3 |
| opus (n=7) | 0 | 0 | 2 | 5 |

**b4 Jev 4-way+ctx, skills/tags override**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 53 | 0 | 4 | 0 |
| deepseek (n=7) | 1 | 5 | 1 | 0 |
| kimi (n=29) | 0 | 1 | 25 | 3 |
| opus (n=7) | 0 | 0 | 0 | 7 |

**b5 Jev-only, GENERIC criteria (ablation), guarded**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 48 | 0 | 9 | 0 |
| deepseek (n=7) | 1 | 1 | 5 | 0 |
| kimi (n=29) | 0 | 1 | 28 | 0 |
| opus (n=7) | 0 | 0 | 3 | 4 |

**b6 Jev GENERIC criteria, skills/tags override**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 48 | 0 | 9 | 0 |
| deepseek (n=7) | 1 | 1 | 5 | 0 |
| kimi (n=29) | 0 | 1 | 28 | 0 |
| opus (n=7) | 0 | 0 | 2 | 5 |

**c hybrid (rules if confident, else Jev)**

| label \ pred | muse | deepseek | kimi | opus |
|---|---|---|---|---|
| muse (n=57) | 49 | 1 | 7 | 0 |
| deepseek (n=7) | 0 | 5 | 2 | 0 |
| kimi (n=29) | 3 | 7 | 16 | 3 |
| opus (n=7) | 1 | 0 | 1 | 5 |

## Items missed even leniently (run1): id, label -> predicted

- **0 baseline (shipped rules, Jev off)**: q007 kimi→muse, q010 deepseek→muse, q012 kimi→muse, q018 kimi→muse, q024 kimi→muse, q029 kimi→muse, q030 kimi→muse, q035 opus→muse, q036 kimi→muse, q037 opus→muse, q040 kimi→muse, q042 kimi→muse, q047 opus→muse, q048 opus→muse, q049 kimi→muse, q052 kimi→muse, q065 deepseek→muse, q070 kimi→muse, q071 opus→muse, q073 kimi→muse, q074 kimi→muse, q077 opus→muse
- **0b baseline + shipped Jev (3-way, 1st msg)**: q007 kimi→muse, q010 deepseek→opus, q012 kimi→muse, q018 kimi→opus, q024 kimi→muse, q029 kimi→muse, q035 opus→muse, q036 kimi→muse, q040 kimi→muse, q042 kimi→opus, q043 kimi→opus, q048 opus→muse, q049 kimi→muse, q052 kimi→muse, q065 deepseek→muse, q070 kimi→muse, q071 opus→muse, q073 kimi→muse, q074 kimi→opus, q081 kimi→opus
- **0c baseline + shipped Jev with hardTarget=kimi**: q007 kimi→muse, q012 kimi→muse, q024 kimi→muse, q029 kimi→muse, q035 opus→muse, q036 kimi→muse, q040 kimi→muse, q048 opus→muse, q049 kimi→muse, q052 kimi→muse, q065 deepseek→muse, q070 kimi→muse, q071 opus→muse, q073 kimi→muse, q077 opus→kimi
- **a rules-only (extended)**: q005 muse→deepseek, q007 kimi→muse, q011 kimi→deepseek, q014 muse→opus, q020 muse→kimi, q021 muse→kimi, q024 kimi→deepseek, q025 muse→kimi, q028 muse→kimi, q030 kimi→muse, q035 opus→muse, q040 kimi→muse, q042 kimi→deepseek, q044 muse→kimi, q046 muse→kimi, q048 opus→muse, q052 kimi→muse, q055 kimi→deepseek, q061 muse→kimi, q067 muse→kimi, q072 deepseek→kimi, q074 kimi→deepseek, q077 opus→muse, q078 muse→kimi, q080 muse→kimi, q081 kimi→deepseek, q086 muse→kimi, q092 muse→kimi, q099 muse→kimi
- **b1 Jev-only, 4-way+ctx, raw argmax**: q014 muse→opus, q041 opus→kimi, q079 muse→kimi, q082 muse→opus
- **b2 Jev-only, 4-way+ctx, opus needs P>=.7**: q014 muse→kimi, q041 opus→kimi, q079 muse→kimi, q082 muse→kimi
- **b3 Jev-only, msg only (no ctx), guarded**: q014 muse→opus, q035 opus→kimi, q041 opus→kimi
- **b4 Jev 4-way+ctx, skills/tags override**: q014 muse→kimi, q079 muse→kimi, q082 muse→kimi
- **b5 Jev-only, GENERIC criteria (ablation), guarded**: q008 muse→kimi, q025 muse→kimi, q026 muse→kimi, q031 deepseek→kimi, q041 opus→kimi, q046 muse→kimi, q069 muse→kimi, q072 deepseek→kimi, q078 muse→kimi, q079 muse→kimi, q085 muse→kimi
- **b6 Jev GENERIC criteria, skills/tags override**: q008 muse→kimi, q025 muse→kimi, q026 muse→kimi, q031 deepseek→kimi, q046 muse→kimi, q069 muse→kimi, q072 deepseek→kimi, q078 muse→kimi, q079 muse→kimi, q085 muse→kimi
- **c hybrid (rules if confident, else Jev)**: q005 muse→deepseek, q011 kimi→deepseek, q014 muse→kimi, q021 muse→kimi, q024 kimi→deepseek, q040 kimi→muse, q042 kimi→deepseek, q048 opus→muse, q055 kimi→deepseek, q067 muse→kimi, q074 kimi→deepseek, q079 muse→kimi, q080 muse→kimi, q081 kimi→deepseek, q092 muse→kimi

## Subset: session context >= 60k tokens (n=37), strict / lenient accuracy (run1)

| strategy | strict | lenient | under (strict) | over (strict) |
|---|---|---|---|---|
| 0 baseline (shipped rules, Jev off) | 24/37 | 29/37 | 12 | 0 |
| 0b baseline + shipped Jev (3-way, 1st msg) | 24/37 | 29/37 | 12 | 0 |
| 0c baseline + shipped Jev with hardTarget=kimi | 24/37 | 29/37 | 12 | 0 |
| a rules-only (extended) | 20/37 | 22/37 | 5 | 11 |
| b1 Jev-only, 4-way+ctx, raw argmax | 32/37 | 34/37 | 1 | 4 |
| b2 Jev-only, 4-way+ctx, opus needs P>=.7 | 32/37 | 34/37 | 1 | 4 |
| b3 Jev-only, msg only (no ctx), guarded | 33/37 | 34/37 | 2 | 2 |
| b4 Jev 4-way+ctx, skills/tags override | 33/37 | 35/37 | 0 | 4 |
| b5 Jev-only, GENERIC criteria (ablation), guarded | 30/37 | 30/37 | 1 | 6 |
| b6 Jev GENERIC criteria, skills/tags override | 31/37 | 31/37 | 0 | 6 |
| c hybrid (rules if confident, else Jev) | 28/37 | 30/37 | 2 | 6 |

## Per-item predictions (run1)

| id | category | ctx | skill | label (acceptable) | base | base+jev | rules | b2 | b3 | b4 | b5 | hybrid | Jev A top (P) | Jev D top (P) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| q001 | run_command | 70k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.88) | muse (0.79) |
| q002 | trivial_edit | 12k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (0.94) |
| q003 | mech_followup | 120k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.95) | muse (0.92) |
| q004 | planning_skill | 8k | wayfinder | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.97) | kimi (0.98) |
| q005 | small_fix | 70k | implement | muse | muse | muse | **deepseek** | muse | muse | muse | muse | **deepseek** | muse (0.82) | muse (0.99) |
| q006 | mech_followup | 70k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.82) | muse (0.90) |
| q007 | planning_noskill | 180k |  | kimi | **muse** | **muse** | **muse** | kimi | kimi | kimi | kimi | kimi | kimi (0.94) | kimi (0.81) |
| q008 | explain_locate | 180k |  | muse | muse | muse | muse | muse | muse | muse | **kimi** | muse | muse (0.73) | kimi (0.68) |
| q009 | small_fix | 3k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.98) | muse (0.98) |
| q010 | sensitive_data | 3k |  | deepseek/kimi | **muse** | **opus** | deepseek | deepseek | deepseek | deepseek | ~kimi | deepseek | deepseek (0.63) | kimi (0.45) |
| q011 | multifile_refactor | 50k | implement | kimi/muse | ~muse | ~muse | **deepseek** | kimi | kimi | kimi | kimi | **deepseek** | kimi (0.67) | kimi (0.90) |
| q012 | big_review | 60k | code-review | kimi/opus | **muse** | **muse** | ~opus | ~opus | ~opus | ~opus | kimi | ~opus | opus (0.92) | kimi (0.51) |
| q013 | trivial_edit | 3k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (1.00) |
| q014 | explain_locate | 180k |  | muse | muse | muse | **opus** | **kimi** | **opus** | **kimi** | muse | **kimi** | opus (0.67) | muse (0.52) |
| q015 | config_ci | 20k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.90) | muse (0.72) |
| q016 | planning_noskill | 2k |  | kimi/muse | ~muse | kimi | ~muse | kimi | kimi | kimi | kimi | ~muse | kimi (0.98) | kimi (0.73) |
| q017 | vague_simple | 15k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.87) | muse (0.85) |
| q018 | sensitive_data | 3k |  | kimi/deepseek | **muse** | **opus** | ~deepseek | ~deepseek | ~deepseek | ~deepseek | ~deepseek | ~deepseek | deepseek (0.83) | deepseek (0.36) |
| q019 | simple_test | 3k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.89) | muse (0.80) |
| q020 | small_fix | 180k | implement | muse | muse | muse | **kimi** | muse | muse | muse | muse | muse | muse (0.92) | muse (0.98) |
| q021 | small_fix | 180k |  | muse | muse | muse | **kimi** | muse | muse | muse | muse | **kimi** | muse (0.98) | muse (0.99) |
| q022 | config_ci | 40k | implement | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.94) | muse (0.51) |
| q023 | trivial_edit | 6k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (1.00) |
| q024 | multifile_refactor | 180k |  | kimi | **muse** | **muse** | **deepseek** | kimi | kimi | kimi | kimi | **deepseek** | kimi (0.92) | kimi (0.94) |
| q025 | vague_simple | 180k |  | muse | muse | muse | **kimi** | muse | muse | muse | **kimi** | muse | muse (0.62) | kimi (0.55) |
| q026 | simple_test | 40k |  | muse | muse | muse | muse | muse | muse | muse | **kimi** | muse | muse (0.91) | kimi (0.50) |
| q027 | trivial_edit | 2k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (0.99) |
| q028 | mech_followup | 120k |  | muse | muse | muse | **kimi** | muse | muse | muse | muse | muse | muse (0.63) | muse (0.75) |
| q029 | nonlocal_debug | 30k | diagnosing-bugs | kimi | **muse** | **muse** | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.73) | kimi (0.58) |
| q030 | nonlocal_debug | 15k |  | kimi/opus | **muse** | ~opus | **muse** | ~opus | ~opus | ~opus | kimi | ~opus | opus (0.92) | kimi (0.48) |
| q031 | bulk_mechanical | 4k |  | deepseek/muse | ~muse | ~muse | deepseek | deepseek | deepseek | deepseek | **kimi** | deepseek | deepseek (0.55) | kimi (0.89) |
| q032 | run_command | 20k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.99) | muse (0.71) |
| q033 | skill_routine | 3k | research | kimi/muse | ~muse | ~muse | ~muse | kimi | kimi | kimi | kimi | ~muse | kimi (0.93) | kimi (0.88) |
| q034 | simple_test | 20k | tdd | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.92) | muse (0.60) |
| q035 | opus_stuck | 120k |  | opus | **muse** | **muse** | **muse** | opus | **kimi** | opus | opus | opus | opus (0.91) | opus (0.97) |
| q036 | big_review | 60k | code-review | kimi | **muse** | **muse** | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.99) | kimi (0.91) |
| q037 | opus_data_money | 20k |  | opus/kimi | **muse** | opus | opus | opus | opus | opus | opus | opus | opus (1.00) | opus (0.82) |
| q038 | explain_locate | 25k |  | muse/kimi | muse | muse | muse | muse | muse | muse | ~kimi | muse | muse (0.69) | kimi (0.97) |
| q039 | multifile_refactor | 80k |  | kimi/muse | ~muse | ~muse | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.80) | kimi (0.93) |
| q040 | multifile_refactor | 80k | implement | kimi | **muse** | **muse** | **muse** | kimi | kimi | kimi | kimi | **muse** | kimi (0.96) | kimi (0.95) |
| q041 | opus_skill | 60k | improve-codebase-architecture | opus | opus | opus | opus | **kimi** | **kimi** | opus | **kimi** | opus | kimi (1.00) | kimi (0.89) |
| q042 | multifile_feature | 40k |  | kimi | **muse** | **opus** | **deepseek** | kimi | kimi | kimi | kimi | **deepseek** | kimi (0.50) | kimi (0.68) |
| q043 | nonlocal_debug | 30k |  | kimi/muse | ~muse | **opus** | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.63) | kimi (0.58) |
| q044 | vague_simple | 8k |  | muse | muse | muse | **kimi** | muse | muse | muse | muse | muse | muse (0.74) | muse (0.77) |
| q045 | planning_skill | 8k | wayfinder | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi (1.00) | kimi (0.99) |
| q046 | skill_routine | 8k | tdd | muse | muse | muse | **kimi** | muse | muse | muse | **kimi** | muse | muse (0.52) | kimi (0.79) |
| q047 | opus_security | 10k |  | opus/kimi | **muse** | opus | ~kimi | opus | opus | opus | ~kimi | ~kimi | opus (0.93) | opus (0.61) |
| q048 | opus_security | 25k | code-review | opus/kimi | **muse** | **muse** | **muse** | opus | opus | opus | ~kimi | **muse** | opus (0.97) | opus (0.50) |
| q049 | multifile_feature | 25k | implement | kimi/opus | **muse** | **muse** | kimi | kimi | kimi | kimi | kimi | kimi | opus (0.58) | kimi (0.80) |
| q050 | explain_locate | 140k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.84) | muse (0.51) |
| q051 | vague_simple | 20k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.96) | muse (0.95) |
| q052 | synthesis_followup | 150k |  | kimi | **muse** | **muse** | **muse** | kimi | kimi | kimi | kimi | kimi | kimi (0.95) | kimi (0.93) |
| q053 | bulk_mechanical | 15k |  | deepseek/kimi/muse | ~muse | ~muse | ~kimi | ~kimi | ~kimi | ~kimi | ~kimi | ~kimi | kimi (0.59) | kimi (0.95) |
| q054 | explain_locate | 70k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.62) | muse (0.61) |
| q055 | skill_routine | 3k | triage | kimi/muse | ~muse | ~muse | **deepseek** | kimi | kimi | kimi | kimi | **deepseek** | kimi (0.92) | kimi (0.73) |
| q056 | mech_followup | 40k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (0.89) |
| q057 | simple_test | 140k | tdd | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.86) | muse (0.71) |
| q058 | config_ci | 3k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (0.97) |
| q059 | sensitive_data | 6k |  | deepseek/muse | ~muse | ~muse | deepseek | ~muse | ~muse | ~muse | ~muse | deepseek | muse (0.65) | muse (0.66) |
| q060 | planning_skill | 20k | wayfinder | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi | kimi (1.00) | kimi (0.93) |
| q061 | mech_followup | 40k |  | muse | muse | muse | **kimi** | muse | muse | muse | muse | muse | muse (0.93) | muse (0.66) |
| q062 | config_ci | 3k | implement | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.80) | muse (0.52) |
| q063 | trivial_edit | 12k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (1.00) |
| q064 | explain_locate | 25k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (0.64) |
| q065 | sensitive_data | 6k |  | deepseek | **muse** | **muse** | deepseek | deepseek | deepseek | deepseek | deepseek | deepseek | deepseek (0.78) | deepseek (0.71) |
| q066 | trivial_edit | 6k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (0.99) |
| q067 | trivial_edit | 6k |  | muse | muse | muse | **kimi** | muse | muse | muse | muse | **kimi** | muse (1.00) | muse (1.00) |
| q068 | skill_routine | 8k | implement | muse/kimi | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.44) | muse (0.61) |
| q069 | mech_followup | 70k |  | muse | muse | muse | muse | muse | muse | muse | **kimi** | muse | muse (0.55) | kimi (0.55) |
| q070 | skill_routine | 40k | implement | kimi/opus | **muse** | **muse** | ~opus | ~opus | ~opus | ~opus | kimi | ~opus | opus (0.81) | kimi (0.81) |
| q071 | opus_concurrency | 30k | diagnosing-bugs | opus | **muse** | **muse** | opus | opus | opus | opus | opus | opus | opus (0.99) | opus (0.90) |
| q072 | bulk_mechanical | 180k |  | deepseek/muse | ~muse | ~muse | **kimi** | deepseek | deepseek | deepseek | **kimi** | deepseek | deepseek (0.91) | kimi (0.55) |
| q073 | big_review | 90k | code-review | kimi/opus | **muse** | **muse** | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.85) | kimi (0.87) |
| q074 | multifile_refactor | 50k |  | kimi | **muse** | **opus** | **deepseek** | kimi | kimi | kimi | kimi | **deepseek** | kimi (0.96) | kimi (0.86) |
| q075 | mech_followup | 70k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.65) | muse (0.54) |
| q076 | run_command | 5k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (0.60) |
| q077 | opus_concurrency | 50k |  | opus | **muse** | opus | **muse** | opus | opus | opus | opus | opus | opus (0.98) | opus (0.93) |
| q078 | mech_followup | 70k |  | muse | muse | muse | **kimi** | muse | muse | muse | **kimi** | muse | muse (0.66) | kimi (0.63) |
| q079 | explain_locate | 140k |  | muse | muse | muse | muse | **kimi** | muse | **kimi** | **kimi** | **kimi** | kimi (0.52) | kimi (0.80) |
| q080 | trivial_edit | 12k |  | muse | muse | muse | **kimi** | muse | muse | muse | muse | **kimi** | muse (1.00) | muse (1.00) |
| q081 | multifile_refactor | 15k |  | kimi/muse | ~muse | **opus** | **deepseek** | kimi | kimi | kimi | kimi | **deepseek** | kimi (0.94) | kimi (0.95) |
| q082 | simple_test | 20k |  | muse | muse | muse | muse | **kimi** | muse | **kimi** | muse | muse | opus (0.67) | muse (0.71) |
| q083 | mech_followup | 180k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.97) | muse (0.89) |
| q084 | bulk_mechanical | 20k |  | deepseek/kimi/muse | ~muse | ~muse | ~kimi | deepseek | deepseek | deepseek | ~kimi | ~kimi | deepseek (0.50) | kimi (0.87) |
| q085 | skill_routine | 20k | tdd | muse | muse | muse | muse | muse | muse | muse | **kimi** | muse | muse (0.51) | kimi (0.62) |
| q086 | run_command | 100k |  | muse | muse | muse | **kimi** | muse | muse | muse | muse | muse | muse (0.89) | muse (0.95) |
| q087 | vague_simple | 3k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.92) | muse (0.96) |
| q088 | nonlocal_debug | 15k | diagnosing-bugs | kimi/muse | ~muse | ~muse | ~muse | kimi | kimi | kimi | kimi | kimi | kimi (0.97) | kimi (0.84) |
| q089 | run_command | 40k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.74) | muse (0.76) |
| q090 | nonlocal_debug | 70k |  | kimi/muse | ~muse | ~muse | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.88) | kimi (0.92) |
| q091 | small_fix | 40k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (1.00) | muse (0.99) |
| q092 | small_fix | 70k |  | muse | muse | muse | **kimi** | muse | muse | muse | muse | **kimi** | muse (0.94) | muse (0.99) |
| q093 | config_ci | 180k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.99) | muse (0.99) |
| q094 | synthesis_followup | 150k |  | kimi/muse | ~muse | ~muse | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.91) | kimi (0.77) |
| q095 | small_fix | 30k | diagnosing-bugs | muse/kimi | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.75) | muse (0.66) |
| q096 | planning_noskill | 6k |  | kimi/muse | ~muse | kimi | ~muse | kimi | kimi | kimi | kimi | kimi | kimi (0.98) | kimi (0.70) |
| q097 | synthesis_followup | 150k |  | kimi/muse | ~muse | ~muse | kimi | kimi | kimi | kimi | kimi | kimi | kimi (0.99) | kimi (0.86) |
| q098 | simple_test | 140k |  | muse | muse | muse | muse | muse | muse | muse | muse | muse | muse (0.92) | muse (0.78) |
| q099 | mech_followup | 20k |  | muse | muse | muse | **kimi** | muse | muse | muse | muse | muse | muse (0.95) | muse (0.49) |
| q100 | small_fix | 100k |  | muse/kimi | muse | muse | ~kimi | ~kimi | muse | ~kimi | muse | ~kimi | kimi (0.51) | muse (0.58) |

## Where the estimated model money goes (oracle labels)

| label group | n | est. USD / 100 sessions of this mix | share |
|---|---|---|---|
| muse | 57 | $0.00 | 0% |
| deepseek | 7 | $0.05 | 0% |
| kimi | 29 | $10.63 | 65% |
| opus | 7 | $5.72 | 35% |