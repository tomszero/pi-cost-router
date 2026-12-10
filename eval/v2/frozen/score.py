import json, statistics as st, sys
from collections import Counter, defaultdict
from strategies import *
D = json.load(open("dataset.json")); R = json.load(open("jev_runs.json")); P = json.load(open("prices-snapshot.json"))
def pr(m, k): return float(P[m]["pricing"].get(k, 0))
MODEL = {"muse": "meta/muse-ember-1.1:free", "deepseek": "deepseek/deepseek-v4.1-flash-1017", "kimi": "moonshotai/kimi-k3.1-pro", "opus": "anthropic/claude-opus-5.5"}

def session_cost(item, target):
    """USD for one session on `target`. First request writes the cache at the prompt price (Opus: cache-write price),
    the other requests read it at the cache-read price. Context is held constant (understates growth). Output tokens
    include reasoning. Muse is free."""
    m = MODEL[target]; C, N, O = item["ctx_tokens"], item["est_requests"], item["est_out_tokens"]
    write = pr(m, "input_cache_write") or pr(m, "prompt"); read = pr(m, "input_cache_read") or pr(m, "prompt")
    return C * write + (N - 1) * C * read + N * 400 * pr(m, "prompt") + O * pr(m, "completion")  # +400 fresh input tokens per request

def probs_of(run, variant, i):
    r = R[run][variant][i["id"]]
    return r["probs"] if r["ok"] else None

def jev_cost(run, variant, i): return R[run][variant][i["id"]].get("cost", 0) or 0

# ---------- strategy table: name -> fn(item, run) -> (target, jev_calls_used_variant or None)
def S_baseline(i, run): return baseline(i), None
def S_base_jev(i, run):
    p = probs_of(run, "C_legacy_kind", i)
    used = (not explicit(i)[1]) and i["position"] == "first"
    return baseline_with_legacy_jev(i, p), ("C_legacy_kind" if used else None)
def S_rules(i, run): return rules_only(i), None
def mk_jev_only(variant, guard, override=False):
    def f(i, run):
        if override:
            t, ex = explicit(i)
            if ex and t in ("kimi", "opus"): return t, None
        p = probs_of(run, variant, i)
        return (jev_target(p, guard) if p else baseline(i)), variant
    return f
def S_hybrid(i, run):
    p = probs_of(run, "A_target_ctx", i)
    t, used = hybrid(i, p)
    return t, ("A_target_ctx" if (used or (not rules(i)[1])) else None)
def S_base_jev_kimi(i, run):
    t, ex = explicit(i)
    p = probs_of(run, "C_legacy_kind", i)
    used = (not ex) and i["position"] == "first"
    if ex or not used or p is None: return t, ("C_legacy_kind" if used else None)
    return ("kimi" if (p.get("hard", 0) >= 0.5 or p.get("planning", 0) >= 0.5) else "muse"), "C_legacy_kind"
STRATS = [("0 baseline (shipped rules, Jev off)", S_baseline),
          ("0b baseline + shipped Jev (3-way, 1st msg)", S_base_jev),
          ("0c baseline + shipped Jev with hardTarget=kimi", S_base_jev_kimi),
          ("a rules-only (extended)", S_rules),
          ("b1 Jev-only, 4-way+ctx, raw argmax", mk_jev_only("A_target_ctx", False)),
          ("b2 Jev-only, 4-way+ctx, opus needs P>=.7", mk_jev_only("A_target_ctx", True)),
          ("b3 Jev-only, msg only (no ctx), guarded", mk_jev_only("B_target_msgonly", True)),
          ("b4 Jev 4-way+ctx, skills/tags override", mk_jev_only("A_target_ctx", True, override=True)),
          ("b5 Jev-only, GENERIC criteria (ablation), guarded", mk_jev_only("D_generic_ctx", True)),
          ("b6 Jev GENERIC criteria, skills/tags override", mk_jev_only("D_generic_ctx", True, override=True)),
          ("c hybrid (rules if confident, else Jev)", S_hybrid)]
REFS = [("ref all-muse", lambda i, r: ("muse", None)), ("ref all-kimi", lambda i, r: ("kimi", None)),
        ("ref all-opus", lambda i, r: ("opus", None)), ("ref oracle (labels)", lambda i, r: (i["target"], None))]

