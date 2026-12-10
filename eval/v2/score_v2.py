"""v2 scoring. Runs the FROZEN v1 scorer unchanged (for the v1-format tables against my labels) and adds:
alternative label sets (Kimi labeler, agreed subset), Wilson CIs, McNemar, kappa, per-class breakdown, subsets.
Strategies, Jev prompts and the cost model are imported from frozen/ and never edited here."""
import json, math, runpy, sys, os, statistics as st
from collections import Counter, defaultdict
sys.path.insert(0, "frozen")
import io, contextlib, shutil
with contextlib.redirect_stdout(io.StringIO()): G = runpy.run_path("frozen/score.py")   # frozen v1 scorer; also writes results_body.md (frozen-format tables, my labels)
shutil.move("results_body.md", "results_frozen_format.md")
D, R, STRATS, REFS, session_cost, TIER, TARGETS = G["D"], G["R"], G["STRATS"], G["REFS"], G["session_cost"], G["TIER"], G["TARGETS"]
K = json.load(open("labels_kimi.json")); O = json.load(open("labels_opus.json"))
N = len(D)
def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); a = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return ((c - a) / d, (c + a) / d)
def binom_two_sided(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c); p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)
# ----- label sets: id -> (label, acceptable set), and membership
LS = {}
LS["mine"] = {i["id"]: (i["target"], set(i["acceptable"])) for i in D}
LS["kimi"] = {i["id"]: (K[i["id"]]["label"], {K[i["id"]]["label"]} | set(K[i["id"]].get("acceptable", []))) for i in D}
agreed_ids = [i["id"] for i in D if i["target"] == K[i["id"]]["label"]]
LS["agreed"] = {q: (LS["mine"][q][0], LS["mine"][q][1] | LS["kimi"][q][1]) for q in agreed_ids}
ITEMS = {i["id"]: i for i in D}
# ----- predictions
def preds(fn, run):
    out = {}
    for i in D:
        t, jv = fn(i, run); out[i["id"]] = (t, jv)
    return out
PRED = {(name, run): preds(fn, run) for name, fn in STRATS for run in ("run1", "run2")}
NAMES = [n for n, _ in STRATS]
def metrics(name, run, labelset):
    L = LS[labelset]; P = PRED[(name, run)]; ids = list(L)
    s = l = under = under_l = over = uopus = uopus_l = lat = priv = 0; cost = jc = 0.0
    byc = defaultdict(lambda: [0, 0, 0])
    for q in ids:
        t = P[q][0]; lab, acc = L[q]
        ok = t == lab; okl = t in acc
        s += ok; l += okl
        if TIER[t] < TIER[lab]: under += 1
        if TIER[t] > TIER[lab]: over += 1
        if TIER[t] < min(TIER[a] for a in acc): under_l += 1
        if t == "opus" and lab != "opus": uopus += 1
        if t == "opus" and "opus" not in acc: uopus_l += 1
        if TIER[t] == TIER[lab] and t != lab: lat += 1
        if ITEMS[q]["sensitive"] and t == "muse": priv += 1
        byc[lab][0] += 1; byc[lab][1] += ok; byc[lab][2] += okl
    # cost uses the strategy's own predictions over ALL items (cost doesn't depend on labels)
    for i in D:
        t, jv = P[i["id"]]; cost += session_cost(i, t)
        if jv: jc += R[run][jv][i["id"]].get("cost", 0) or 0
    return dict(n=len(ids), s=s, l=l, under=under, under_l=under_l, over=over, uopus=uopus, uopus_l=uopus_l, lat=lat, priv=priv,
                cost100=cost / N * 100, jev100=jc / N * 100, byc=byc, jcalls=sum(1 for q in P if P[q][1]))
M = {(n, r, ls): metrics(n, r, ls) for n in NAMES for r in ("run1", "run2") for ls in LS}
out = []; w = out.append
def pc(k, n): return f"{100*k/n:.0f}%" if n else "-"
def ci(k, n): lo, hi = wilson(k, n); return f"{100*lo:.0f}-{100*hi:.0f}%"
# ===== kappa
def kappa(a, b, labels, weights=None):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b); pe = sum(ca[l] / n * cb[l] / n for l in labels)
    return (po - pe) / (1 - pe) if pe < 1 else float("nan"), po
