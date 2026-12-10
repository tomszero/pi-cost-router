/**
 * cost-router: a virtual model, "router/auto", that picks the physical model for each request.
 *
 *   Plan       -> Kimi K3.1 Pro        (skills grill-with-docs, to-spec, to-tickets, wayfinder, ...)
 *   Execute    -> Muse Ember 1.1 / DeepSeek V4.1 Flash 1017 (default, the cheap one)
 *   Escalate   -> Claude Opus 5.5      (only if you ask for it, or if the agent gets stuck)
 *
 * Based on Pi's documented API: pi.registerVirtualModel() (docs/virtual-models.md)
 * and the examples/extensions/jev-router.ts example in the earendil-works/pi repo.
 *
 * Rules (in order):
 *  1. reason === "direct" (compaction, summaries)           -> cheap executor.
 *  2. reason === "retry"                                    -> same model that failed
 *                                                              (if it was overloaded, the other executor).
 *  3. reason === "user" (a new message from you):
 *       - "#opus" in the message, or a skill in ESCALATE_SKILLS -> Opus
 *       - a skill in PLAN_SKILLS, or "#plan"/"#kimi"            -> Kimi
 *       - "#cheap" / "#exec", or any other skill                -> executor (explicit; Jev does not override)
 *       - a pasted live key, "real customer data", or a production export -> paid DeepSeek
 *       - otherwise Muse, unless the optional Jev classifier is on
 *  4. reason === "continuation" (after tool calls)          -> stays on the turn's model,
 *       unless there are >= STUCK_AFTER_ERRORS consecutive tool errors (e.g. bash with exit != 0)
 *       since your last message: then it moves up to Opus for the rest of that turn.
 *       With >= KIMI_AFTER_ERRORS errors, a cheap executor moves up to Kimi (middle step) before Opus.
 *       DeepSeek only steps in as a fallback when Muse fails because it's overloaded or rate-limited (retries).
 *
 * Optional Jev classifier (OFF by default). When on, every user message that has no explicit skill
 * or tag and no privacy hit is classified with the 4-way prompt (muse / deepseek / kimi / opus).
 * Opus is used only when P(opus) >= opusThreshold (0.7); a lower "opus" answer goes to Kimi.
 * The message text is the only input: no context size, and no session summary (a one-line summary
 * of earlier turns is a possible later improvement). On error or timeout, fall back to Muse.
 * Explicit skills, tags, the privacy rule, and the error escalation always win.
 *
 * Switching models mid-session loses the prompt cache once (docs/virtual-models.md),
 * so the router stays on the same model for the whole turn and only changes when a new message arrives.
 *
 * Usage:  pi -e ./cost-router.ts --model router/auto     (or copy to ~/.pi/agent/extensions/)
 */

import { appendFileSync } from "node:fs";
import type { Api, Message, Model } from "@earendil-works/pi-ai";
import type { ExtensionAPI, ExtensionContext, ModelRoute, ModelRouteRequest } from "@earendil-works/pi-coding-agent";

// ---------------------------------------------------------------- configuration

const PROVIDER = "openrouter"; // Pi's physical provider
const MODELS = {
	plan: "moonshotai/kimi-k3.1-pro",
	// Free Muse slug: rate-limited. Check its data policy before sending data you cannot share.
	execPrimary: "meta/muse-ember-1.1:free",
	execSecondary: "deepseek/deepseek-v4.1-flash-1017",
	escalate: "anthropic/claude-opus-5.5",
} as const;

/** AI Hero skills that plan/design -> Kimi.
 *  research, triage, prototype, tdd, implement, diagnosing-bugs, code-review... stay on the cheap executor. */
const PLAN_SKILLS = new Set([
	"grill-with-docs",
	"grill-me",
	"grilling",
	"to-spec",
	"to-tickets",
	"wayfinder",
	"domain-modeling",
	"codebase-design",
]);

/** Skills that go straight to Opus (architecture / big review). Empty = Opus only with #opus or when stuck. */
const ESCALATE_SKILLS = new Set<string>(["improve-codebase-architecture"]);

/** Tool errors in the same turn before moving up a level. */
const KIMI_AFTER_ERRORS = 2; // cheap executor -> Kimi
const STUCK_AFTER_ERRORS = 4; // -> Opus

/** Reasoning level per role, based on the virtual level chosen with /thinking. */
const LEVELS = {
	low: { plan: "medium", exec: "minimal", escalate: "medium" },
	medium: { plan: "high", exec: "low", escalate: "high" },
	high: { plan: "high", exec: "medium", escalate: "xhigh" },
} as const;