def evaluate(fn, run):
    n = len(D); strict = lenient = under = over = under_len = unnec_opus = lateral = priv = 0
    cost = 0.0; jev_calls = 0; jev_cost_sum = 0.0; conf = defaultdict(Counter); miss = []
    for i in D:
        t, jv = fn(i, run); lab = i["target"]
        conf[lab][t] += 1
        ok = t == lab; ok_l = t in i["acceptable"]
        strict += ok; lenient += ok_l
        if TIER[t] < TIER[lab]: under += 1
        if TIER[t] > TIER[lab]: over += 1
        if TIER[t] < min(TIER[a] for a in i["acceptable"]): under_len += 1
        if t == "opus" and lab != "opus": unnec_opus += 1
        if TIER[t] == TIER[lab] and t != lab: lateral += 1
        if lab == "deepseek" and i["category"] == "sensitive" and t == "muse": priv += 1
        cost += session_cost(i, t)
        if jv: jev_calls += 1; jev_cost_sum += jev_cost(run, jv, i)
        if not ok_l: miss.append((i["id"], lab, t))
    return dict(n=n, strict=strict, lenient=lenient, under=under, under_len=under_len, over=over, unnec_opus=unnec_opus, lateral=lateral,
                privacy_miss=priv, model_cost_100=cost / n * 100, jev_cost_100=jev_cost_sum / n * 100, jev_calls=jev_calls, conf=conf, miss=miss)

def pct(x): return f"{100*x/len(D):.0f}%"
def table(run):
    rows = []
    for name, fn in STRATS + REFS:
        e = evaluate(fn, run); rows.append((name, e))
    return rows

lines = []
w = lines.append
# ---- latency / failures
w("## Jev latency, failures, spend\n")
w("| variant | calls | failures/timeouts (4 s) | p50 ms | p95 ms | max ms | sum cost |"); w("|---|---|---|---|---|---|---|")
tot = 0.0
for v in ["A_target_ctx", "B_target_msgonly", "C_legacy_kind", "D_generic_ctx"]:
    ms = []; fails = 0; cost = 0.0; calls = 0
    for run in R:
        for r in R[run][v].values():
            calls += 1; ms.append(r["ms"]); fails += (not r["ok"]); cost += r.get("cost", 0) or 0
    ms.sort(); q = lambda p: ms[min(len(ms) - 1, int(p * len(ms)))]
    w(f"| {v} | {calls} | {fails} | {q(.5):.0f} | {q(.95):.0f} | {ms[-1]:.0f} | ${cost:.5f} |"); tot += cost
w(f"\nSum of per-call costs reported by OpenRouter for all Jev calls: **${tot:.5f}** ({sum(len(R[r][v]) for r in R for v in R[r])} calls).\n")
# ---- consistency
w("## Jev run-to-run consistency (run1 vs run2)\n")
w("| variant | same top label | max abs prob diff | flipped items |"); w("|---|---|---|---|")
for v in ["A_target_ctx", "B_target_msgonly", "C_legacy_kind", "D_generic_ctx"]:
    same = 0; mx = 0.0; flips = []
    for i in D:
        a, b = R["run1"][v][i["id"]], R["run2"][v][i["id"]]
        if a["ok"] and b["ok"]:
            same += a["choice"] == b["choice"]
            if a["choice"] != b["choice"]: flips.append(i["id"])
            for k in a["probs"]: mx = max(mx, abs(a["probs"][k] - b["probs"].get(k, 0)))
    w(f"| {v} | {same}/{len(D)} | {mx:.3f} | {', '.join(flips) or 'none'} |")
# ---- headline per run
for run in ("run1", "run2"):
    w(f"\n## Headline results ({run}; n={len(D)}; model cost = estimate, Jev cost measured)\n")
    w("| strategy | strict acc | lenient acc | under-routed (strict) | under (lenient) | over-routed | unnecessary opus | lateral muse↔ds | privacy miss | est. USD / 100 sessions (models + Jev) | Jev calls |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for name, e in table(run):
        w(f"| {name} | {e['strict']}/{e['n']} ({pct(e['strict'])}) | {e['lenient']}/{e['n']} ({pct(e['lenient'])}) | {e['under']} | {e['under_len']} | {e['over']} | {e['unnec_opus']} | {e['lateral']} | {e['privacy_miss']} | ${e['model_cost_100']:.2f} + ${e['jev_cost_100']:.3f} | {e['jev_calls']} |")
import math
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); a = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - a) / d, (c + a) / d
w("\n## 95%% Wilson intervals on strict accuracy (run1, n=%d)\n" % len(D))
w("| strategy | strict acc | 95% CI |"); w("|---|---|---|")
for name, fn in STRATS:
    e = evaluate(fn, "run1"); lo, hi = wilson(e["strict"], e["n"]); w(f"| {name} | {100*e['strict']/e['n']:.0f}% | {100*lo:.0f}–{100*hi:.0f}% |")
