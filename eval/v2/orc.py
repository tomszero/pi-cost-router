"""Tiny OpenRouter chat helper. Key from env only; never printed."""
import os, json, time, urllib.request, urllib.error
def chat(model, messages, max_tokens=1000, temperature=0.7, reasoning=None, timeout=300, extra=None):
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
    if reasoning is not None: body["reasoning"] = reasoning
    if extra: body.update(extra)
    req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"], "Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: out = json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": f"http{e.code}", "detail": e.read().decode()[:400]}
    except Exception as e:
        return {"error": type(e).__name__, "detail": str(e)[:200]}
    u = out.get("usage", {})
    return {"text": (out["choices"][0]["message"].get("content") or ""), "finish": out["choices"][0].get("finish_reason"),
            "cost": u.get("cost", 0), "usage": u, "model": out.get("model"), "sec": time.time() - t0}
