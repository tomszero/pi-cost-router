"""Run Jev live on every dataset item for 3 prompt variants. Results cached in jev_runs.json.
usage: python3 run_jev.py <run_id>      (run it twice: run1, run2)"""
import json, sys, time, os
from jev_client import classify
D = json.load(open("dataset.json"))
CRIT = {
 "muse": "Small, local, low-risk work: typo, rename, small test, explain or locate code, run a command, simple flag or config, or a mechanical follow-up. A large session context does not matter when the message itself is mechanical.",
 "deepseek": "Mechanical, repetitive work that will need dozens of agent requests (bulk edits over dozens of files, 'do the remaining N the same way'), OR any task involving real customer data, production secrets or credentials.",
 "kimi": "Planning, design, architecture, specs, tickets; refactors or migrations across about 5+ files; debugging where the cause is not in the named file; reviewing a large diff; reasoning over a large session context (60k+ tokens).",
 "opus": "Genuinely hard and costly if wrong: intermittent concurrency, race or deadlock bugs; security or crypto audits; risky production data migrations; money or ledger correctness; or the agent is stuck after repeated failed attempts. Context size alone is not a reason.",
}
Q_TARGET = {"target": {"type": "choice", "instructions":
  "A developer sends this message to a coding agent. Pick the cheapest model that will very likely do the work correctly without a retry. Judge difficulty and risk, not message length.",
  "criteria": CRIT}}
Q_LEGACY = {"kind": {"type": "choice", "instructions":
  "A developer starts a coding-agent session with this first message. What kind of work does it ask for? Judge the difficulty and the thinking needed, not the length of the message.",
  "criteria": {
   "routine": "Trivial or normal change: small fix, rename, add a test, simple feature, explain or locate code, run a command",
   "planning": "Planning, design, architecture, writing a spec or tickets, comparing approaches, scoping a large piece of work",
   "hard": "Genuinely hard: subtle cross-cutting bug, concurrency, security-sensitive change, deep root-cause debugging, risky migration"}}}

def state_A(i):
    s = {"message": i["prompt"], "session_context_tokens": i["ctx_tokens"], "skill": i["skill"] or "none",
         "message_position": "first message of the session" if i["position"] == "first" else "follow-up in an ongoing session"}
    if i["session_summary"]: s["session_so_far"] = i["session_summary"]
    return s
CRIT_GENERIC = {
 "muse": "Easy and low-risk: a small, local change or question that a cheap model handles reliably.",
 "deepseek": "Easy work, but long and repetitive (many steps), or involving confidential or sensitive data.",
 "kimi": "Needs planning, or reasoning across many files or a large context, but a standard solution exists.",
 "opus": "Very hard or high-stakes: subtle, rare or risky problems where mistakes are costly, or repeated failed attempts.",
}
Q_GENERIC = {"target": dict(Q_TARGET["target"], criteria=CRIT_GENERIC)}
VARIANTS = {"A_target_ctx": (lambda i: state_A(i), Q_TARGET),
            "B_target_msgonly": (lambda i: {"message": i["prompt"]}, Q_TARGET),
            "C_legacy_kind": (lambda i: {"message": i["prompt"][:4000]}, Q_LEGACY),
            "D_generic_ctx": (lambda i: state_A(i), Q_GENERIC)}
run = sys.argv[1]
path = "jev_runs.json"
allr = json.load(open(path)) if os.path.exists(path) else {}
res = allr.setdefault(run, {})
spent = 0.0
only = sys.argv[2:] 
for vname, (mk, q) in VARIANTS.items():
    if only and vname not in only: continue
    res[vname] = {}
    for i in D:
        r = classify(mk(i), q, timeout_s=4.0)    # 4 s = the router's shipped timeout
        rec = {"ok": r["ok"], "ms": r["ms"]}
        if r["ok"]:
            u = r["out"].get("usage", {}); spent += u.get("cost", 0) or 0
            ans = list(r["out"]["answers"].values())[0]
            rec.update(choice=ans["choice"], probs=ans["probabilities"], conf=ans.get("confidence"), cost=u.get("cost", 0), in_tok=u.get("input_tokens"))
        else:
            rec.update(error=r["error"], detail=r.get("detail", ""))
        res[vname][i["id"]] = rec
    json.dump(allr, open(path, "w"), indent=1)
    print(run, vname, "done; running spend so far $%.6f" % spent, flush=True)
