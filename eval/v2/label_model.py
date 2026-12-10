"""Blind second labeler. Sees ONLY the rubric (labeling sections) + the item's message/context/skill/position/summary.
Never sees strategy outputs, my labels, or the router rules. usage: python3 label_model.py <model> <outfile> [ids-file]"""
import json, re, sys
from orc import chat
model, outfile = sys.argv[1], sys.argv[2]
ids = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
rub = open("frozen/rubric.md").read()
rub = rub.split("## Error accounting")[0]          # drop the scoring section; keep the definitions and tie rules
rub = rub.split("\n", 1)[1]
SYS = ("You are labeling coding-agent requests for a model router. Use ONLY the rubric below.\n\n" + rub +
 "\n\nTask: for the request the user shows you, output ONLY a JSON object {\"label\": \"muse|deepseek|kimi|opus\", \"acceptable\": [other labels that would also be defensible, may be empty], \"reason\": \"one short sentence\"}. "
 "The tools available to the agent are a normal coding harness. The label is the cheapest model that would very likely do the job correctly without a retry.")
REASON = {"enabled": False}
D = json.load(open("dataset.json"))
out = json.load(open(outfile)) if len(sys.argv) > 4 else {}
tot = 0.0
for d in D:
    if ids and d["id"] not in ids: continue
    import os
    if tot > float(os.environ.get("MAX_COST", 1e9)): print("budget stop before", d["id"]); break
    u = (f"Position: {'first message of a session' if d['position']=='first' else 'mid-session follow-up'}\nSession context so far: {d['ctx_tokens']} tokens\n"
         f"Skill invoked: {d['skill'] or 'none'}\n" + (f"Session so far: {d['session_summary']}\n" if d['session_summary'] else "") +
         "Message typed by the developer:\n<<<\n" + d["prompt"] + "\n>>>")
    import time
    for attempt in range(8):
        r = chat(model, [{"role": "system", "content": SYS}, {"role": "user", "content": u}], max_tokens=(2500 if "opus" in model else 700), temperature=0, reasoning=(None if "opus" in model else REASON), **({"extra": {"reasoning": {"effort": "low"}}} if "opus" in model else {}))
        if r.get("error") in ("http429", "http503", "http502", "TimeoutError"): time.sleep(3 * (attempt + 1)); continue
        break
    if "error" in r: out[d["id"]] = {"error": r["error"], "detail": r["detail"]}; print(d["id"], "ERR", r["error"]); continue
    tot += r["cost"]
    m = re.search(r"\{.*\}", r["text"], re.S)
    try: j = json.loads(m.group(0))
    except Exception: out[d["id"]] = {"error": "parse", "raw": r["text"][:300], "cost": r["cost"]}; continue
    out[d["id"]] = {"label": j.get("label"), "acceptable": j.get("acceptable", []), "reason": j.get("reason", ""), "cost": r["cost"],
                    "out_tokens": r["usage"].get("completion_tokens")}
    json.dump(out, open(outfile, "w"), indent=1)
print(model, "items", len(out), "cost $%.5f" % tot)
