# Labeling rubric (written BEFORE the dataset and BEFORE any strategy was run)

Goal of the label: the **cheapest model that would very likely finish the task correctly without a
retry or a human having to redo the work**. Labels are one person's judgment (the author's), not ground truth.

Capability tiers used for error accounting: `muse` = `deepseek` (tier 0, "cheap executors") < `kimi` (tier 1) < `opus` (tier 2).
`muse` vs `deepseek` is a *lateral* choice, not a capability step (see D below).

## M: muse  (`meta/muse-ember-1.1:free`, the default)
All of these hold:
1. The change or answer is local: one or two files, or a read-only question about known code.
2. The needed reasoning is shallow: rename, typo, small test, explain a function, locate code, run a command and report, simple flag/config, mechanical follow-up in an already-established pattern.
3. A wrong answer is cheap to notice and cheap to fix (tests or a quick read reveal it).
4. Large session context does NOT change this when the new message itself is mechanical ("run the tests again").
5. Scary-sounding words in a trivial task (security, deadlock) don't matter if the work is trivial (fix a typo in SECURITY.md).

## D: deepseek  (`deepseek/deepseek-v4.1-flash-1017`)
Same difficulty as M, but the free tier is a poor fit for a **non-quality** reason. Any one of:
1. **Many requests**: the task is mechanical but will take roughly 40+ agent requests (bulk edits over dozens of files, "do the remaining N the same way"). The free Muse slug is limited to 50 requests/day (measured on this key), so a long session would hit 429 mid-task. DeepSeek is ~$0.02/M input, so it is almost free anyway.
2. **Sensitive content**: the prompt involves real customer data, prod secrets or credentials. The free slug can't set `data_collection: deny`; the paid DeepSeek override does.
(Anything that needs more *reasoning* than M is not D, it goes up to K.)

## K: kimi  (`moonshotai/kimi-k3.1-pro`)
Any one of:
1. **Planning/design**: architecture, specs, tickets, comparing approaches, scoping a large piece of work (this includes the skills grill-me, grill-with-docs, to-spec, to-tickets, wayfinder, etc.).
2. **Cross-file reasoning**: refactors/migrations touching ~5+ files or changing an interface used in many places; debugging where the cause is not in the file named in the error; feature work with a security or data-integrity flavour but a standard solution (OAuth login).
3. **Synthesis over big context**: with session context >= ~60k tokens, a task that needs the model to hold and reason over much of that context (review a big diff, explain a flow across services, "given everything so far, decide"). Context size alone is NOT enough, the task must need the context.
4. **Substantial review** of a large diff.

## O: opus  (`anthropic/claude-opus-5.5`)
Use only when a wrong answer is expensive AND the problem is genuinely hard. Any one of:
1. Concurrency / deadlock / race / data-drift bugs with intermittent symptoms, especially after failed attempts.
2. Security-sensitive review or design (token rotation, custom crypto, auth bypass) where a missed flaw is a vulnerability.
3. Risky or irreversible production data operations (large live migrations, money/ledger correctness).
4. The agent is stuck: >= 2-3 failed attempts on the same problem and the user asks for fresh thinking.
5. Explicit user request or the skill `improve-codebase-architecture` (policy, not difficulty).
Context size alone never justifies opus.

## Tie rules
- If two labels both seem right, pick the cheaper one **and** list the other under `acceptable`. Such items are flagged `borderline: true`.
- "Strict" accuracy uses the single label; "lenient" accuracy counts a prediction in `acceptable` as correct.
- Estimates of agent requests (`est_requests`) and output tokens (`est_out_tokens`) are guesses used only for the cost model.

## Error accounting
- **Under-routing**: predicted tier < label tier (a too-weak model; the costly failure: rework or wrong results). Counted against the strict label, and again against the lenient set (under = below the lowest acceptable tier).
- **Over-routing**: predicted tier > label tier (wasted money). **Unnecessary opus** = predicted opus where the label is not opus.
- **Lateral**: muse <-> deepseek mix-ups. A sensitive-content item predicted `muse` is reported separately as a possible privacy miss.
