# Mix target (written before any prompt was generated)

Realistic class mix for the *label* distribution, n=100 (v1 was 35% muse / 12% deepseek / 35% kimi / 19% opus, too heavy on hard work):
| label | target n | share |
|---|---|---|
| muse | ~58 | 58% |
| deepseek (bulk many-request + sensitive data) | ~8 | 8% |
| kimi | ~27 | 27% |
| opus | ~7 | 7% |
Other targets: ~60 first messages / ~40 mid-session follow-ups; ~30 items with an AI Hero skill invocation (implement, tdd, diagnosing-bugs, triage, research, code-review, prototype, to-spec, to-tickets, grill-me, grill-with-docs, wayfinder, domain-modeling, improve-codebase-architecture, codebase-design);
session context: first messages mostly 2-15k tokens (a few resumed sessions 30-120k), follow-ups 20-200k.
Style variety: terse, lowercase, typos, long multi-paragraph, pasted error logs / stack traces, vague asks ("fix it"), follow-ups ("now do the same for X").

How prompts are produced (to cut circularity): the prompt TEXT is drafted by `deepseek/deepseek-v4.1-flash-1017` from slot specs that describe the *situation and style* (not the router's rules or keywords, and not the target model). The generator never sees the rules, rubric labels or Jev prompts. I then label every prompt by hand with the rubric, and an independent second labeler (Kimi K3.1 Pro, plus Claude Opus 5.5 on a subset) labels blind from the rubric only. Actual label mix will differ from the slot plan; the actual mix is reported.
Note: the generator was told roughly what kind of work each slot is (e.g. "a subtle race condition after failed attempts"), because otherwise it can't write an Opus-worthy prompt; the *labels* still come from me and the second labeler, not from the slot.

**Amendment (still before any prompt text existed):** the first slot draft gave only 14 follow-ups and 13 skill items, below the target of ~40 and ~30. `make_slots.py` now turns a share of ordinary categories into mid-session follow-ups (larger context + a `session_so_far` line) and attaches AI Hero skills (implement, tdd, diagnosing-bugs, triage, research, code-review...) to some of them. Slot situations stay descriptions of work, not of target models.
