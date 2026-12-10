import json, re, sys
from orc import chat
slots = json.load(open("slots.json"))
SYS = """You write realistic test messages that software developers type into a terminal coding agent (Claude Code / Pi style). Output ONLY a JSON array, no commentary.
For each slot object, produce {"id": <slot id>, "prompt": <the exact text the developer typed>, "session_so_far": <string or null>}.
Rules:
- Write like real people: vary length, tone and tidiness. Follow each slot's "style". Typos, lowercase and fragments are fine where the style says so. Not every message is a polished paragraph.
- Vary tech stacks (TypeScript/Node, Python/Django/FastAPI, Go, Rust, Java/Spring, Ruby/Rails, C#/.NET, Swift, Kotlin, PHP/Laravel) and domains (fintech, e-commerce, devtools, health, games, logistics, SaaS). Invent plausible file paths, function names, and error text. Do not reuse the same project twice.
- position "first": the first message of a session. position "followup": a mid-session message that clearly builds on earlier work (references 'that', 'the same', earlier findings...) and set session_so_far to one line (max 25 words) saying what has happened in the session so far; for "first" use null.
- If a slot has a skill: the developer typed /skill:<name> followed by text; write ONLY the text after the skill name (do not write the skill name). It may be short or empty-ish like a ticket number plus a sentence.
- Pasted logs/stack traces must be realistic (timestamps, frames, error classes). Use obviously fake secrets/values like sk_live_FAKE..., never real-looking keys.
- Do NOT mention models, routing, difficulty, or 'cheap/expensive'. Do not explain. Do not copy the slot's situation wording verbatim; write what a person would actually say.
- The message must stand alone as what was typed; no markdown headers."""
out = {}
B = [slots[i:i+25] for i in range(0, 100, 25)]
tot = 0
for bi, b in enumerate(B):
    spec = [{"id": s["id"], "position": s["position"], "skill": s["skill"], "style": s["style"], "situation": s["situation"]} for s in b]
    r = chat("deepseek/deepseek-v4.1-flash-1017", [{"role": "system", "content": SYS}, {"role": "user", "content": json.dumps(spec, indent=1)}],
             max_tokens=16000, temperature=0.9, reasoning={"enabled": False})
    if "error" in r: print("batch", bi, "ERROR", r); sys.exit(1)
    tot += r["cost"]
    m = re.search(r"\[.*\]", r["text"], re.S)
    arr = json.loads(m.group(0))
    for a in arr: out[a["id"]] = a
    print("batch", bi, "items", len(arr), "finish", r["finish"], "cost", r["cost"], flush=True)
json.dump(out, open("generated_raw.json", "w"), indent=1)
print("total gen cost", tot, "have", len(out), "missing", [s["id"] for s in slots if s["id"] not in out])