/**
 * Optional Jev classifier. Turn it on in settings.json:
 *   "costRouter": { "jevClassifier": { "enabled": true } }
 * or with the env var PI_COST_ROUTER_JEV=1 (0 turns it off). Any field below can be overridden there.
 * Debug aid: set PI_COST_ROUTER_LOG=/path/file.jsonl to append one JSON line per classification.
 */
const JEV_DEFAULTS = {
	enabled: false,
	/** OpenRouter slug of the decision model (found via GET /api/v1/models?output_modalities=all). */
	model: "typesafe/jev-1.14",
	/** Give up and use Muse after this many ms. */
	timeoutMs: 4000,
	/** P(opus) required to select Opus. Below this, an "opus" answer goes to Kimi. */
	opusThreshold: 0.7,
};
type JevConfig = typeof JEV_DEFAULTS;

/**
 * Narrow privacy hits that must use the paid DeepSeek slug (models.json sets data_collection: deny).
 * Live key material, or the phrases "real customer/user data" and "production export".
 * Identifier names such as STRIPE_WEBHOOK_SECRET, CustomerAccount, or the word "password" do not match.
 */
const LIVE_SECRET =
	/\b(?:sk_live_|sk-live-|whsec_|sk-or-v1-|ghp_|github_pat_|xox[baprs]-)[A-Za-z0-9_\-]{8,}\b|\bAKIA[0-9A-Z]{16}\b/;
const SENSITIVE_PHRASE = /\breal (?:customer|user) data\b|\b(?:production|prod) exports?\b/;

function forcesPaidExecutor(text: string): boolean {
	return LIVE_SECRET.test(text) || SENSITIVE_PHRASE.test(text.toLowerCase());
}

// ---------------------------------------------------------------- types

type Role = "plan" | "execPrimary" | "execSecondary" | "escalate";
interface RouterState {
	role: Role;
	/** Index (in messages) of the user message the role was decided for. */
	userIndex: number;
	/** How the role was chosen, when it was not by the plain rules. */
	via?: "jev";
}
type Req = ModelRouteRequest<RouterState>;

// ---------------------------------------------------------------- helpers

function textOf(message: Message | undefined): string {
	if (!message || message.role !== "user") return "";
	const c = message.content;
	if (typeof c === "string") return c;
	return c.flatMap((b) => (b.type === "text" ? [b.text] : [])).join("\n");
}

function lastUserIndex(messages: readonly Message[]): number {
	return messages.findLastIndex((m) => m.role === "user");
}

/** Skill name if the message was expanded by /skill:name (format <skill name="...">). */
function skillNameOf(text: string): string | undefined {
	return text.match(/^<skill name="([^"]+)"/)?.[1];
}

/** Consecutive tool errors since the last user message (reset by a success). */
function consecutiveToolErrors(messages: readonly Message[], userIndex: number): number {
	let n = 0;
	for (const m of messages.slice(userIndex + 1)) {
		if (m.role !== "toolResult") continue;
		n = m.isError ? n + 1 : 0;
	}
	return n;
}

