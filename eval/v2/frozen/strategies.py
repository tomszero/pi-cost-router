"""Routing strategies under evaluation. Pure functions of an item (dict from dataset.json) so they run offline.
Targets: muse | deepseek | kimi | opus.   Tier: muse=deepseek=0 < kimi=1 < opus=2."""
import re

TIER = {"muse": 0, "deepseek": 0, "kimi": 1, "opus": 2}
TARGETS = ["muse", "deepseek", "kimi", "opus"]

# ----- (0) current router, exactly the shipped rules (explicit skills/tags only), Jev OFF
PLAN_SKILLS = {"grill-with-docs", "grill-me", "grilling", "to-spec", "to-tickets", "wayfinder", "domain-modeling", "codebase-design"}
ESCALATE_SKILLS = {"improve-codebase-architecture"}

def explicit(item):
    """Returns (target, True) when a skill/tag decides (shipped rule), else (muse, False)."""
    s = item.get("skill")
    t = item["prompt"].lower()
    if re.search(r"(^|\s)#opus\b", t): return "opus", True
    if s in ESCALATE_SKILLS: return "opus", True
    if re.search(r"(^|\s)#(plan|kimi)\b", t) or s in PLAN_SKILLS: return "kimi", True
    if s is not None: return "muse", True   # any other skill = explicit cheap executor
    return "muse", False

def baseline(item):
    return explicit(item)[0]

# ----- (0b) current router WITH its shipped Jev first-message classifier (routine/planning/hard, message only)
def baseline_with_legacy_jev(item, jev_kind_probs):
    t, expl = explicit(item)
    if expl or item["position"] != "first" or jev_kind_probs is None:
        return t
    p = jev_kind_probs
    if p.get("hard", 0) >= 0.7: return "opus"
    if p.get("planning", 0) >= 0.5 or p.get("hard", 0) >= 0.5: return "kimi"
    return "muse"

# ----- (a) rules-only: shipped rules + context thresholds + keyword/file-count task-type heuristics
KW = {
 "trivial": r"\b(typo|rename|bump|docstring|\.gitignore|explain (it )?in (one|two) sentences?|what does|where is|run the tests|same change|same way as before)\b",
 "sens": r"\b(customers?|prod(uction)? (config|secrets?|credentials|data|db)|api[_ ]?key|secret|password|pii|sk_live|whsec_|real (emails|phone))",
 "opus": r"\b(deadlock|race conditions?|replay attacks?|vulnerabilit\w+|crypto\w*|encryption|nonce|zero-downtime|ledger|memory (grows|leak)|leak|audit|didn'?t work either|third attempt|still broken|intermittent)\b",
 "plan": r"\b(design|architecture|spec|tickets?|epic|roadmap|compare|trade-?offs?|recommend|strategy|plan)\b",
 "refactor": r"\b(refactor|migrate|migration|extract|interface|state machine|callers|across)\b",
 "debug": r"\b(fails?|failing|flaky|crash\w*|bug|error|keyerror|re-?renders?|doubled|find (out )?(the )?(cause|why|where)|slow)\b",
 "bulk": r"\b(every|each of|remaining \d+|replace every|all (the )?\.?\w+ files)\b",
 "synth": r"\b(explain how|given everything|review this|flows? from|note anything)\b",
}
def _hits(k, t): return len(re.findall(KW[k], t))
def _file_count(t):
    paths = set(re.findall(r"\b[\w./-]+\.(?:ts|tsx|js|py|go|rs|md|json|sql|txt)\b", t))
    nums = [int(n) for n in re.findall(r"(\d[\d,]*)\s+(?:test )?(?:files|call sites|endpoints|callers|tables|services)\b", t.replace(",", ""))]
    return max([len(paths)] + nums)

def rules(item):
    """Returns (target, confident: bool, why)."""
    t = item["prompt"].lower(); ctx = item["ctx_tokens"]; skill = item.get("skill")
    ex, is_ex = explicit(item)
    if is_ex and ex in ("kimi", "opus"): return ex, True, "explicit skill/tag"
    n_files = _file_count(t); short = len(t) < 160
    h = {k: _hits(k, t) for k in KW}
    # privacy first: sensitive content must not go to the free slug
    if h["sens"]: return "deepseek", True, "sensitive content"
    # strong trivial wins over scary keywords (typo in SECURITY.md)
    if h["trivial"] and short and not h["refactor"]: return "muse", ctx < 30000, "trivial keyword"
    # opus: domain danger words, needs corroboration (2 hits, or 1 + non-trivial context)
    if h["opus"] >= 2: return "opus", True, "opus keywords x2"
    if h["opus"] == 1 and (h["debug"] or h["refactor"] or ctx >= 20000): return "opus", False, "opus keyword x1"
    if h["plan"] and not h["refactor"] and not h["opus"]: return "kimi", True, "planning keyword"
    if h["plan"] or h["refactor"] or n_files >= 5:
        # refactors / migrations / multi-file
        if h["bulk"] and n_files >= 30: return "deepseek", False, "bulk mechanical"
        return "kimi", n_files >= 5 or h["plan"] > 0, "refactor / multi-file"
    if h["bulk"] and (n_files >= 30 or re.search(r"remaining (\d+)", t) and int(re.search(r"remaining (\d+)", t).group(1)) >= 10):
        return "deepseek", False, "bulk mechanical"
    if h["bulk"] and n_files >= 10: return "deepseek", False, "bulk mechanical"
    if skill == "code-review" and ctx >= 60000: return "kimi", False, "code-review at big context"
    if h["synth"] and ctx >= 60000: return "kimi", False, "synthesis at big context"
    if h["debug"]: return ("kimi" if ctx >= 30000 else "muse"), False, "debugging (low confidence)"
    # fallthrough: default executor. Only confident when the situation is clearly small.
    return "muse", (short and ctx < 30000) or is_ex, "default"

def rules_only(item): return rules(item)[0]

# ----- (c) hybrid: rules when confident, Jev only for the ambiguous remainder
def jev_target(probs, guard=True, thr=0.7):
    """argmax of Jev's 4-way answer; guard = opus only when P(opus)>=thr, else kimi."""
    best = max(probs, key=probs.get)
    if guard and best == "opus" and probs.get("opus", 0) < thr: return "kimi"
    return best

def hybrid(item, probs):
    t, conf, _ = rules(item)
    if conf or probs is None: return t, False
    return jev_target(probs), True   # (target, jev_used)
