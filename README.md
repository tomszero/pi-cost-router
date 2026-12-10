# Pi cost router

**Spanish:** [es/README.md](es/README.md)

A cost-optimized setup for the [Pi](https://pi.dev/) coding agent on [OpenRouter](https://openrouter.ai/). Everyday work runs on Muse Ember 1.1. Planning skills go to Kimi K3.1 Pro. Claude Opus 5.5 is used only when you ask for it, or after the agent is stuck. It is built for [Matt Pocock's AI Hero skills](https://github.com/mattpocock/skills) (MIT).

Checked against Pi **1.9.0** (`@earendil-works/pi-coding-agent`) and OpenRouter's model catalog on **10 December 2026**.

## Contents

- [Quick start](#quick-start)
- [Where files go](#where-files-go)
- [Extensions](#extensions)
- [Skills and which model they use](#skills-and-which-model-they-use)
- [How model selection works](#how-model-selection-works)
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

That is the installer documented in Pi 1.9.0's [quickstart](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/quickstart.md). It is interactive (install, reinstall, or uninstall). This guide's npm check was non-interactive:

```bash
node -v   # 22.19 or newer
npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.9.0
```

`npm view` reported `1.9.0` as the current release, and `pi --version` printed `1.9.0` after that install. Update later with `pi update` (the npm install does not pin transitive dependencies; the shell installer does).

```bash
pi --version
```

### 2. OpenRouter key and credits

Create a key at [openrouter.ai/keys](https://openrouter.ai/keys). Keep it in the environment. Pi reads `OPENROUTER_API_KEY` ([providers](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/providers.md)). `/login openrouter` also works, and stores the key in `~/.pi/agent/auth.json`. This repo's `.gitignore` ignores `auth.json` and `.env`. Do not commit either.

```bash
export OPENROUTER_API_KEY=...    # shell profile, not a file in the repo
```

Paid models need credits. Pi 1.9.0 sets each OpenRouter chat model's `maxTokens` from the catalog field `top_provider.max_completion_tokens` (`pi-ai` `providers/openrouter.js`). On 10 December 2026 those catalog caps were 524,288 tokens for Muse Ember 1.1 (free), 943,718 for DeepSeek V4.1 Flash 1017, 693,000 for Kimi K3.1 Pro, and 128,000 for Opus 5.5. OpenRouter checks that your credit balance can pay for the requested output before it runs the call. A balance of 0, or a nearly empty balance, returns **402** even for a short answer. A live test of this router on 9–10 December 2026 saw `402 … can only afford N tokens`. Two ways out:

- Add credits: [openrouter.ai/settings/credits](https://openrouter.ai/settings/credits). Remaining credits: `GET https://openrouter.ai/api/v1/credits` ([docs](https://openrouter.ai/docs/api/api-reference/credits/get-remaining-credits.md)).
- Cap output in `models.json` with `maxTokens` on that model (a documented [model override](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/models-configuration.md)). Example: `"moonshotai/kimi-k3.1-pro": { "maxTokens": 16384, "compat": { … } }`.

Put a spending cap on the key as well. OpenRouter keys take `limit` and `limit_reset` of `daily`, `weekly`, or `monthly` ([management API keys](https://openrouter.ai/docs/guides/overview/auth/management-api-keys)). A management key cannot call the inference API. When the cap is hit, OpenRouter stops that key.

Free Muse Ember 1.1 is $0 and rate-limited. This repo does not set `data_collection: "deny"` on it. Read that model's page before sending data you cannot share: [openrouter.ai/meta/muse-ember-1.1:free](https://openrouter.ai/meta/muse-ember-1.1:free).

### 3. Install this setup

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

### 4. Install the AI Hero skills

Pi discovers skills in `~/.agents/skills/` and `~/.pi/agent/skills/` ([skills](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/skills.md)). The `skills` CLI's agent id `pi` installs into `~/.agents/skills/` (global) or `.agents/skills/` (project). Listing the repo with `--agent pi` succeeded on 10 December 2026; the command below was not run against a home directory in that check.

```bash
npx skills add mattpocock/skills --skill '*' --agent pi --global --yes
```

Then, once per repo, inside Pi:

```text
/skill:setup-matt-pocock-skills
```

That skill sets the issue tracker, triage labels, and domain-doc layout the other engineering skills expect.

### 5. First run

```bash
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

These five exist in Pi **v1.9.0** `packages/coding-agent/examples/extensions/`. Paths below were HTTP 200 on that tag on 10 December 2026. They are examples you copy, not npm packages.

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

More examples are in that same directory. Only the ones above were read for this guide.

## Skills and which model they use

Skill frontmatter cannot set `model:`. Pi expands `/skill:name` into a message that starts with `<skill name="name" …>`, and this extension reads that name. Descriptions below are the skill `description` fields in [mattpocock/skills](https://github.com/mattpocock/skills) `main` on 10 December 2026. The license of those skills is MIT.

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
  ├─ #opus, or skill improve-codebase-architecture  → Opus
  ├─ #kimi or #plan, or a planning skill            → Kimi
  ├─ #exec or #cheap, or any other skill            → Muse
  └─ no skill and no tag
        ├─ Jev off (the default), or not the first message → Muse
        └─ Jev on, first message of the session
              ├─ P(hard) ≥ 0.7        → Opus   (or Kimi if hardTarget is "kimi")
              ├─ P(planning) or P(hard) ≥ 0.5 → Kimi
              └─ otherwise, or Jev errors/times out → Muse

later in the turn
  ├─ compaction or summary (reason direct)          → Muse
  ├─ retry, Muse overloaded or rate-limited         → DeepSeek
  ├─ retry, DeepSeek overloaded or rate-limited     → Muse
  ├─ 2 consecutive tool errors, while on Muse or DeepSeek → Kimi
  └─ 4 consecutive tool errors, while not already on Opus → Opus
```

A tool error is a tool result with `isError`. In Pi 1.9.0, `bash` sets that when the command's exit code is not 0. A later successful tool result resets the count. The next user message starts the count over and, unless a rule says otherwise, starts on Muse again.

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

Off by default (`costRouter.jevClassifier.enabled` is `false` in `settings.json`).

When it is on, **only the first user message of a session** is classified, and only when no skill and no tag matched. The classifier is OpenRouter model `typesafe/jev-1.14` (a decision model: $0.042 per million input tokens, $0 output, in the catalog on 10 December 2026). It is not in the default chat model list; Pi loads it as a classifier. This call uses `OPENROUTER_API_KEY`. Pi's separate TypeSafe provider uses `TYPESAFE_API_KEY`; this extension does not.

Jev picks `routine`, `planning`, or `hard` with probabilities. Defaults in code:

| Setting | Default | Effect |
|---|---|---|
| `enabled` | `false` | |
| `model` | `typesafe/jev-1.14` | OpenRouter classifier slug |
| `timeoutMs` | `4000` | Then the plain rules (Muse for an untagged message) |
| `hardThreshold` | `0.7` | P(hard) at or above this goes to `hardTarget` |
| `planThreshold` | `0.5` | P(planning) or P(hard) at or above this, and below the hard threshold, goes to Kimi |
| `hardTarget` | `"opus"` | Set to `"kimi"` if a classifier must never spend Opus money |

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

Catalog prices from OpenRouter `GET /api/v1/models` on **10 December 2026** (Jev from the same API with `output_modalities=all`, because decision models are omitted from the default list). The API reports USD **per token**. The table is USD **per million tokens** (catalog price × 1,000,000). A provider that actually serves the request can charge a different rate. No session totals are estimated here.

| Role | Slug | Input | Output | Cache read |
|---|---|---|---|---|
| Execute | `meta/muse-ember-1.1:free` | 0 | 0 | not listed |
| Fallback | `deepseek/deepseek-v4.1-flash-1017` | 0.045 | 0.25 | 0.0025 |
| Plan | `moonshotai/kimi-k3.1-pro` | 0.253 | 8.10 | 0.18 |
| Escalate | `anthropic/claude-opus-5.5` | 4 | 20 | 0.20 (cache write 5) |
| Classifier, off unless you enable it | `typesafe/jev-1.14` | 0.042 | 0 | not listed |

Opus input is about 16× Kimi and the output price is about 2.5× Kimi on these catalog numbers. Muse at $0 is why it is the default.

`models.json` sets OpenRouter routing on the three paid chat models. `data_collection: "deny"` keeps providers that store or train on user data out of the route (Pi's models schema wording). `max_price` is USD per million tokens: Kimi is capped at 3 input / 12 output, DeepSeek at 0.35 / 1.3. Opus has no price cap. Paid Muse Ember 1.0 (`meta/muse-ember`) was 0.10 / 0.50 per million in the same catalog pull, if you later point `execPrimary` at it.

Ways to keep spend down, all already how this repo is wired:

- Leave Jev off until you want first-message classification.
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

**402, can only afford N tokens.** The key's credits cannot cover the max output Pi requested. Add credits or set `maxTokens` on that model in `models.json`. See [Quick start](#2-openrouter-key-and-credits).

**429 or "rate limit" on free Muse.** The router treats that retry as transient and calls DeepSeek for that request. If it happens constantly, set `MODELS.execPrimary` to `deepseek/deepseek-v4.1-flash-1017` or to paid `meta/muse-ember`, then reinstall the extension file.

**Free-model data policy.** `data_collection: "deny"` is set for Kimi, DeepSeek, and Opus only. Free Muse is outside that override. Check the model page before sending client code.

**404, no endpoints.** A `data_collection: "deny"` or `max_price` filter can leave a model with no eligible provider. Remove the offending field from that model's override.

**`cost-router: openrouter/… is not in the catalog`.** `OPENROUTER_API_KEY` is unset, or the slug changed. `pi update --models` refreshes Pi's catalog. Fix the slug in `MODELS` if OpenRouter renamed it.

**Which model answered?** The footer shows the active model. `/router` shows the configured slugs, not the last decision. `/session` shows session token usage and cost. Assistant messages in the session file record `provider` and `model`. Jev decisions are the JSON lines in `PI_COST_ROUTER_LOG`, and only when that variable is set.

**Jev never runs.** It is off unless `enabled` is true or `PI_COST_ROUTER_JEV=1`. It also skips any message with a skill or a `#tag`, any message after the first user message, and any resumed session that already has router state. Timeout, throw, or a missing classifier falls back to Muse for an untagged message. `/router` must say `ON`.

**`settings.json` was not updated.** `install.sh` refuses to replace an existing one. Merge the `costRouter` block yourself.

**Subagents do not appear.** `~/.pi/agent/extensions/subagent/index.ts` and `agents.ts` must both be present, and the agent files must be in `~/.pi/agent/agents/`. Project-local `.pi/agents/` are off unless you opt in; see the example's README in the Pi repo. The extension only loads user-level agents by default.

**Skill did nothing.** Run `/skill:name`, not the bare name. `/reload` after installing skills. `enableSkillCommands` only affects the menu; a typed `/skill:name` still runs.

## Tests

No network and no API key:

```bash
npx tsx tests/route-test.ts
npx tsx es/tests/route-test.ts
```

Both must print `ALL PASSED`. They cover the skill and tag rules, error escalation, the Muse 429 fallback, and the Jev on/off, threshold, timeout, and env-var behavior. `route()` is async.

## Files

```text
extensions/cost-router.ts   router/auto
settings.json               defaults, including Jev off
models.json                 OpenRouter privacy and max price
agents/*.md                 subagent models
prompts/*.md                /opus /kimi /cheap /stuck
install.sh                  copy into ~/.pi/agent
tests/route-test.ts         rule tests
es/                         Spanish copy of the same tree
```

Pi docs used for the commands above are the v1.9.0 tree: [quickstart](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/quickstart.md), [configuration](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/configuration.md), [extensions](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/extensions.md), [skills](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/skills.md), [models](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/models.md), [providers](https://github.com/earendil-works/pi/blob/v1.9.0/packages/coding-agent/docs/providers.md).