def wkappa(a, b, levels):  # linear weights on ordinal levels
    n = len(a); idx = {l: k for k, l in enumerate(levels)}; m = len(levels) - 1
    obs = sum(abs(idx[x] - idx[y]) / m for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    exp = sum(ca[x] / n * cb[y] / n * abs(idx[x] - idx[y]) / m for x in levels for y in levels)
    return 1 - obs / exp if exp else float("nan")
mine = [i["target"] for i in D]; km = [K[i["id"]]["label"] for i in D]
tier = lambda x: ["cheap", "kimi", "opus"][TIER[x]]
k4, po4 = kappa(mine, km, TARGETS); k3, po3 = kappa([tier(x) for x in mine], [tier(x) for x in km], ["cheap", "kimi", "opus"]); wk = wkappa([tier(x) for x in mine], [tier(x) for x in km], ["cheap", "kimi", "opus"])
overlap = sum((i["target"] in LS["kimi"][i["id"]][1]) or (K[i["id"]]["label"] in set(i["acceptable"])) for i in D)
w("## Second labeler and inter-annotator agreement\n")
w(f"Labelers: **mine** (rubric, hand-labelled; hash in `my_labels.sha256`, written before any strategy/Jev/Kimi output existed) and **Kimi K3.1 Pro** (blind: rubric + the item only). Claude Opus 5.5 labelled a subset of {len(O)} items.\n")
w("| measure | value |"); w("|---|---|")
w(f"| exact agreement mine vs Kimi (4 labels) | {sum(a==b for a,b in zip(mine,km))}/{N} = {po4:.0%} |")
w(f"| Cohen's kappa, 4 labels (muse/deepseek/kimi/opus) | **{k4:.2f}** |")
w(f"| Cohen's kappa, 3 tiers (cheap/kimi/opus) | {k3:.2f}  (agreement {po3:.0%}) |")
w(f"| linearly weighted kappa, 3 ordinal tiers | {wk:.2f} |")
w(f"| 'defensible overlap' (either label is in the other's acceptable set) | {overlap}/{N} |")
w(f"| label counts mine | {dict(Counter(mine))} |"); w(f"| label counts Kimi | {dict(Counter(km))} |")
w("\nDisagreement cross-tab (rows = mine, columns = Kimi):\n"); w("| mine \\ Kimi | muse | deepseek | kimi | opus |"); w("|---|---|---|---|---|")
for a in TARGETS: w(f"| {a} | " + " | ".join(str(sum(1 for x, y in zip(mine, km) if x == a and y == b)) for b in TARGETS) + " |")
ids_o = list(O)
w(f"\nOpus 5.5 on {len(ids_o)} items (the 9 mine-vs-Kimi disagreements + 3 spot checks, labelled blind): ")
dis = [q for q in ids_o if ITEMS[q]["target"] != K[q]["label"]]
sm = sum(O[q]["label"] == ITEMS[q]["target"] for q in dis); sk = sum(O[q]["label"] == K[q]["label"] for q in dis)
w(f"on the {len(dis)} disagreements Opus sided with me on {sm}, with Kimi on {sk}, with neither on {len(dis)-sm-sk}; on the {len(ids_o)-len(dis)} spot-checked agreed items Opus matched the agreed label on {sum(O[q]['label']==ITEMS[q]['target'] for q in ids_o if q not in dis)}.")
w("In every one of the 9 disagreements the other labeler's label is inside my own `acceptable` set, i.e. I had already marked those items borderline.\n")
w("| id | mine (acceptable) | Kimi | Opus |"); w("|---|---|---|---|")
for q in ids_o: w(f"| {q} | {ITEMS[q]['target']} ({'/'.join(ITEMS[q]['acceptable'])}) | {K[q]['label']} | {O[q]['label']} |")
# ===== headline tables
def table(run, labelset, names=NAMES):
    w(f"| strategy | strict acc [95% CI] | lenient acc [95% CI] | under | under (lenient) | over | unnec. opus | unnec. opus (lenient) | lateral | privacy miss | est. USD/100 sessions models + Jev | Jev calls |"); w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for n in names:
        m = M[(n, run, labelset)]
        w(f"| {n} | {m['s']}/{m['n']} ({pc(m['s'],m['n'])}) [{ci(m['s'],m['n'])}] | {m['l']}/{m['n']} ({pc(m['l'],m['n'])}) [{ci(m['l'],m['n'])}] | {m['under']} | {m['under_l']} | {m['over']} | {m['uopus']} | {m['uopus_l']} | {m['lat']} | {m['priv']} | ${m['cost100']:.2f} + ${m['jev100']:.3f} | {m['jcalls']} |")
for ls, desc in (("mine", "against MY labels (n=%d)" % len(LS["mine"])), ("kimi", "against the KIMI labels (n=%d)" % len(LS["kimi"])), ("agreed", "on the AGREED subset (items where mine = Kimi; n=%d)" % len(LS["agreed"]))):
    for run in ("run1", "run2"):
        w(f"\n## Headline {desc}, Jev {run}\n"); table(run, ls)
# reference rows (oracle / all-X) for cost context
w("\n## Cost references (same cost model; labels = mine)\n"); w("| reference | est. USD/100 sessions |"); w("|---|---|")
for nm, fn in REFS: w(f"| {nm} | ${sum(session_cost(i, fn(i, 'run1')[0]) for i in D)/N*100:.2f} |")
# ===== per class
w("\n## Per-class breakdown (run1, MY labels): strict recall within each true class, lenient overall\n")
w("| strategy | muse (n=%d) | deepseek (n=%d) | kimi (n=%d) | opus (n=%d) | first msg (n=%d) | follow-up (n=%d) | with skill (n=%d) | ctx>=60k (n=%d) |" % (
    *[sum(i['target'] == t for i in D) for t in TARGETS], sum(i['position'] == 'first' for i in D), sum(i['position'] == 'followup' for i in D), sum(bool(i['skill']) for i in D), sum(i['ctx_tokens'] >= 60000 for i in D)))
w("|---|---|---|---|---|---|---|---|---|")
def sub(name, pred_fn, run="run1"):
    P = PRED[(name, run)]; ids = [i["id"] for i in D if pred_fn(i)]
    return f"{sum(P[q][0]==ITEMS[q]['target'] for q in ids)}/{len(ids)}"
for n in NAMES:
    m = M[(n, "run1", "mine")]; byc = m["byc"]
    w(f"| {n} | " + " | ".join(f"{byc[t][1]}/{byc[t][0]}" for t in TARGETS) + " | " + " | ".join(sub(n, f) for f in (lambda i: i['position'] == 'first', lambda i: i['position'] == 'followup', lambda i: bool(i['skill']), lambda i: i['ctx_tokens'] >= 60000)) + " |")
# ===== McNemar
w("\n## Paired comparison: rules-only vs b4 (Jev 4-way, skills/tags override), McNemar exact test\n")
w("`b only` = items b4 gets right and rules-only gets wrong; `rules only` = the reverse. Two-sided exact binomial p on the discordant pairs.\n")
w("| label set | Jev run | criterion | both right | b4 only | rules only | both wrong | p |"); w("|---|---|---|---|---|---|---|---|")
RULES = "a rules-only (extended)"; B4 = "b4 Jev 4-way+ctx, skills/tags override"; C = "c hybrid (rules if confident, else Jev)"; B2 = "b2 Jev-only, 4-way+ctx, opus needs P>=.7"
def mcn(x, y, run, ls, crit):
    Lq = LS[ls]; bo = ro = bb = bw = 0
    for q in Lq:
        lab, acc = Lq[q]
        cx = (PRED[(x, run)][q][0] == lab) if crit == "strict" else (PRED[(x, run)][q][0] in acc)
        cy = (PRED[(y, run)][q][0] == lab) if crit == "strict" else (PRED[(y, run)][q][0] in acc)
        if cx and cy: bb += 1
        elif cy and not cx: bo += 1
        elif cx and not cy: ro += 1
        else: bw += 1
    return bb, bo, ro, bw, binom_two_sided(bo, ro)
for ls in ("mine", "kimi", "agreed"):
    for run in ("run1", "run2"):
        for crit in ("strict", "lenient"):
            bb, bo, ro, bw, p = mcn(RULES, B4, run, ls, crit); w(f"| {ls} | {run} | {crit} | {bb} | {bo} | {ro} | {bw} | {p:.3f} |")
w("\nOther pairs (MY labels, strict, run1): ")
for x, y in ((RULES, B2), (RULES, C), (B4, C), ("0 baseline (shipped rules, Jev off)", RULES), ("0b baseline + shipped Jev (3-way, 1st msg)", B4)):
    bb, bo, ro, bw, p = mcn(x, y, "run1", "mine", "strict"); w(f"- right only for `{y[:34]}` (X wrong): {bo};  right only for `{x[:34]}`: {ro};  p={p:.3f}")
# ===== Jev stats
w("\n## Jev latency, failures, spend, consistency\n")
w("| variant | calls | failures/timeouts (4 s) | p50 ms | p95 ms | max ms | sum cost |"); w("|---|---|---|---|---|---|---|")
tot = 0
for v in ["A_target_ctx", "B_target_msgonly", "C_legacy_kind", "D_generic_ctx"]:
    ms = []; f = 0; c = 0.0
    for run in R:
        for r in R[run][v].values(): ms.append(r["ms"]); f += (not r["ok"]); c += r.get("cost", 0) or 0
    ms.sort(); q = lambda p: ms[min(len(ms) - 1, int(p * len(ms)))]
    w(f"| {v} | {len(ms)} | {f} | {q(.5):.0f} | {q(.95):.0f} | {ms[-1]:.0f} | ${c:.5f} |"); tot += c
w(f"\nAll Jev calls: **${tot:.5f}**.\n")
w("| variant | same top label run1 vs run2 | max abs prob diff | flipped items |"); w("|---|---|---|---|")
for v in ["A_target_ctx", "B_target_msgonly", "C_legacy_kind", "D_generic_ctx"]:
    same = 0; mx = 0.0; flips = []
    for i in D:
        a, b = R["run1"][v][i["id"]], R["run2"][v][i["id"]]
        if a["ok"] and b["ok"]:
            same += a["choice"] == b["choice"]
            if a["choice"] != b["choice"]: flips.append(i["id"])
            for k in a["probs"]: mx = max(mx, abs(a["probs"][k] - b["probs"].get(k, 0)))
    w(f"| {v} | {same}/{N} | {mx:.3f} | {', '.join(flips) or 'none'} |")
# ===== confusion matrices (mine, run1) + errors
w("\n## Confusion matrices (run1, MY labels; rows = label, columns = predicted)\n")
for n in [RULES, B2, B4, C, "0 baseline (shipped rules, Jev off)", "0b baseline + shipped Jev (3-way, 1st msg)"]:
    w(f"**{n}**\n"); w("| label \\ pred | muse | deepseek | kimi | opus |"); w("|---|---|---|---|---|")
    for lab in TARGETS:
        c = Counter(PRED[(n, 'run1')][i['id']][0] for i in D if i['target'] == lab); w(f"| {lab} (n={sum(c.values())}) | " + " | ".join(str(c[t]) for t in TARGETS) + " |")
    w("")
w("## Misses against MY lenient labels (run1): id label->predicted\n")
for n in [RULES, B2, B4, C]:
    miss = [(q, ITEMS[q]['target'], PRED[(n, 'run1')][q][0]) for q in ITEMS if PRED[(n, 'run1')][q][0] not in ITEMS[q]['acceptable']]
    w(f"- **{n}** ({len(miss)}): " + ", ".join(f"{q} {a}->{b}" for q, a, b in miss))
w("\n## Per-item predictions (run1)\n")
cols = [("base", "0 baseline (shipped rules, Jev off)"), ("0b", "0b baseline + shipped Jev (3-way, 1st msg)"), ("rules", RULES), ("b", B2), ("b4", B4), ("hyb", C)]
w("| id | class | pos | ctx | skill | mine (acc.) | Kimi | " + " | ".join(c for c, _ in cols) + " |"); w("|---|---|---|---|---|---|---|" + "---|" * len(cols))
for i in D:
    q = i["id"]; cells = []
    for _, n in cols:
        t = PRED[(n, "run1")][q][0]; cells.append(t if t == i["target"] else (f"~{t}" if t in i["acceptable"] else f"**{t}**"))
    w(f"| {q} | {i['category']} | {i['position'][:1]} | {i['ctx_tokens']//1000}k | {i['skill'] or ''} | {i['target']}{('(' + '/'.join(a for a in i['acceptable'] if a != i['target']) + ')') if i['borderline'] else ''} | {K[q]['label']} | " + " | ".join(cells) + " |")
open("results_tables.md", "w").write("\n".join(out))
json.dump({f"{n}|{r}|{ls}": {k: v for k, v in m.items() if k != 'byc'} for (n, r, ls), m in M.items()}, open("metrics.json", "w"), indent=1)
print("written results_tables.md", len(out), "lines")
