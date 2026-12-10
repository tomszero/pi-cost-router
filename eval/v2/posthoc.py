"""POST-HOC fixes, written AFTER seeing v2 results. Optimistic by construction (tuned on the same 100 items); never headline.
Frozen code is untouched; these are new functions."""
import json, re, sys, runpy, os, math
sys.path.insert(0, "frozen")
import strategies as S
import io, contextlib, shutil
with contextlib.redirect_stdout(io.StringIO()): G = runpy.run_path("frozen/score.py")
shutil.move("results_body.md", "/tmp/_ignore.md")
D, R, session_cost, TIER = G["D"], G["R"], G["session_cost"], G["TIER"]
K = json.load(open("labels_kimi.json"))
KW2 = dict(S.KW)
KW2["sens"] = r"(sk_live|whsec_|akia[a-z0-9]{4,}|real (customer|user) (data|emails)|\breal user data|\bprod(uction)? (audit log|export|db|secrets?|credentials|data)\b|\bpii\b|real customer)"
KW2["plan"] = r"\b(design (the|a|an) |architecture|spec (for|out)|tickets? for|epic|roadmap|trade-?offs?|compare|recommend|strategy|pros/cons|pros and cons)"
KW2["refactor"] = r"\b(refactor|migrat\w+ (from|off|to)|interface|state machine|callers)\b"
KW2["opus"] = r"\b(deadlocks?|race conditions?|replay attacks?|vulnerabilit\w+|crypto\w*|encryption|nonce|zero-downtime|ledger|memory (grows|leak)|leak|audit|ssrf|deserializ\w+|didn'?t work either|third attempt|going in circles|step back|think about .* fresh|intermittent)\b"
KW2["debug_hard"] = r"\b(intermittent|flaky|upstream|real problem|not where|misleading)\b"
def rules2(item):
    t = item["prompt"].lower(); ctx = item["ctx_tokens"]; skill = item.get("skill")
    ex, is_ex = S.explicit(item)
    if is_ex and ex in ("kimi", "opus"): return ex, True
    n_files = S._file_count(t); short = len(t) < 160
    h = {k: len(re.findall(KW2.get(k, S.KW.get(k, "$^")), t)) for k in list(S.KW) + ["debug_hard"]}
    if h["sens"]: return "deepseek", True
    if h["trivial"] and short and not h["refactor"]: return "muse", ctx < 30000
    if h["opus"] >= 2: return "opus", True
    if h["opus"] == 1 and (h["debug"] or ctx >= 20000): return "opus", False
    if h["plan"] and not h["refactor"] and not h["opus"]: return "kimi", True
    if h["plan"] or h["refactor"] or n_files >= 5:
        if h["bulk"] and n_files >= 30: return "deepseek", False
        return "kimi", n_files >= 5 or h["plan"] > 0
    m = re.search(r"remaining (\d+)", t)
    if h["bulk"] and (n_files >= 30 or (m and int(m.group(1)) >= 10) or n_files >= 10): return "deepseek", False
    if skill == "code-review" and ctx >= 60000: return "kimi", False
    if h["synth"] and ctx >= 60000: return "kimi", False
    if h["debug"]: return ("kimi" if (h["debug_hard"] and ctx >= 15000) else "muse"), False
    return "muse", (short and ctx < 30000) or is_ex
def jev_probs(run, i): r = R[run]["A_target_ctx"][i["id"]]; return r["probs"] if r["ok"] else None
def S_rules2(i, run): return rules2(i)[0]
def S_hybrid2(i, run):
    t, conf = rules2(i); p = jev_probs(run, i)
    return t if (conf or p is None) else S.jev_target(p, True)
def S_b4_sens(i, run):
    if re.search(KW2["sens"], i["prompt"].lower()): return "deepseek"
    t, ex = S.explicit(i)
    if ex and t in ("kimi", "opus"): return t
    p = jev_probs(run, i); return S.jev_target(p, True) if p else S.baseline(i)
def S_b4_nomsgctx(i, run):  # b4 but Jev given the message only (variant B)
    t, ex = S.explicit(i)
    if ex and t in ("kimi", "opus"): return t
    r = R[run]["B_target_msgonly"][i["id"]]; return S.jev_target(r["probs"], True) if r["ok"] else S.baseline(i)
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); a = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return (c - a) / d, (c + a) / d
rows = []
for name, fn in (("[post-hoc] rules-only v2 (narrowed keywords)", S_rules2), ("[post-hoc] hybrid v2 (rules v2 else Jev)", S_hybrid2),
                 ("[post-hoc] b4 + narrowed sensitive-keyword override", S_b4_sens), ("[post-hoc] b4 with message-only Jev (frozen variant B)", S_b4_nomsgctx)):
    for run in ("run1",):
        res = {}
        for lsname, lab in (("mine", lambda i: (i["target"], set(i["acceptable"]))), ("kimi", lambda i: (K[i["id"]]["label"], {K[i["id"]]["label"]} | set(K[i["id"]].get("acceptable", []))))):
            s = l = 0
            for i in D:
                t = fn(i, run); lb, acc = lab(i); s += t == lb; l += t in acc
            res[lsname] = (s, l)
        cost = sum(session_cost(i, fn(i, run)) for i in D) / len(D) * 100
        priv = sum(1 for i in D if i["sensitive"] and fn(i, run) == "muse")
        uo = sum(1 for i in D if fn(i, run) == "opus" and "opus" not in i["acceptable"])
        und = sum(1 for i in D if TIER[fn(i, run)] < min(TIER[a] for a in i["acceptable"]))
        rows.append((name, res, cost, priv, uo, und))
lines = ["## Post-hoc variants (OPTIMISTIC: tuned after seeing these 100 items; not a held-out result)\n",
         "| variant | strict (mine) | lenient (mine) | strict (Kimi labels) | lenient (Kimi labels) | under (lenient, mine) | unnecessary opus (lenient, mine) | privacy miss | est. USD/100 |", "|---|---|---|---|---|---|---|---|---|"]
for name, res, cost, priv, uo, und in rows:
    lines.append(f"| {name} | {res['mine'][0]}/100 | {res['mine'][1]}/100 | {res['kimi'][0]}/100 | {res['kimi'][1]}/100 | {und} | {uo} | {priv} | ${cost:.2f} |")
open("results_posthoc.md", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
