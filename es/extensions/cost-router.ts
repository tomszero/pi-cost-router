/**
 * cost-router: modelo virtual "router/auto" que elige el modelo físico en cada solicitud.
 *
 *   Planificar  -> Kimi K3.1 Pro        (skills grill-with-docs, to-spec, to-tickets, wayfinder, ...)
 *   Ejecutar    -> Muse Ember 1.1 / DeepSeek V4.1 Flash 1017 (por defecto, lo barato)
 *   Escalar     -> Claude Opus 5.5      (solo si lo pides, o si el agente se atasca)
 *
 * Basado en la API documentada de Pi: pi.registerVirtualModel() (docs/virtual-models.md)
 * y en el ejemplo examples/extensions/jev-router.ts del repo earendil-works/pi.
 *
 * Reglas (en orden):
 *  1. reason === "direct" (compactación, resúmenes)         -> ejecutor barato.
 *  2. reason === "retry"                                    -> mismo modelo que falló
 *                                                              (si fue por sobrecarga, el otro ejecutor).
 *  3. reason === "user" (mensaje nuevo tuyo):
 *       - "#opus" en el mensaje, o skill de ESCALATE_SKILLS -> Opus
 *       - skill de PLAN_SKILLS, o "#plan"/"#kimi"           -> Kimi
 *       - "#cheap" / "#exec" o cualquier otra cosa          -> ejecutor
 *  4. reason === "continuation" (después de herramientas)   -> se queda en el modelo del turno,
 *       salvo que haya >= STUCK_AFTER_ERRORS errores seguidos de herramientas (ej. bash con exit != 0)
 *       desde tu último mensaje: ahí sube a Opus para el resto de ese turno.
 *       Con >= KIMI_AFTER_ERRORS errores, un ejecutor barato sube a Kimi (paso intermedio) antes de Opus.
 *       DeepSeek solo entra como respaldo cuando Muse falla por sobrecarga/límite de tasa (reintentos).
 *
 * Cambiar de modelo a mitad de sesión pierde el caché de prompt una vez (docs/virtual-models.md),
 * por eso el router se queda en el mismo modelo durante todo el turno y solo cambia al llegar un mensaje nuevo.
 *
 * Uso:  pi -e ./cost-router.ts --model router/auto     (o copiar a ~/.pi/agent/extensions/)
 */

import type { Api, Message, Model } from "@earendil-works/pi-ai";
import type { ExtensionAPI, ExtensionContext, ModelRoute, ModelRouteRequest } from "@earendil-works/pi-coding-agent";

// ---------------------------------------------------------------- configuración

const PROVIDER = "openrouter"; // proveedor físico de Pi
const MODELS = {
	plan: "moonshotai/kimi-k3.1-pro",
	// Muse Ember 1.1 solo existe como ":free" en OpenRouter al 9-dic-2026 (límite de tasa; revisa la política de datos).
	execPrimary: "meta/muse-ember-1.1:free",
	execSecondary: "deepseek/deepseek-v4.1-flash-1017",
	escalate: "anthropic/claude-opus-5.5",
} as const;

/** Skills de AI Hero que planifican/diseñan (nombres verificados en mattpocock/skills) -> Kimi.
 *  research, triage, prototype, tdd, implement, diagnosing-bugs, code-review... se quedan en el ejecutor barato. */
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

/** Skills que van directo a Opus (arquitectura / revisión grande). Vacío = Opus solo con #opus o al atascarse. */
const ESCALATE_SKILLS = new Set<string>(["improve-codebase-architecture"]);

/** Errores de herramientas en el mismo turno antes de subir de nivel. */
const KIMI_AFTER_ERRORS = 2; // ejecutor barato -> Kimi
const STUCK_AFTER_ERRORS = 4; // -> Opus

/** Nivel de razonamiento por rol según el nivel virtual elegido con /thinking. */
const LEVELS = {
	low: { plan: "medium", exec: "minimal", escalate: "medium" },
	medium: { plan: "high", exec: "low", escalate: "high" },
	high: { plan: "high", exec: "medium", escalate: "xhigh" },
} as const;

// ---------------------------------------------------------------- tipos

type Role = "plan" | "execPrimary" | "execSecondary" | "escalate";
interface RouterState {
	role: Role;
	/** Índice (en messages) del mensaje de usuario para el que se decidió el rol. */
	userIndex: number;
}
type Req = ModelRouteRequest<RouterState>;

