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
 *       - "#cheap" / "#exec" or anything else                   -> executor
 *  4. reason === "continuation" (after tool calls)          -> stays on the turn's model,
 *       unless there are >= STUCK_AFTER_ERRORS consecutive tool errors (e.g. bash with exit != 0)
 *       since your last message: then it moves up to Opus for the rest of that turn.
 *       With >= KIMI_AFTER_ERRORS errors, a cheap executor moves up to Kimi (middle step) before Opus.
 *       DeepSeek only steps in as a fallback when Muse fails because it's overloaded or rate-limited (retries).
 *
 * Switching models mid-session loses the prompt cache once (docs/virtual-models.md),
 * so the router stays on the same model for the whole turn and only changes when a new message arrives.
 *
 * Usage:  pi -e ./cost-router.ts --model router/auto     (or copy to ~/.pi/agent/extensions/)
 */

import type { Api, Message, Model } from "@earendil-works/pi-ai";
import type { ExtensionAPI, ExtensionContext, ModelRoute, ModelRouteRequest } from "@earendil-works/pi-coding-agent";

// ---------------------------------------------------------------- configuration

const PROVIDER = "openrouter"; // Pi's physical provider
const MODELS = {
	plan: "moonshotai/kimi-k3.1-pro",
	// As of Dec 9, 2026, Muse Ember 1.1 only exists as ":free" on OpenRouter (rate-limited; check its data policy).
	execPrimary: "meta/muse-ember-1.1:free",
	execSecondary: "deepseek/deepseek-v4.1-flash-1017",
	escalate: "anthropic/claude-opus-5.5",
} as const;

/** AI Hero skills that plan/design (names verified in mattpocock/skills) -> Kimi.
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

// ---------------------------------------------------------------- types

type Role = "plan" | "execPrimary" | "execSecondary" | "escalate";
interface RouterState {
	role: Role;
	/** Index (in messages) of the user message the role was decided for. */
	userIndex: number;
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

function pickRoleForUserMessage(text: string): Role {
	const lower = text.toLowerCase();
	if (/(^|\s)#opus\b/.test(lower)) return "escalate";
	const skill = skillNameOf(text);
	if (skill && ESCALATE_SKILLS.has(skill)) return "escalate";
	if (/(^|\s)#(plan|kimi)\b/.test(lower)) return "plan";
	if (skill && PLAN_SKILLS.has(skill)) return "plan";
	if (/(^|\s)#(exec|cheap)\b/.test(lower)) return "execPrimary";
	return "execPrimary";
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

function route(request: Req, ctx: ExtensionContext, role: Role, userIndex: number): ModelRoute<RouterState> {
	const state: RouterState = { role, userIndex };
	const same = request.state && request.state.role === role && request.state.userIndex === userIndex;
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
		route(request, ctx) {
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
				return route(request, ctx, pickRoleForUserMessage(textOf(request.messages[userIndex])), userIndex);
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
				].join("\n"),
				"info",
			);
		},
	});
}
