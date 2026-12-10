import json, random
random.seed(20261210)
STY = ["terse, all lowercase, maybe one typo", "one short sentence", "polite and fairly detailed (3-4 sentences)", "casual with slang/abbreviations (u, pls, w/)",
       "starts with a pasted error log or stack trace (5-12 realistic lines, inside the message) followed by a short ask", "multi-paragraph with team/background context", "slightly vague, assumes the agent knows the repo", "imperative, specific file names"]
# (key, count, position, ctx choices, skills choices (None=no skill), situation)
T = [
 ("trivial_edit", 8, "first", [2000,3000,6000,12000], [None], "a trivial one-file edit: rename something, fix a typo, change a constant/copy/label, tweak a log message"),
 ("small_fix", 8, "first", [3000,8000,15000,30000], [None], "a small bug fix or small feature in one or two files where the developer names or clearly implies the location"),
 ("simple_test", 6, "first", [3000,8000,20000], [None], "write or fix a simple unit test for a specific function"),
 ("explain_locate", 7, "first", [2000,6000,25000,60000], [None], "a read-only question: explain what some code does, or find where something is implemented"),
 ("run_command", 5, "first", [2000,5000,12000], [None], "run a build/lint/format/git/test command and report or fix the trivial result"),
 ("config_ci", 5, "first", [3000,8000,20000], [None], "a config / CI / dependency / Dockerfile tweak"),
 ("mech_followup", 10, "followup", [20000,40000,70000,120000,180000], [None], "a short mid-session follow-up that is mechanical: 'now do the same for X', 'run the tests again', 'ok commit that', 'update the changelog', 'also bump the version' (give a one-line session_so_far)"),
 ("vague_simple", 5, "first", [3000,8000,15000], [None], "a vague short ask with a small pasted error whose cause is obvious (missing import, typo'd env var, wrong port, forgot to run migration)"),
 ("skill_routine", 6, "first", [3000,8000,20000,40000], ["implement","implement","tdd","tdd","triage","research"], "arguments to a skill invocation for a routine, bounded task (the skill name is added separately; write only what the developer typed after it, e.g. a ticket number plus a sentence)"),
 ("bulk_mechanical", 4, "first", [4000,15000,30000,60000], [None], "a mechanical change repeated across dozens of files or call sites (codemod-like), say roughly how many"),
 ("sensitive_data", 4, "first", [3000,6000,12000], [None], "the developer pastes or points at REAL customer data or production secrets/credentials (use obviously fake placeholder values) and asks for a bounded task like anonymizing, debugging a webhook, or rotating a key"),
 ("planning_noskill", 3, "first", [2000,6000,15000], [None], "planning / design / architecture / comparing approaches / scoping a big piece of work, no skill"),
 ("planning_skill", 3, "first", [2000,8000,20000], ["to-spec","to-tickets","grill-me","grill-with-docs","wayfinder","domain-modeling","codebase-design"], "arguments to a planning skill invocation (the skill name is added separately; write only what the developer typed after it)"),
 ("multifile_refactor", 6, "first", [15000,30000,50000,80000], [None], "a refactor, API migration or rename touching 5 or more files across modules, with the number of files or modules stated or implied"),
 ("nonlocal_debug", 5, "first", [15000,30000,50000], [None], "debugging where the visible error points to the wrong place; includes a pasted stack trace or failing test output, cause is somewhere else in the codebase"),
 ("big_review", 3, "first", [60000,90000,120000], ["code-review"], "arguments to a code-review skill for a large PR/diff (say how many lines/files)"),
 ("synthesis_followup", 3, "followup", [100000,150000,200000], [None], "a mid-session follow-up asking the agent to synthesize everything learned so far into a decision, a design, or an explanation of a flow across services (give a one-line session_so_far)"),
 ("multifile_feature", 2, "first", [10000,25000,40000], [None], "a standard but multi-file feature with security or data-integrity flavour (login with OAuth, role-based permissions, file upload with limits, payments webhook)"),
 ("opus_concurrency", 2, "first", [30000,50000,80000], [None], "an intermittent concurrency / race / deadlock / flaky-under-load bug in production-like code; developer may mention what they already tried"),
 ("opus_security", 2, "first", [10000,25000,50000], [None], "a security-sensitive audit or design question: auth/session/token handling, custom crypto, SSRF/deserialization risk in a real feature"),
 ("opus_data_money", 1, "first", [20000,40000,70000], [None], "a risky production data operation or money-correctness issue (large live migration, ledger/billing totals that drift)"),
 ("opus_stuck", 1, "followup", [120000,200000], [None], "a mid-session follow-up where earlier fix attempts failed repeatedly and the developer asks for fresh thinking (give a one-line session_so_far)"),
 ("opus_skill", 1, "first", [60000,90000], ["improve-codebase-architecture"], "arguments for the improve-codebase-architecture skill (a short ask about finding the architecture improvements worth doing)"),
]
P_FOLLOW = {"small_fix":.5,"simple_test":.5,"explain_locate":.4,"run_command":.4,"config_ci":.2,"vague_simple":.6,"nonlocal_debug":.4,"multifile_refactor":.3,
  "planning_noskill":.3,"multifile_feature":.3,"opus_concurrency":.5,"opus_security":.2,"bulk_mechanical":.25,"trivial_edit":.25}
P_SKILL = {"small_fix":(.35,["implement","diagnosing-bugs"]),"simple_test":(.5,["tdd"]),"explain_locate":(.2,["research"]),"nonlocal_debug":(.4,["diagnosing-bugs"]),
  "multifile_refactor":(.2,["implement"]),"config_ci":(.2,["implement"]),"multifile_feature":(.4,["implement","to-tickets"]),"vague_simple":(.2,["triage","diagnosing-bugs"]),
  "opus_concurrency":(.3,["diagnosing-bugs"]),"opus_security":(.2,["code-review"])}
FOLLOW_CTX=[20000,40000,70000,100000,140000,180000]
slots=[]; n=0
for key,cnt,pos,ctxs,skills,sit in T:
    for _ in range(cnt):
        n+=1; p=pos; c=random.choice(ctxs); sk=random.choice(skills)
        if p=="first" and random.random()<P_FOLLOW.get(key,0): p="followup"; c=random.choice(FOLLOW_CTX)
        if sk is None and key in P_SKILL and random.random()<P_SKILL[key][0]: sk=random.choice(P_SKILL[key][1])
        slots.append(dict(slot=f"s{n:03d}",key=key,position=p,ctx_tokens=c,skill=sk,situation=sit,style=random.choice(STY)))
assert len(slots)==100
random.shuffle(slots)
for i,s in enumerate(slots): s["id"]=f"q{i+1:03d}"
json.dump(slots,open("slots.json","w"),indent=1)
from collections import Counter
print(len(slots),Counter(s['position'] for s in slots),sum(s['skill'] is not None for s in slots))
