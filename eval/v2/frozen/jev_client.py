"""Minimal System One client for OpenRouter (same wire format Pi's classify() uses: POST /api/v1/systemone).
The API key is read from the env and never printed or logged."""
import os, json, time, urllib.request, urllib.error
URL = "https://openrouter.ai/api/v1/systemone"
MODEL = "typesafe/jev-1.14"

def classify(state, questions, timeout_s=4.0):
    body = json.dumps({"model": MODEL, "state": state, "questions": questions}).encode()
    req = urllib.request.Request(URL, data=body, method="POST", headers={
        "Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"], "Content-Type": "application/json"})
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as r:
            out = json.loads(r.read())
        ms = (time.perf_counter() - t0) * 1000
        return {"ok": True, "ms": ms, "out": out}
    except Exception as e:  # timeouts, HTTP errors, bad JSON
        ms = (time.perf_counter() - t0) * 1000
        kind = "timeout" if "timed out" in str(e).lower() else type(e).__name__
        detail = ""
        if isinstance(e, urllib.error.HTTPError):
            try: detail = e.read().decode()[:200]
            except Exception: pass
            kind = f"http{e.code}"
        return {"ok": False, "ms": ms, "error": kind, "detail": detail}