/** The plain rules. `explicit` is true when a skill or a #tag decided it (Jev never overrides those). */
function pickRoleForUserMessage(text: string): { role: Role; explicit: boolean } {
	const lower = text.toLowerCase();
	if (/(^|\s)#opus\b/.test(lower)) return { role: "escalate", explicit: true };
	const skill = skillNameOf(text);
	if (skill && ESCALATE_SKILLS.has(skill)) return { role: "escalate", explicit: true };
	if (/(^|\s)#(plan|kimi)\b/.test(lower)) return { role: "plan", explicit: true };
	if (skill && PLAN_SKILLS.has(skill)) return { role: "plan", explicit: true };
	if (/(^|\s)#(exec|cheap)\b/.test(lower)) return { role: "execPrimary", explicit: true };
	// Any other skill (implement, tdd, code-review...) is an explicit choice of the cheap executor.
	return { role: "execPrimary", explicit: skill !== undefined };
}

// ---------------------------------------------------------------- optional Jev classifier

function jevConfig(pi: ExtensionAPI): JevConfig {
	const fromSettings = ((pi.getSettings() as Record<string, any>)?.costRouter?.jevClassifier ?? {}) as Partial<JevConfig>;
	const cfg: JevConfig = { ...JEV_DEFAULTS, ...fromSettings };
	const env = process.env.PI_COST_ROUTER_JEV;
	if (env === "1") cfg.enabled = true;
	if (env === "0") cfg.enabled = false;
	return cfg;
}

/** Frozen 4-way prompt (eval strategy b4). Question name is `target`. Do not add context size or a session summary. */
const JEV_QUESTION = {
	type: "choice",
	instructions:
		"A developer sends this message to a coding agent. Pick the cheapest model that will very likely do the work correctly without a retry. Judge difficulty and risk, not message length.",
	criteria: {
		muse: "Small, local, low-risk work: typo, rename, small test, explain or locate code, run a command, simple flag or config, or a mechanical follow-up. A large session context does not matter when the message itself is mechanical.",
		deepseek:
			"Mechanical, repetitive work that will need dozens of agent requests (bulk edits over dozens of files, 'do the remaining N the same way'), OR any task involving real customer data, production secrets or credentials.",
		kimi: "Planning, design, architecture, specs, tickets; refactors or migrations across about 5+ files; debugging where the cause is not in the named file; reviewing a large diff; reasoning over a large session context (60k+ tokens).",
		opus: "Genuinely hard and costly if wrong: intermittent concurrency, race or deadlock bugs; security or crypto audits; risky production data migrations; money or ledger correctness; or the agent is stuck after repeated failed attempts. Context size alone is not a reason.",
	},
} as const;

function roleFromFourWay(probabilities: Record<string, number>, opusThreshold: number): Role {
	const order = ["muse", "deepseek", "kimi", "opus"] as const;
	let best: (typeof order)[number] = "muse";
	let bestP = -1;
	for (const name of order) {
		const p = probabilities[name] ?? 0;
		if (p > bestP) {
			best = name;
			bestP = p;
		}
	}
	if (best === "opus") return (probabilities.opus ?? 0) >= opusThreshold ? "escalate" : "plan";
	if (best === "kimi") return "plan";
	if (best === "deepseek") return "execSecondary";
	return "execPrimary";
}

interface JevOutcome {
	role: Role;
	kind: string;
	probabilities: Record<string, number>;
	ms: number;
	cost: number;
}

function logJev(entry: Record<string, unknown>) {
	const file = process.env.PI_COST_ROUTER_LOG;
	if (!file) return;
	try {
		appendFileSync(file, `${JSON.stringify({ ts: new Date().toISOString(), ...entry })}\n`);
	} catch {
		/* debug aid only */
	}
}

/** Ask Jev about this user message. Returns undefined on any failure, so the caller uses Muse. */
async function classifyMessage(cfg: JevConfig, request: Req, ctx: ExtensionContext, text: string): Promise<JevOutcome | undefined> {
	const started = Date.now();
	let timeoutHandle: ReturnType<typeof setTimeout> | undefined;
	try {
		const jev = ctx.modelRegistry.findOfType("classifier", PROVIDER, cfg.model);
		if (!jev) {
			logJev({ error: `classifier ${PROVIDER}/${cfg.model} not in catalog` });
			return undefined;
		}
		// A real timer (not AbortSignal.timeout, whose timer is unref'd) so the race below always settles.
		const timeout = new AbortController();
		const timer = new Promise<"timeout">((resolve) => {
			timeoutHandle = setTimeout(() => {
				timeout.abort();
				resolve("timeout");
			}, cfg.timeoutMs);
		});
		const signal = request.signal ? AbortSignal.any([request.signal, timeout.signal]) : timeout.signal;
		const result = await Promise.race([
			ctx.modelRegistry.classify(jev, { state: { message: text }, questions: { target: JEV_QUESTION } }, { signal }),
			timer,
		]);
		const ms = Date.now() - started;
		if (result === "timeout" || result.stopReason !== "stop") {
			logJev({ ms, error: result === "timeout" ? "timeout" : (result.errorMessage ?? result.stopReason) });
			return undefined;
		}
		const answer = result.answers.target;
		if (!answer || answer.type !== "choice") {
			logJev({ ms, error: "no choice answer" });
			return undefined;
		}
		const p = answer.probabilities;
		const role = roleFromFourWay(p, cfg.opusThreshold);
		const cost = result.usage?.cost?.total ?? 0;
		logJev({ ms, kind: answer.choice, probabilities: p, role, cost });
		return { role, kind: answer.choice, probabilities: p, ms, cost };
	} catch (err) {
		logJev({ ms: Date.now() - started, error: String(err) });
		return undefined;
	} finally {
		clearTimeout(timeoutHandle);
	}
}

function find(ctx: ExtensionContext, role: Role): Model<Api> {
	const id = role === "plan" ? MODELS.plan : role === "escalate" ? MODELS.escalate : role === "execSecondary" ? MODELS.execSecondary : MODELS.execPrimary;
	const model = ctx.modelRegistry.find(PROVIDER, id);
	if (model) return model;
	// If the model is unavailable (e.g. Muse without ":free" yet), fall back to the other executor instead of failing.
	if (role === "execPrimary") {
		const alt = ctx.modelRegistry.find(PROVIDER, MODELS.execSecondary);
		if (alt) return alt;
	}
	throw new Error(`cost-router: ${PROVIDER}/${id} is not in the catalog (is OPENROUTER_API_KEY set? did the slug change?)`);
}

function levelFor(request: Req, role: Role) {
	const table = LEVELS[(request.thinkingLevel as keyof typeof LEVELS) in LEVELS ? (request.thinkingLevel as keyof typeof LEVELS) : "medium"];
	return role === "plan" ? table.plan : role === "escalate" ? table.escalate : table.exec;
}

function route(request: Req, ctx: ExtensionContext, role: Role, userIndex: number, via?: "jev"): ModelRoute<RouterState> {
	const state: RouterState = via ? { role, userIndex, via } : { role, userIndex };
	const same = request.state && request.state.role === role && request.state.userIndex === userIndex && request.state.via === via;
	return { model: find(ctx, role), thinkingLevel: levelFor(request, role), state: same ? request.state : state };
}

// ---------------------------------------------------------------- extension

export default function (pi: ExtensionAPI) {
	pi.registerVirtualModel<RouterState>({
		provider: "router",
		id: "auto",
		name: "Auto (Kimi plans / Muse+DeepSeek execute / Opus escalates)",
		thinkingLevels: ["low", "medium", "high"],
		contextWindow: 1_000_000,
		maxTokens: 128_000,
		async route(request, ctx) {
			const userIndex = lastUserIndex(request.messages);

			// 1. Requests outside the loop (compaction, summaries): the cheapest option.
			if (request.reason === "direct") return route(request, ctx, "execPrimary", userIndex);

			// 2. Retry: same model; if it was overloaded/rate-limited, the other executor.
			if (request.reason === "retry") {
				const st = request.state;
				const err = request.failed?.message.errorMessage?.toLowerCase() ?? "";
				const transient = /overload|rate.?limit|429|503|529|unavailable|capacity/.test(err);
				if (st?.role === "execPrimary" && transient) return route(request, ctx, "execSecondary", st.userIndex);
				if (st?.role === "execSecondary" && transient) return route(request, ctx, "execPrimary", st.userIndex);
				if (st) return route(request, ctx, st.role, st.userIndex);
			}

			// 3. New user message: decide the role.
			if (request.reason === "user" || !request.state || request.state.userIndex !== userIndex) {
				const text = textOf(request.messages[userIndex]);
				const picked = pickRoleForUserMessage(text);
				if (picked.explicit) return route(request, ctx, picked.role, userIndex);
				// Narrow privacy rule: paid DeepSeek, and do not send the text to Jev.
				if (forcesPaidExecutor(text)) return route(request, ctx, "execSecondary", userIndex);
				const cfg = jevConfig(pi);
				if (cfg.enabled && request.reason === "user") {
					const jev = await classifyMessage(cfg, request, ctx, text);
					if (jev) return route(request, ctx, jev.role, userIndex, "jev");
					return route(request, ctx, "execPrimary", userIndex);
				}
				return route(request, ctx, picked.role, userIndex);
			}

			// 4. Continuation (after tool calls): stay put, unless the agent is stuck.
			const st = request.state;
			const errors = consecutiveToolErrors(request.messages, userIndex);
			if (st.role !== "escalate" && errors >= STUCK_AFTER_ERRORS) return route(request, ctx, "escalate", userIndex);
			if ((st.role === "execPrimary" || st.role === "execSecondary") && errors >= KIMI_AFTER_ERRORS) return route(request, ctx, "plan", userIndex);
			return route(request, ctx, st.role, userIndex);
		},
	});

	// Command to see the active rules without reading the code.
	pi.registerCommand("router", {
		description: "Show which model cost-router uses for each role",
		handler: async (_args, ctx) => {
			ctx.ui.notify(
				[
					`plan:      ${PROVIDER}/${MODELS.plan}`,
					`execute:   ${PROVIDER}/${MODELS.execPrimary}  (fallback: ${MODELS.execSecondary})`,
					`escalate:  ${PROVIDER}/${MODELS.escalate}`,
					`Tags in your message: #opus  #kimi (or #plan)  #exec`,
					`After ${KIMI_AFTER_ERRORS} consecutive tool errors it moves up to Kimi; after ${STUCK_AFTER_ERRORS}, to Opus.`,
					`Jev 4-way (${JEV_DEFAULTS.model}): ${jevConfig(pi).enabled ? "ON" : "off"} (every user message; Opus only if P>=${jevConfig(pi).opusThreshold})`,
				].join("\n"),
				"info",
			);
		},
	});
}
