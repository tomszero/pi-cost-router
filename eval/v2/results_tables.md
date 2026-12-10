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