# Pi + OpenRouter: a setup that keeps costs down (Kimi plans, Muse/DeepSeek execute, Opus only when needed)

**Spanish version:** [es/README.md](es/README.md)

Tested with Pi 1.9.0 (`@earendil-works/pi-coding-agent`) on Dec 9–10, 2026, Caracas time, including live calls to OpenRouter. What was and wasn't tested is listed at the end.

## How automatic model selection works

Pi does **not** let you set `model:` in the frontmatter of a skill or a prompt template (only `name`, `description`, `disable-model-invocation`, etc.; see [skills.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/skills.md) and [prompt-templates.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/prompt-templates.md)). What Pi does have is **virtual models** ([virtual-models.md](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/virtual-models.md)): an extension registers a model that you select once, and that model picks the real model for each request.

`extensions/cost-router.ts` registers `router/auto` with these rules:

| Situation | Model |
|---|---|
| Normal message, `/skill:implement`, `tdd`, `diagnosing-bugs`, `code-review`, `research`… | **Muse Ember 1.1** (cheap, the default) |
| `/skill:grill-with-docs`, `grill-me`, `grilling`, `to-spec`, `to-tickets`, `wayfinder`, `domain-modeling`, `codebase-design`, or `#kimi` in the message | **Kimi K3.1 Pro** |
| `/skill:improve-codebase-architecture`, or `#opus` in the message | **Claude Opus 5.5** |
| 2 consecutive tool errors in the same turn (e.g. failing tests) | moves up to **Kimi** |
| 4 consecutive errors | moves up to **Opus** for the rest of that turn; your next message starts cheap again |
| Muse fails because it's overloaded or rate-limited (retry) | **DeepSeek V4.1 Flash 1017** as fallback |
| Compaction and summaries | Muse |
| *(optional, off by default)* first message of a session with no skill and no `#tag`, classified by Jev | Muse / Kimi / Opus, see [below](#optional-first-message-classifier-jev) |

Shortcuts (prompt templates): `/opus <task>`, `/kimi <task>`, `/cheap <task>`, `/stuck [what you tried]`. With skills, put the tag at the end: `/skill:code-review main #opus`.
`/router` shows the active rules. To change skills, thresholds, or models, edit the constants at the top of `cost-router.ts`.

Within a turn the router doesn't switch models (except to escalate), because switching models loses the prompt cache once (per virtual-models.md). The reasoning level depends on the role: Muse `low`, Kimi and Opus `high` when `/thinking` is `medium` (setting `/thinking` to `low`/`high` lowers/raises it). Muse Ember 1.1 requires reasoning with a default effort of `max` on OpenRouter, which is why it's forced to `low`.

### Subagents (for `implement-spec` and `code-review`)
Pi has no built-in subagents. There's an official example extension (`examples/extensions/subagent`) where each agent `.md` has its own `model:`. In `agents/`:

| Agent | Model | Use it for |
|---|---|---|
| `explorer` | Muse | exploring and leaving notes |
| `implementer` | Muse | a normal ticket |
| `implementer-strong` | Kimi | a hard ticket, or one that already failed |
| `merger` | DeepSeek | merges into the integration branch |
| `planner` | Kimi | plans (read-only) |
| `reviewer` | Kimi | a normal review |
| `reviewer-opus` | **Opus** | only large diffs, security, architecture, a bug that survived several attempts |

The model picks an agent by its `description`. To force one, say so: "use reviewer-opus". The AI Hero skills talk about an "implementer subagent", "exploration subagent", "merger subagent" and the "Skill tool"; the agent names don't match exactly, so **this is the least-tested part** (see below).

## Install

```bash
# 1) Pi (requires Node 22.19+ if you use npm)
curl -fsSL https://pi.dev/install.sh | sh        # or: npm i -g --ignore-scripts @earendil-works/pi-coding-agent

# 2) OpenRouter key (environment variable only, never in files)
export OPENROUTER_API_KEY=...                     # add it to your ~/.zshrc or ~/.bashrc

# 3) This setup
bash install.sh      # copies to ~/.pi/agent; doesn't overwrite settings.json or models.json if they already exist

# 4) AI Hero skills
npx skills@latest add mattpocock/skills -a pi     # include setup-matt-pocock-skills
# then, once per repo, inside Pi:  /setup-matt-pocock-skills

pi        # starts on router/auto
```

If you already had a `settings.json`, merge by hand: `defaultProvider: "router"`, `defaultModel: "auto"`, `enabledModels`, `modelThinkingLevels` and `costRouter` from `settings.json`. `Ctrl+P` cycles through the 5 models in `enabledModels`; so do `/model` and `/scoped-models`.

## Models, prices, and why

Slugs and prices read from the OpenRouter API (https://openrouter.ai/api/v1/models) on Dec 9, 2026. The per-million-token prices (input / output) are the model's base price; the provider that serves each request may charge differently.

| Role | Slug in Pi (`openrouter/…`) | USD/M input / output | Why |
|---|---|---|---|
| Execute | `meta/muse-ember-1.1:free` | 0 / 0 (rate-limited) | Released Dec 8. In Bito's test: 70.5% on long sessions at **USD 0.13** per session, and the best at tracing code (95.5%). Weak at planning (67.0%) and at writing the fix (58.5%) |
| Fallback | `deepseek/deepseek-v4.1-flash-1017` | 0.045 / 0.25 base (by provider 0.02/0.2 up to 0.6/2.4) | In Bito it did worse and ran slower than Muse: 64.9%, USD 0.44, 18.9 min per session; implementing 46.2% |
| Plan | `moonshotai/kimi-k3.1-pro` | 0.253 / 8.1 base (other providers 2/10; Moonshot `highspeed` 4/20) | Your preference; strong on agents based on the results you saw before |
| Escalate | `anthropic/claude-opus-5.5` | 4 / 20 (cache read 0.20) | In Bito: 84.1% overall and 83.2% on implementing, at **USD 5.40** per long session (about 40 times Muse) |

Cost per session, only what's published:
- Bito, long agentic session: Muse 1.1 **USD 0.13**; DeepSeek 1017 USD 0.44; Opus 5.5 USD 5.40. Source: https://bito.ai/blog/best-cheap-model-for-coding-muse-ember-1-1-hydrogen-deepseek-terra-haiku/
- OpenRouter, median of a 10–49-turn session in Claude Code: Opus 5.5 USD 1.33; Sonnet 5.5 USD 0.53. Pi appears in that table but with no published session cost. Source: https://openrouter.ai/blog/insights/ai-coding-agents/
- I **didn't find** a published per-session cost for Kimi K3.1 Pro. Measure it yourself with `/session` (Pi shows cost per physical model).

**Free Muse:** on OpenRouter only `meta/muse-ember-1.1:free` exists (providers Google Vertex and Meta); there's no paid 1.1 slug yet. Free models are rate-limited, and I didn't check their data policy: don't send it client code without checking it. If Muse gets rate-limited too often, change `execPrimary` in `cost-router.ts` to `deepseek/deepseek-v4.1-flash-1017` or `meta/muse-ember` (the paid 1.0 version, 0.10 / 0.50). `models.json` sets `data_collection: "deny"` for Kimi, DeepSeek, and Opus (OpenRouter only uses providers that don't store data) and `max_price` caps for Kimi (3 / 12) and DeepSeek (0.35 / 1.3) to avoid the pricier "fast" providers. If some model returns a 404 "no endpoints" error, remove `data_collection` from that model.

## When it escalates to Opus

Automatic: only with `/skill:improve-codebase-architecture`, or with 4 consecutive tool errors in a turn. Manual: `#opus`, `/opus`, `/stuck`, or the `reviewer-opus` agent for big reviews. If you'd rather architecture **not** escalate on its own, empty `ESCALATE_SKILLS` in `cost-router.ts`.

## Optional: first-message classifier (Jev)

Off by default. When on, the **first user message of a session** is classified by TypeSafe **Jev 1.14** (OpenRouter slug `typesafe/jev-1.14`, USD 0.042/M input tokens, no output charge; it is a "decision" model, so it only shows up in `GET /api/v1/models?output_modalities=all`, not in the default list). Jev answers one question: is the request `routine`, `planning` or `hard`, with a probability for each. Then:

| Jev says | Goes to |
|---|---|
| `hard` with P ≥ `hardThreshold` (0.7) | Opus (or Kimi if `hardTarget` is `"kimi"`) |
| `planning` with P ≥ `planThreshold` (0.5), or `hard` below the threshold but ≥ 0.5 | Kimi |
| anything else | Muse |

Rules that always win (Jev isn't even called): a skill (`/skill:…`), any `#opus`/`#kimi`/`#plan`/`#exec` tag (so `/opus`, `/kimi`, `/cheap`, `/stuck` too), and the error escalation later in the turn. Jev only looks at the first message; later messages use the plain rules. If Jev errors, times out (`timeoutMs`, 4000 by default) or isn't in the catalog, the plain rules are used as if it were off.

Turn it on in `settings.json` (any field is optional):

```json
"costRouter": {
  "jevClassifier": { "enabled": true, "timeoutMs": 4000, "hardThreshold": 0.7, "planThreshold": 0.5, "hardTarget": "opus" }
}
```

or per run with `PI_COST_ROUTER_JEV=1` (`0` forces it off). `PI_COST_ROUTER_LOG=/path/jev.jsonl` appends one JSON line per classification (kind, probabilities, latency, cost, role) for tuning. `/router` shows whether it's on.

Measured on Dec 10, 2026 with the real key (8 sample first messages, the downstream model call intercepted so nothing else was billed):

| First message | Jev | P(routine/planning/hard) | Latency | Jev cost | Routed to |
|---|---|---|---|---|---|
| Rename the variable foo to bar in utils.ts | routine | 1 / 0 / 0 | 194 ms | $0.0000183 | Muse |
| Fix the typo in the README heading | routine | 1 / 0 / 0 | 171 ms | $0.0000182 | Muse |
| Add a unit test for the parseDate helper | routine | 1 / 0 / 0 | 162 ms | $0.0000183 | Muse |
| Where is the retry logic for failed HTTP requests implemented? | routine | 1 / 0 / 0 | 213 ms | $0.0000184 | Muse |
| Help me design the architecture for a multi-tenant billing system and break it into tickets | planning | 0 / 1 / 0 | 190 ms | $0.0000186 | Kimi |
| Plan the migration of our monolith to services: compare strangler-fig vs big-bang and propose phases | planning | 0 / 0.99 / 0.01 | 145 ms | $0.0000189 | Kimi |
| Intermittent deadlock under load in our connection pool; threads hang after a failover. Find the root cause. | hard | 0 / 0 / 1 | 161 ms | $0.0000191 | Opus |
| Audit our JWT refresh-token rotation for race conditions and token replay vulnerabilities, then propose a fix | hard | 0 / 0.01 / 0.99 | 197 ms | $0.0000187 | Opus |

A second run of the same 8 gave the same 8 labels (latency 145–253 ms over both runs). Cost is about USD 0.00002 per session. This is a small, hand-written sample: it shows the plumbing works and the labels were sensible, not that Jev is accurate on your real messages. Check `PI_COST_ROUTER_LOG` for a week before trusting `hard → Opus`; set `"hardTarget": "kimi"` if you never want a classifier to spend Opus money.

## Cost controls

1. **Limit on the OpenRouter key.** Keys have `limit` and `limit_reset` (`daily`, `weekly`, or `monthly`); when the limit is reached, OpenRouter returns 402. They're created/edited through the API with a *management key* ([docs](https://openrouter.ai/docs/guides/overview/auth/management-api-keys), [limits](https://openrouter.ai/docs/api-reference/limits)):
   ```bash
   curl https://openrouter.ai/api/v1/keys -H "Authorization: Bearer $OPENROUTER_MANAGEMENT_KEY" \
     -H "Content-Type: application/json" -d '{"name":"pi","limit":20,"limit_reset":"monthly"}'
   ```
   (Creating the key from the dashboard should also let you set a limit; I didn't verify that.) Check what's left with `GET https://openrouter.ai/api/v1/key`.
2. **Cache.** Opus charges 0.20 per M for cache reads vs. 4 for normal input. That's why the router doesn't switch models within a turn, and Pi sends session-affinity headers to OpenRouter by default. Enabled in `settings.json`: cache-miss and compaction-cost notices (`notices`). Pi also "warms" caches (`cacheWarming: "idle"` by default) when the model declares a cache lifetime.
3. **Cap output tokens.** Pi asks OpenRouter for each model's full output limit (131,072 tokens for Kimi) and OpenRouter checks that your *credit balance* can pay for that many tokens before it runs the request. On a key with plenty of credit this is invisible; on a nearly empty account Kimi/DeepSeek/Opus fail with `402 … can only afford N tokens` even for a one-word answer. If that happens, or you simply want a hard ceiling, add `"maxTokens"` to the model in `models.json`, e.g. `"moonshotai/kimi-k3.1-pro": { "maxTokens": 16384, "compat": { … } }` (`maxTokens` is a documented `modelOverrides` field; it worked in the live tests).
4. **`/session`** in Pi shows cost per model; if Opus shows up a lot, tune the rules.
5. Providers: I deliberately didn't use `:floor`/`:nitro` or `sort: "price"`. By default OpenRouter weighs effective price (including cache hit rate), speed, and reliability; forcing the cheapest can switch providers between turns and lose the cache. If you still want the cheapest, set `"sort": "price"` in `openRouterRouting` ([doc](https://openrouter.ai/docs/guides/routing/provider-selection)).

## Alternative without an extension: OpenRouter Auto Router

`openrouter/auto-code` (and `openrouter/auto`) picks a model and effort per request; you can restrict it with `allowed_models` and `cost_tier`, which can also be saved on your account's Routing page ([doc](https://openrouter.ai/docs/guides/routing/routers/auto-router)). It appears in OpenRouter's catalog, but **I didn't test it in Pi**, and I don't know whether Pi can send the plugin per request; and it doesn't let you say "Kimi for planning, Opus only if I ask". That's why I went with our own router.

## What was verified and what wasn't

**Live, with a real OpenRouter key (Dec 10, 2026), real Pi 1.9.0 in a scratch `HOME`:**

| Route | Result | Model that answered |
|---|---|---|
| Normal message | PASS | `meta/muse-ember-1.1:free` |
| `/skill:implement` | PASS | `meta/muse-ember-1.1:free` |
| `/cheap …` | PASS | `meta/muse-ember-1.1:free` |
| `#kimi` | PASS | `moonshotai/kimi-k3.1-pro` |
| `/skill:to-spec` | PASS | `moonshotai/kimi-k3.1-pro` |
| `#opus` (one tiny call) | PASS | `anthropic/claude-opus-5.5` |
| Fallback when Muse is rate-limited (429) | PASS | `deepseek/deepseek-v4.1-flash-1017` answered after Muse returned 429 |
| Error escalation: 4 failing `bash` calls | PASS | Muse ×2, then Kimi ×2, then Opus for the final answer |
| Jev classifier (8 messages, see above) | PASS | routed as in the table |
| Jev disabled by default / explicit rules win / timeout / unknown slug | PASS | rules used, no Jev call or fallback |

- Slugs and prices re-read from `GET /api/v1/models` on Dec 10: unchanged (Muse 1.1 still only `:free`).
- `openRouterRouting` is sent as the `provider` field and OpenRouter accepted it (checked on the wire: `{"data_collection":"deny","max_price":{…}}`).
- The Muse rate-limit fallback used a local proxy that returns a real-looking 429 for the Muse model and forwards everything else to OpenRouter; I did not exhaust the 50-requests-a-day free quota to trigger it for real.
- Unit test `tests/route-test.ts` (31 cases, no network): all pass. `settings.json` and `models.json` validate against Pi's schemas.
- `install.sh` copies everything, and the `subagent` extension loads and registers the `subagent` tool.

Not verified:
- Real quality of Muse's free tier with long tool-calling sessions, and its daily rate limit in practice.
- Whether 2 and 4 consecutive errors are good thresholds (they work mechanically).
- Whether the AI Hero `implement-spec`/`code-review` skills use the agents in `agents/` well (they rely on the "Skill tool" and Claude Code subagents; Pi reads the skill with `read`). Try it on a toy repo first.
- Whether Jev's labels hold up on your real first messages (see above).
- Prices change: check https://openrouter.ai/models before relying on them.

## Files

```
settings.json              default model, Ctrl+P models, cache notices, costRouter.jevClassifier toggle
models.json                OpenRouter routing per model (privacy and max price)
extensions/cost-router.ts  the router (virtual model router/auto)
agents/*.md                agents for the subagent extension (each with its model)
prompts/*.md               /opus /kimi /cheap /stuck
install.sh                 copies everything to ~/.pi/agent
tests/route-test.ts        unit test of the router rules, incl. Jev (npx tsx tests/route-test.ts)
```

Pi sources (repo `earendil-works/pi`, main branch as of Dec 9, 2026): `docs/virtual-models.md`, `docs/extensions.md`, `docs/settings.md`, `docs/models-configuration.md`, `docs/providers.md`, `examples/extensions/jev-router.ts`, `examples/extensions/subagent/`.
