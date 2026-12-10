# Pi + OpenRouter: a setup that keeps costs down (Kimi plans, Muse/DeepSeek execute, Opus only when needed)

**Spanish version:** [es/README.md](es/README.md)

Tested with Pi 1.9.0 (`@earendil-works/pi-coding-agent`) on Dec 9, 2026, Caracas time. What was and wasn't tested is listed at the end.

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

If you already had a `settings.json`, merge by hand: `defaultProvider: "router"`, `defaultModel: "auto"`, `enabledModels` and `modelThinkingLevels` from `settings.json`. `Ctrl+P` cycles through the 5 models in `enabledModels`; so do `/model` and `/scoped-models`.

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

## Cost controls

1. **Limit on the OpenRouter key.** Keys have `limit` and `limit_reset` (`daily`, `weekly`, or `monthly`); when the limit is reached, OpenRouter returns 402. They're created/edited through the API with a *management key* ([docs](https://openrouter.ai/docs/guides/overview/auth/management-api-keys), [limits](https://openrouter.ai/docs/api-reference/limits)):
   ```bash
   curl https://openrouter.ai/api/v1/keys -H "Authorization: Bearer $OPENROUTER_MANAGEMENT_KEY" \
     -H "Content-Type: application/json" -d '{"name":"pi","limit":20,"limit_reset":"monthly"}'
   ```
   (Creating the key from the dashboard should also let you set a limit; I didn't verify that.) Check what's left with `GET https://openrouter.ai/api/v1/key`.
2. **Cache.** Opus charges 0.20 per M for cache reads vs. 4 for normal input. That's why the router doesn't switch models within a turn, and Pi sends session-affinity headers to OpenRouter by default. Enabled in `settings.json`: cache-miss and compaction-cost notices (`notices`). Pi also "warms" caches (`cacheWarming: "idle"` by default) when the model declares a cache lifetime.
3. **`/session`** in Pi shows cost per model; if Opus shows up a lot, tune the rules.
4. Providers: I deliberately didn't use `:floor`/`:nitro` or `sort: "price"`. By default OpenRouter weighs effective price (including cache hit rate), speed, and reliability; forcing the cheapest can switch providers between turns and lose the cache. If you still want the cheapest, set `"sort": "price"` in `openRouterRouting` ([doc](https://openrouter.ai/docs/guides/routing/provider-selection)).

## Alternative without an extension: OpenRouter Auto Router

`openrouter/auto-code` (and `openrouter/auto`) picks a model and effort per request; you can restrict it with `allowed_models` and `cost_tier`, which can also be saved on your account's Routing page ([doc](https://openrouter.ai/docs/guides/routing/routers/auto-router)). It appears in OpenRouter's catalog, but **I didn't test it in Pi**, and I don't know whether Pi can send the plugin per request; and it doesn't let you say "Kimi for planning, Opus only if I ask". That's why I went with our own router.

## What was verified and what wasn't

Verified in real Pi 1.9.0, with a fake key (the request reaches OpenRouter and returns 401, which is enough to see which model was chosen):
- `settings.json` and `models.json` validate against Pi's official schemas.
- The extension loads, `router/auto` shows up in the model list, and it's the default model from `settings.json`.
- Normal message → Muse; `/skill:to-spec` → Kimi; `/skill:implement` → Muse; `/skill:improve-codebase-architecture`, `/opus`, `/stuck` → Opus; `/kimi` → Kimi; `/cheap` → Muse. Per-role reasoning levels are correct.
- The 4 slugs exist in Pi's catalog and accept suffixes (`…:free:low` is read as `:free` + level `low`).
- `install.sh` copies everything, and the `subagent` extension loads and registers the `subagent` tool. The error-escalation rules were tested with a unit test (`tests/route-test.ts`).

Not verified (needs your real key):
- Real model responses, how well free Muse handles tool calling, and its rate limit.
- Whether 2 and 4 consecutive errors is a good threshold; that a `bash` with exit ≠ 0 counts as a tool error is visible in Pi's code (`bash.ts` throws an error) but wasn't run live.
- Whether the AI Hero `implement-spec`/`code-review` skills use the agents in `agents/` well (they rely on the "Skill tool" and Claude Code subagents; Pi reads the skill with `read`). Try it on a toy repo first.
- `data_collection: "deny"` and `max_price` on the three models (valid fields in Pi's schema and in OpenRouter's docs, no real request).
- Prices change: check https://openrouter.ai/models before relying on them.

## Files

```
settings.json              default model, Ctrl+P models, cache notices
models.json                OpenRouter routing per model (privacy and max price)
extensions/cost-router.ts  the router (virtual model router/auto)
agents/*.md                agents for the subagent extension (each with its model)
prompts/*.md               /opus /kimi /cheap /stuck
install.sh                 copies everything to ~/.pi/agent
tests/route-test.ts        unit test of the router rules (npx tsx tests/route-test.ts)
```

Pi sources (repo `earendil-works/pi`, main branch as of Dec 9, 2026): `docs/virtual-models.md`, `docs/extensions.md`, `docs/settings.md`, `docs/models-configuration.md`, `docs/providers.md`, `examples/extensions/jev-router.ts`, `examples/extensions/subagent/`.