// ---------------------------------------------------------------- utilidades

function textOf(message: Message | undefined): string {
	if (!message || message.role !== "user") return "";
	const c = message.content;
	if (typeof c === "string") return c;
	return c.flatMap((b) => (b.type === "text" ? [b.text] : [])).join("\n");
}

function lastUserIndex(messages: readonly Message[]): number {
	return messages.findLastIndex((m) => m.role === "user");
}

/** Nombre de la skill si el mensaje fue expandido por /skill:nombre (formato <skill name="...">). */
function skillNameOf(text: string): string | undefined {
	return text.match(/^<skill name="([^"]+)"/)?.[1];
}

/** Errores consecutivos de herramientas desde el último mensaje de usuario (se reinicia con un éxito). */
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
	// Si el modelo no está disponible (p. ej. Muse sin ":free" aún), cae al otro ejecutor en vez de fallar.
	if (role === "execPrimary") {
		const alt = ctx.modelRegistry.find(PROVIDER, MODELS.execSecondary);
		if (alt) return alt;
	}
	throw new Error(`cost-router: ${PROVIDER}/${id} no está en el catálogo (¿OPENROUTER_API_KEY configurada? ¿slug cambió?)`);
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

// ---------------------------------------------------------------- extensión

export default function (pi: ExtensionAPI) {
	pi.registerVirtualModel<RouterState>({
		provider: "router",
		id: "auto",
		name: "Auto (Kimi plan / Muse+DeepSeek ejecuta / Opus escala)",
		thinkingLevels: ["low", "medium", "high"],
		contextWindow: 1_000_000,
		maxTokens: 128_000,
		route(request, ctx) {
			const userIndex = lastUserIndex(request.messages);

			// 1. Solicitudes fuera del bucle (compactación, resúmenes): lo más barato.
			if (request.reason === "direct") return route(request, ctx, "execPrimary", userIndex);

			// 2. Reintento: mismo modelo; si fue por sobrecarga/límite de tasa, el otro ejecutor.
			if (request.reason === "retry") {
				const st = request.state;
				const err = request.failed?.message.errorMessage?.toLowerCase() ?? "";
				const transient = /overload|rate.?limit|429|503|529|unavailable|capacity/.test(err);
				if (st?.role === "execPrimary" && transient) return route(request, ctx, "execSecondary", st.userIndex);
				if (st?.role === "execSecondary" && transient) return route(request, ctx, "execPrimary", st.userIndex);
				if (st) return route(request, ctx, st.role, st.userIndex);
			}

			// 3. Mensaje nuevo del usuario: decidir el rol.
			if (request.reason === "user" || !request.state || request.state.userIndex !== userIndex) {
				return route(request, ctx, pickRoleForUserMessage(textOf(request.messages[userIndex])), userIndex);
			}

			// 4. Continuación (tras herramientas): quedarse, salvo que el agente esté atascado.
			const st = request.state;
			const errors = consecutiveToolErrors(request.messages, userIndex);
			if (st.role !== "escalate" && errors >= STUCK_AFTER_ERRORS) return route(request, ctx, "escalate", userIndex);
			if ((st.role === "execPrimary" || st.role === "execSecondary") && errors >= KIMI_AFTER_ERRORS) return route(request, ctx, "plan", userIndex);
			return route(request, ctx, st.role, userIndex);
		},
	});

	// Comando para ver las reglas activas sin leer el código.
	pi.registerCommand("router", {
		description: "Muestra qué modelo usa cost-router para cada rol",
		handler: async (_args, ctx) => {
			ctx.ui.notify(
				[
					`plan:      ${PROVIDER}/${MODELS.plan}`,
					`ejecuta:   ${PROVIDER}/${MODELS.execPrimary}  (respaldo: ${MODELS.execSecondary})`,
					`escala:    ${PROVIDER}/${MODELS.escalate}`,
					`Etiquetas en tu mensaje: #opus  #kimi (o #plan)  #exec`,
					`Con ${KIMI_AFTER_ERRORS} errores seguidos de herramientas sube a Kimi; con ${STUCK_AFTER_ERRORS}, a Opus.`,
				].join("\n"),
				"info",
			);
		},
	});
}
