# Pi cost router

**Spanish:** [es/README.md](es/README.md)

A cost-optimized setup for the [Pi](https://pi.dev/) coding agent on [OpenRouter](https://openrouter.ai/). Everyday work runs on Muse Ember 1.1. Planning skills go to Kimi K3.1 Pro. Claude Opus 5.5 is used only when you ask for it, or after the agent is stuck. It is built for [Matt Pocock's AI Hero skills](https://github.com/mattpocock/skills) (MIT).

Written for Pi **1.9.0** (`@earendil-works/pi-coding-agent`).

## Contents

- [Quick start](#quick-start)
- [Where files go](#where-files-go)
- [Extensions](#extensions)
- [Skills and which model they use](#skills-and-which-model-they-use)
- [How model selection works](#how-model-selection-works)
- [Evaluation](EVALUATION.md)
- [Costs](#costs)
- [Customizing](#customizing)
- [Troubleshooting and FAQ](#troubleshooting-and-faq)
- [Tests](#tests)
- [Files](#files)

## Quick start

You need Node.js **22.19 or newer** if you install Pi with npm. The shell installer can install Node for you.

### 1. Install Pi

macOS or Linux:

```bash
curl -fsSL https://pi.dev/install.sh | sh
```

That is the installer in Pi 1.9.0's [quickstart](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/quickstart.md). It is interactive (install, reinstall, or uninstall). To pin this version with npm:

```bash
node -v   # 22.19 or newer
npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.9.0
```

Confirm with `pi --version`. Update later with `pi update` (the npm install does not pin transitive dependencies; the shell installer does).

```bash
pi --version
```

### 2. Install this setup

```bash
git clone https://github.com/tomszero/pi-cost-router.git
cd pi-cost-router
bash install.sh
```

`install.sh` is executable and locates its files from its own directory. It copies into `~/.pi/agent` (override with `PI_CODING_AGENT_DIR`):

| Copied | Destination |
|---|---|
| `extensions/cost-router.ts` | `~/.pi/agent/extensions/cost-router.ts` |
| Pi's subagent example `index.ts` and `agents.ts` from GitHub `main` | `~/.pi/agent/extensions/subagent/` |
| `agents/*.md` | `~/.pi/agent/agents/` |
| `prompts/*.md` | `~/.pi/agent/prompts/` |
| `settings.json`, `models.json` | `~/.pi/agent/` **only if that file is not already there** |

If `settings.json` or `models.json` already exist, the script prints a warning and leaves them. Merge `defaultProvider`, `defaultModel`, `enabledModels`, `modelThinkingLevels`, `notices`, and `costRouter` from this repo's `settings.json` by hand, and the `openRouterRouting` overrides from `models.json`.

For the Spanish prompts (`/barato`, `/atascado`), run `bash es/install.sh` instead. Both scripts write to the same agent directory; the second run replaces the extension, agents, and prompts.

### 3. Install the AI Hero skills

Pi discovers skills in `~/.agents/skills/` and `~/.pi/agent/skills/` ([skills](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/skills.md)). The `skills` CLI's agent id `pi` installs into `~/.agents/skills/` (global) or `.agents/skills/` (project).

```bash
npx skills add mattpocock/skills --skill '*' --agent pi --global --yes
```

Then, once per repo, inside Pi:

```text
/skill:setup-matt-pocock-skills
```

That skill sets the issue tracker, triage labels, and domain-doc layout the other engineering skills expect.

### 4. First run

```bash
export OPENROUTER_API_KEY=...   # shell profile; Pi reads this, not a file in the repo
cd /path/to/your/project
pi
```

`settings.json` sets `defaultProvider` to `router` and `defaultModel` to `auto`, so a new session starts on the virtual model **router/auto**. The footer shows the active model. In Pi:

```text
/router
```

prints the slugs, the error thresholds, and whether the Jev classifier is on (it ships **off**).

Try a cheap task first (`fix the typo in README.md`). Planning (`/skill:to-spec`) should move to Kimi. Save Opus for `/opus` or `#opus`.

## Where files go

Pi's agent directory defaults to `~/.pi/agent`. `PI_CODING_AGENT_DIR` moves it ([configuration](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/configuration.md)).

| Path | What this setup puts there |
|---|---|
| `~/.pi/agent/extensions/cost-router.ts` | The virtual model `router/auto` |
| `~/.pi/agent/extensions/subagent/` | Official subagent example (Pi has no built-in subagents) |
| `~/.pi/agent/agents/*.md` | Subagent definitions, each with its own `model:` |
| `~/.pi/agent/prompts/*.md` | `/opus`, `/kimi`, `/cheap`, `/stuck` |
| `~/.pi/agent/settings.json` | Default model, cycling list, cache notices, Jev switch |
| `~/.pi/agent/models.json` | OpenRouter privacy and max-price overrides |
| `~/.agents/skills/` | AI Hero skills, after the `skills` install above |
| `~/.pi/agent/auth.json` | Only if you used `/login`. Prefer the env var |

After you edit a file under `~/.pi/agent`, run `/reload` in an open session.

`Ctrl+P` cycles `enabledModels` ([models](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/models.md)). `Shift+Tab` cycles the thinking level. `/model` opens the selector.

## Extensions

Pi loads extensions from `~/.pi/agent/extensions/` ([extensions](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/extensions.md)). A single `.ts` file can sit in that directory. A multi-file extension sits in a subdirectory with `index.ts`.

These five ship with Pi **v1.9.0** under `packages/coding-agent/examples/extensions/`. They are examples you copy, not npm packages.

### subagent (required)

`install.sh` already downloads `index.ts` and `agents.ts` from the `main` branch and copies this repo's `agents/`. Each agent runs in its own `pi` process. The example's own sample agents are not installed.

| Agent | Model in `agents/*.md` | Use |
|---|---|---|
| `explorer` | Muse Ember 1.1, low | Read-only exploration, notes outside the repo |
| `implementer` | Muse Ember 1.1, low | One normal ticket |
| `implementer-strong` | Kimi K3.1 Pro, high | Hard ticket, or one that already failed |
| `merger` | DeepSeek V4.1 Flash 1017, low | Merge into the integration branch |
| `planner` | Kimi K3.1 Pro, high | Read-only plan |
| `reviewer` | Kimi K3.1 Pro, high | Normal review |
| `reviewer-opus` | Opus 5.5, high | Large diff, security, architecture, or a bug that survived several attempts |

The parent model picks an agent from its `description`. To force one, say "use reviewer-opus". The AI Hero `implement-spec` and `code-review` skills talk about an "implementer subagent" and a "Skill tool". Names do not match Pi's tool list exactly, so try those two skills on a toy repo first.

### Optional, copy yourself

`RAW` is Pi v1.9.0. Change the tag if you move Pi.

```bash
RAW=https://raw.githubusercontent.com/earendil-works/pi/v1.9.0/packages/coding-agent/examples/extensions
DEST="${PI_CODING_AGENT_DIR:-$HOME/.pi/agent}/extensions"
mkdir -p "$DEST" "$DEST/plan-mode"

# /handoff <goal> — summarize the session into a draft prompt for a new thread
curl -fsSL "$RAW/handoff.ts" -o "$DEST/handoff.ts"

# Confirm before rm -rf, sudo, or chmod/chown 777. Blocks those in non-interactive mode.
curl -fsSL "$RAW/permission-gate.ts" -o "$DEST/permission-gate.ts"

# git stash checkpoint each turn; /fork can restore that tree. Needs a git repo.
curl -fsSL "$RAW/git-checkpoint.ts" -o "$DEST/git-checkpoint.ts"

# /plan or --plan or Ctrl+Alt+P — read-only mode, then execute the numbered plan
curl -fsSL "$RAW/plan-mode/index.ts" -o "$DEST/plan-mode/index.ts"
curl -fsSL "$RAW/plan-mode/utils.ts" -o "$DEST/plan-mode/utils.ts"
```

Pi's `examples/extensions/jev-router.ts` is a different router (OpenAI Codex plus TypeSafe's own API). This setup does not use it. The optional classifier here calls `typesafe/jev-1.14` **through OpenRouter**.

More examples are in that same directory.

## Skills and which model they use

Skill frontmatter cannot set `model:`. Pi expands `/skill:name` into a message that starts with `<skill name="name" …>`, and this extension reads that name. The descriptions below match the skills in [mattpocock/skills](https://github.com/mattpocock/skills) (MIT).

Invoke with `/skill:name` plus any arguments. Skills marked user-invoked in that repo set `disable-model-invocation: true`, so you type them.

### Planning skills → Kimi K3.1 Pro

These names are `PLAN_SKILLS` in `extensions/cost-router.ts`.

| Skill | What it does |
|---|---|
| `grill-with-docs` | Interview that also writes ADRs and `GLOSSARY.md` |
| `grill-me` | Interview a plan until every branch is resolved |
| `grilling` | Same idea, reachable by the model when you say "grill" |
| `to-spec` | Turn the conversation into a spec on the issue tracker. No interview |
| `to-tickets` | Break a plan or spec into tracer-bullet tickets with blocking edges |
| `wayfinder` | Map a piece of work too big for one session as decision tickets |
| `domain-modeling` | Sharpen terminology, `GLOSSARY.md`, and ADRs |
| `codebase-design` | Deep-module vocabulary: interfaces, seams, testability |

### Straight to Opus 5.5

| Skill | What it does |
|---|---|
| `improve-codebase-architecture` | HTML report of deepening opportunities, then a grill on the one you pick |

Empty `ESCALATE_SKILLS` in `cost-router.ts` if architecture should stay off Opus until you ask.

### Everything else that is a skill → Muse

A skill name that is not in the two sets above is an explicit choice of the cheap executor, so the Jev classifier will not override it. That includes:

| Skill | What it does |
|---|---|
| `implement` | Build a spec or tickets, with `/tdd` at agreed seams and `/code-review` before commit |
| `implement-spec` | Whole spec on one integration branch, implementer subagents on the ready tickets, then `/code-review` |
| `tdd` | Red-green-refactor |
| `code-review` | Standards review and spec review in parallel subagents |
| `diagnosing-bugs` | Diagnosis loop for bugs and performance regressions |
| `research` | Primary-source notes as a Markdown file |
| `triage` | Move issues through triage roles |
| `prototype` | Throwaway prototype for a design question |
| `pr` | Write a PR body |
| `retro` | Retrospective on the agent's environment |
| `wizard` | Interactive bash wizard for steps only a human can do |
| `ask-matt` | Which skill fits this situation |
| `setup-matt-pocock-skills` | Once per repo: tracker, labels, doc layout |
| `handoff` | Write a handoff document for another agent (the skill, not the extension) |
| `teach` | Teach a concept in this directory |
| `to-questionnaire` | Markdown questionnaire for the person who can answer |
| `wait-what` | Re-explain the last message in plain language |
| `writing-for-agents` | Skills, `AGENTS.md`, and docs an agent will read |

The repo also has `in-progress/` and `misc/` skills. Invoking them also stays on Muse until you add the name to a set in `cost-router.ts`.

Put a tag at the end when you want to override a skill: `/skill:code-review main #opus` goes to Opus, because `#opus` is checked first. `/skill:to-spec #cheap` still goes to Kimi, because a planning skill is checked before `#cheap`.

## How model selection works

`extensions/cost-router.ts` registers virtual model `router/auto` ([virtual models](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/virtual-models.md)). You select it once. Each request is routed to a real OpenRouter model. The router keeps that model for the rest of the turn, because a mid-turn switch drops the prompt cache once.

```text
new user message
  ├─ #opus, or skill improve-codebase-architecture     → Opus
  ├─ #kimi or #plan, or a planning skill               → Kimi
  ├─ #exec or #cheap, or any other skill               → Muse
  ├─ pasted live key, "real customer data",
  │  or a production export                            → DeepSeek (paid)
  └─ anything else
        ├─ Jev off (the default)                       → Muse
        └─ Jev on (every user message, message text only)
              ├─ argmax opus and P(opus) ≥ 0.7         → Opus
              ├─ argmax opus but P(opus) < 0.7         → Kimi
              ├─ argmax kimi / deepseek / muse         → that model
              └─ error or timeout                      → Muse

later in the turn
  ├─ compaction or summary (reason direct)             → Muse
  ├─ retry, Muse overloaded or rate-limited            → DeepSeek
  ├─ retry, DeepSeek overloaded or rate-limited        → Muse
  ├─ 2 consecutive tool errors, while on Muse or DeepSeek → Kimi
  └─ 4 consecutive tool errors, while not already on Opus → Opus
```

A tool error is a tool result with `isError`. In Pi 1.9.0, `bash` sets that when the command's exit code is not 0. A later successful tool result resets the count. The next user message is chosen again from the list above. See [EVALUATION.md](EVALUATION.md) for why this shape won on held-out prompts.

### Tags and prompt commands

The tag must be its own word (`#opus` at the start or after whitespace). Matching is case-insensitive.

| You type | Expansion | Model |
|---|---|---|
| `/cheap <task>` | `<task> #exec` | Muse |
| `/kimi <task>` | `<task> #kimi` | Kimi |
| `/opus <task>` | `<task> #opus` | Opus |
| `/stuck [what you tried]` | A "find the root cause" prompt ending in `#opus` | Opus |
| `#plan` in the message | same as `#kimi` | Kimi |

`/cheap` and `/stuck` are the English prompt filenames. The Spanish install uses `/barato` and `/atascado` for the same tags.

### Thinking level

`/thinking` (or `Shift+Tab`) sets the virtual level. The default in `settings.json` is `medium`. The physical level depends on the role:

| `/thinking` | Muse or DeepSeek | Kimi | Opus |
|---|---|---|---|
| `low` | minimal | medium | medium |
| `medium` | low | high | high |
| `high` | medium | high | xhigh |

Any other virtual level is treated as `medium`. `modelThinkingLevels` in `settings.json` is the per-model startup level when you select that model directly, not through the router.

### Retry

On `reason === "retry"`, a transient error stays on the same role, except the two executors swap. Transient means the error text matches `overload`, `rate limit`, `429`, `503`, `529`, `unavailable`, or `capacity`. A non-transient retry stays on the model that failed.

If Muse is missing from the catalog, the executor falls through to DeepSeek instead of throwing. Any other missing slug throws `cost-router: openrouter/<id> is not in the catalog`.

### Optional Jev classifier

Off by default (`costRouter.jevClassifier.enabled` is `false` in `settings.json`). With it off, an ordinary message stays on Muse.

When it is on, **every user message** with no explicit skill or tag, and no privacy hit, is classified. The classifier is OpenRouter model [`typesafe/jev-1.14`](https://openrouter.ai/typesafe/jev-1.14). It is a decision model, so it is omitted from the default chat list; Pi loads it as a classifier. Current price is on that page. This call uses `OPENROUTER_API_KEY`. Pi's separate TypeSafe provider uses `TYPESAFE_API_KEY`; this extension does not.

The question is the 4-way prompt in `extensions/cost-router.ts` (`muse` / `deepseek` / `kimi` / `opus`). Only the message text is sent. Context size is not sent. A one-line summary of earlier turns is not sent either; that is a possible later improvement. Opus is selected only when it is the top label and `P(opus) >= opusThreshold` (default 0.7). Otherwise an "opus" answer goes to Kimi. An error or a timeout falls back to Muse. The 2-error and 4-error escalation still runs on later tool results.

| Setting | Default | Effect |
|---|---|---|
| `enabled` | `false` | |
| `model` | `typesafe/jev-1.14` | OpenRouter classifier slug |
| `timeoutMs` | `4000` | Then Muse |
| `opusThreshold` | `0.7` | Minimum P(opus) to select Opus; below it, Kimi |

### Privacy rule

A narrow check runs whether or not Jev is on, and it does not call Jev. It sends the paid DeepSeek slug when the message contains a pasted live key (`sk_live_…`, `whsec_…`, `AKIA…`, and the same shape of `sk-or-v1-`, `ghp_`, `github_pat_`, `xoxb-` / `xoxp-` / `xoxa-` / `xoxs-` / `xoxr-`) or the phrases "real customer data", "real user data", or "production export" / "prod export".

It does not match identifier names or ordinary words. `STRIPE_WEBHOOK_SECRET`, `CustomerAccount`, and `password` stay on the normal path. An explicit skill or tag still wins, including `#exec` on a message that also contains a key.

Turn it on:

```json
"costRouter": { "jevClassifier": { "enabled": true } }
```

or, for one shell, `PI_COST_ROUTER_JEV=1`. `PI_COST_ROUTER_JEV=0` forces it off even if settings enable it. Any other value is ignored.

```bash
export PI_COST_ROUTER_LOG="$HOME/cost-router.jsonl"
```

appends one JSON line per classification (timestamp, probabilities, chosen role, latency, cost, or the error). The timer is `setTimeout` plus `AbortController`. `AbortSignal.timeout` is not used, because its timer is unref'd and a short-lived process can exit before the timeout wins the race.

`/router` shows `ON` or `off`.

## Costs

Prices change. Use the model page for the current per-token rate. The provider that serves a request can charge a different rate than the page's catalog price.

| Role | Model |
|---|---|
| Execute | [`meta/muse-ember-1.1:free`](https://openrouter.ai/meta/muse-ember-1.1:free) |
| Fallback | [`deepseek/deepseek-v4.1-flash-1017`](https://openrouter.ai/deepseek/deepseek-v4.1-flash-1017) |
| Plan | [`moonshotai/kimi-k3.1-pro`](https://openrouter.ai/moonshotai/kimi-k3.1-pro) |
| Escalate | [`anthropic/claude-opus-5.5`](https://openrouter.ai/anthropic/claude-opus-5.5) |
| Classifier, off unless you enable it | [`typesafe/jev-1.14`](https://openrouter.ai/typesafe/jev-1.14) |

Jev is a decision model, so OpenRouter omits it from the default chat list. Its page still has the price, as does `GET /api/v1/models?output_modalities=all`.

`models.json` sets OpenRouter routing on the three paid chat models. `data_collection: "deny"` keeps providers that store or train on user data out of the route (Pi's models schema wording). `max_price` is USD per million tokens: Kimi is capped at 3 input / 12 output, DeepSeek at 0.35 / 1.3. Opus has no price cap. To use paid Muse Ember 1.0 instead of the free slug, point `execPrimary` at `meta/muse-ember` and check [its page](https://openrouter.ai/meta/muse-ember).

Ways to keep spend down:

- Leave Jev off until you want every user message classified. The held-out evaluation is in [EVALUATION.md](EVALUATION.md).
- Reach for `/opus` and `reviewer-opus` on purpose. A normal message stays on Muse.
- The router does not switch models inside a turn except to escalate or to swap executors on a rate-limit retry, so the prompt cache survives. `notices.cacheMisses` and `notices.compactionCosts` are on in `settings.json` (Pi's own defaults are off). `/session` shows the session file, token usage, cost, and the next cache-warming decision.
- Cap the key (`limit` / `limit_reset`) and, if you hit 402, cap `maxTokens`.
- Do not set OpenRouter `sort` to `"price"` unless you accept provider switches that drop the cache. The default route weighs price, speed, and reliability.

## Customizing

Rules live at the top of `extensions/cost-router.ts`:

| Constant | Role |
|---|---|
| `MODELS.plan` | Kimi slug |
| `MODELS.execPrimary` | Muse slug. If this id is missing, DeepSeek is used |
| `MODELS.execSecondary` | DeepSeek slug |
| `MODELS.escalate` | Opus slug |
| `PLAN_SKILLS` | Skill names that go to Kimi |
| `ESCALATE_SKILLS` | Skill names that go to Opus. `new Set()` disables that |
| `KIMI_AFTER_ERRORS` | Default `2` |
| `STUCK_AFTER_ERRORS` | Default `4` |
| `LEVELS` | Thinking level per role |
| `JEV_DEFAULTS` | Classifier defaults. Settings and `PI_COST_ROUTER_JEV` override them |

Edit the file in the clone, then copy it again:

```bash
bash install.sh
```

That refreshes `cost-router.ts`, `agents/`, and `prompts/`. It still will not overwrite an existing `settings.json` or `models.json`. `/reload` in Pi after the copy.

To change only the classifier, edit `costRouter.jevClassifier` in `~/.pi/agent/settings.json` and `/reload`. No code change.

Agent model pins are the `model:` line in each `agents/*.md` file. Those apply when the subagent extension spawns that agent. They are separate from `router/auto`.

## Troubleshooting and FAQ

**402, can only afford N tokens.** OpenRouter rejects the call when the key's credit balance cannot cover the max output Pi sends (the model's max completion tokens). Add credits, or set a lower `maxTokens` on that model in `models.json`.

**429 or "rate limit" on free Muse.** The router treats that retry as transient and calls DeepSeek for that request. If it happens constantly, set `MODELS.execPrimary` to `deepseek/deepseek-v4.1-flash-1017` or to paid `meta/muse-ember`, then reinstall the extension file.

**Free-model data policy.** `data_collection: "deny"` is set for Kimi, DeepSeek, and Opus only. Free Muse is outside that override. Check the model page before sending client code.

**404, no endpoints.** A `data_collection: "deny"` or `max_price` filter can leave a model with no eligible provider. Remove the offending field from that model's override.

**`cost-router: openrouter/… is not in the catalog`.** `OPENROUTER_API_KEY` is unset, or the slug changed. `pi update --models` refreshes Pi's catalog. Fix the slug in `MODELS` if OpenRouter renamed it.

**Which model answered?** The footer shows the active model. `/router` shows the configured slugs, not the last decision. `/session` shows session token usage and cost. Assistant messages in the session file record `provider` and `model`. Jev decisions are the JSON lines in `PI_COST_ROUTER_LOG`, and only when that variable is set.

**Jev never runs.** It is off unless `enabled` is true or `PI_COST_ROUTER_JEV=1`. It also skips a message that has a skill, a `#tag`, or a privacy hit. Timeout, throw, or a missing classifier falls back to Muse. `/router` must say `ON`.

**`settings.json` was not updated.** `install.sh` refuses to replace an existing one. Merge the `costRouter` block yourself.

**Subagents do not appear.** `~/.pi/agent/extensions/subagent/index.ts` and `agents.ts` must both be present, and the agent files must be in `~/.pi/agent/agents/`. Project-local `.pi/agents/` are off unless you opt in; see the example's README in the Pi repo. The extension only loads user-level agents by default.

**Skill did nothing.** Run `/skill:name`, not the bare name. `/reload` after installing skills. `enableSkillCommands` only affects the menu; a typed `/skill:name` still runs.

## Tests

No network and no API key:

```bash
npx tsx tests/route-test.ts
npx tsx es/tests/route-test.ts
```

Both must print `ALL PASSED`. They cover the skill and tag rules, the privacy rule (including the identifier false positives), error escalation, the Muse 429 fallback, and the 4-way Jev on/off, threshold, follow-up, timeout, and env-var behavior. `route()` is async.

## Files

```text
extensions/cost-router.ts   router/auto
settings.json               defaults, including Jev off
models.json                 OpenRouter privacy and max price
agents/*.md                 subagent models
prompts/*.md                /opus /kimi /cheap /stuck
install.sh                  copy into ~/.pi/agent
tests/route-test.ts         rule tests
EVALUATION.md               held-out routing evaluation, summarized
eval/                       datasets, frozen strategies, scripts, raw results
es/                         Spanish copy of the same tree
```

Pi docs used for the commands above are the v1.9.0 tree: [quickstart](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/quickstart.md), [configuration](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/configuration.md), [extensions](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/extensions.md), [skills](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/skills.md), [models](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/models.md), [providers](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/providers.md).