# ---- confusion matrices (run1)
w("\n## Confusion matrices (run1; rows = label, columns = predicted)\n")
for name, fn in STRATS:
    e = evaluate(fn, "run1")
    w(f"**{name}**\n"); w("| label \\ pred | muse | deepseek | kimi | opus |"); w("|---|---|---|---|---|")
    for lab in TARGETS:
        c = e["conf"][lab]; w(f"| {lab} (n={sum(c.values())}) | " + " | ".join(str(c[t]) for t in TARGETS) + " |")
    w("")
# ---- misses lists (lenient)
w("## Items missed even leniently (run1): id, label -> predicted\n")
for name, fn in STRATS:
    e = evaluate(fn, "run1"); w(f"- **{name}**: " + ", ".join(f"{a} {b}→{c}" for a, b, c in e["miss"]))
# ---- context subset
w("\n## Subset: session context >= 60k tokens (n=%d), strict / lenient accuracy (run1)\n" % sum(i['ctx_tokens'] >= 60000 for i in D))
big = [i for i in D if i["ctx_tokens"] >= 60000]
w("| strategy | strict | lenient | under (strict) | over (strict) |"); w("|---|---|---|---|---|")
for name, fn in STRATS:
    s = l = u = o = 0
    for i in big:
        t, _ = fn(i, "run1"); s += t == i["target"]; l += t in i["acceptable"]; u += TIER[t] < TIER[i["target"]]; o += TIER[t] > TIER[i["target"]]
    w(f"| {name} | {s}/{len(big)} | {l}/{len(big)} | {u} | {o} |")
def fmt(r): return f"{r['choice']} ({r['probs'][r['choice']]:.2f})" if r["ok"] else "TIMEOUT"
# ---- per-item table
w("\n## Per-item predictions (run1)\n")
names = ["base", "base+jev", "rules", "b2", "b3", "b4", "b5", "hybrid"]
fns = [S_baseline, S_base_jev, S_rules, mk_jev_only("A_target_ctx", True), mk_jev_only("B_target_msgonly", True), mk_jev_only("A_target_ctx", True, True), mk_jev_only("D_generic_ctx", True), S_hybrid]
w("| id | category | ctx | skill | label (acceptable) | " + " | ".join(names) + " | Jev A top (P) | Jev D top (P) |"); w("|---|---|---|---|---|" + "---|" * (len(names) + 2))
for i in D:
    cells = []
    for f in fns:
        t, _ = f(i, "run1"); cells.append(t if t == i["target"] else (f"~{t}" if t in i["acceptable"] else f"**{t}**"))
    a = R["run1"]["A_target_ctx"][i["id"]]
    a = R["run1"]["A_target_ctx"][i["id"]]; d = R["run1"]["D_generic_ctx"][i["id"]]
    w(f"| {i['id']} | {i['category']} | {i['ctx_tokens']//1000}k | {i['skill'] or ''} | {i['target']}{'/' + '/'.join(x for x in i['acceptable'] if x != i['target']) if i['borderline'] else ''} | " + " | ".join(cells) + f" | {fmt(a)} | {fmt(d)} |")
w("\n## Where the estimated model money goes (oracle labels)\n")
grp = defaultdict(float)
for i in D: grp[i["target"]] += session_cost(i, i["target"])
tot_o = sum(grp.values())
w("| label group | n | est. USD / 100 sessions of this mix | share |"); w("|---|---|---|---|")
for k in TARGETS: w(f"| {k} | {sum(i['target']==k for i in D)} | ${grp[k]/len(D)*100:.2f} | {100*grp[k]/tot_o:.0f}% |")
open("results_body.md", "w").write("\n".join(lines))
print("\n".join(lines))
