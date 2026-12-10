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
 * Clasificador opcional del primer mensaje (DESACTIVADO por defecto; ver JEV_DEFAULTS y el README): si se activa,
 * el primer mensaje de usuario de una sesión que NO active ninguna regla explícita (ni skill ni #etiqueta) lo
 * clasifica TypeSafe Jev 1.14 (slug de OpenRouter typesafe/jev-1.14) como routine / planning / hard, y eso elige
 * Muse / Kimi / Opus. Las reglas explícitas y la escalada por errores siempre ganan. Si Jev falla o tarda
 * demasiado, se usan las reglas de arriba.
 *
 * Cambiar de modelo a mitad de sesión pierde el caché de prompt una vez (docs/virtual-models.md),
 * por eso el router se queda en el mismo modelo durante todo el turno y solo cambia al llegar un mensaje nuevo.
 *
 * Uso:  pi -e ./cost-router.ts --model router/auto     (o copiar a ~/.pi/agent/extensions/)
 */

import { appendFileSync } from "node:fs";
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

/**
 * Clasificador Jev opcional del primer mensaje. Se activa en settings.json:
 *   "costRouter": { "jevClassifier": { "enabled": true } }
 * o con la variable de entorno PI_COST_ROUTER_JEV=1 (0 lo apaga). Cualquier campo de abajo se puede cambiar ahí.
 * Ayuda de depuración: PI_COST_ROUTER_LOG=/ruta/archivo.jsonl agrega una línea JSON por clasificación.
 */
const JEV_DEFAULTS = {
	enabled: false,
	/** Slug de OpenRouter del modelo de decisión (sale de GET /api/v1/models?output_modalities=all). */
	model: "typesafe/jev-1.14",
	/** Si tarda más de estos ms, se rinde y usa las reglas simples. */
	timeoutMs: 4000,
	/** P(hard) necesaria para ir a hardTarget. Por debajo, "hard" cae a Kimi. */
	hardThreshold: 0.7,
	/** P(planning) necesaria para ir a Kimi. */
	planThreshold: 0.5,
	/** A dónde va "hard": "opus" (por defecto) o "kimi" si no quieres que un clasificador gaste Opus. */
	hardTarget: "opus" as "opus" | "kimi",
};
type JevConfig = typeof JEV_DEFAULTS;

// ---------------------------------------------------------------- tipos

type Role = "plan" | "execPrimary" | "execSecondary" | "escalate";
interface RouterState {
	role: Role;
	/** Índice (en messages) del mensaje de usuario para el que se decidió el rol. */
	userIndex: number;
	/** Cómo se eligió el rol, cuando no fue por las reglas simples. */
	via?: "jev";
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

/** Las reglas simples. `explicit` es true cuando decidió una skill o una #etiqueta (Jev nunca las pisa). */
function pickRoleForUserMessage(text: string): { role: Role; explicit: boolean } {
	const lower = text.toLowerCase();
	if (/(^|\s)#opus\b/.test(lower)) return { role: "escalate", explicit: true };
	const skill = skillNameOf(text);
	if (skill && ESCALATE_SKILLS.has(skill)) return { role: "escalate", explicit: true };
	if (/(^|\s)#(plan|kimi)\b/.test(lower)) return { role: "plan", explicit: true };
	if (skill && PLAN_SKILLS.has(skill)) return { role: "plan", explicit: true };
	if (/(^|\s)#(exec|cheap)\b/.test(lower)) return { role: "execPrimary", explicit: true };
	// Cualquier otra skill (implement, tdd, code-review...) es una elección explícita del ejecutor barato.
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

const JEV_QUESTION = {
	type: "choice",
	instructions:
		"A developer starts a coding-agent session with this first message. What kind of work does it ask for? " +
		"Judge the difficulty and the thinking needed, not the length of the message.",
	criteria: {
		routine: "Trivial or normal change: small fix, rename, add a test, simple feature, explain or locate code, run a command",
		planning: "Planning, design, architecture, writing a spec or tickets, comparing approaches, scoping a large piece of work",
		hard: "Genuinely hard: subtle cross-cutting bug, concurrency, security-sensitive change, deep root-cause debugging, risky migration",
	},
} as const;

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
		/* solo ayuda de depuración */
	}
}

/** Pregunta a Jev por el primer mensaje. Devuelve undefined ante cualquier falla, y el llamador usa las reglas simples. */
async function classifyFirstMessage(cfg: JevConfig, request: Req, ctx: ExtensionContext, text: string): Promise<JevOutcome | undefined> {
	const started = Date.now();
	let timeoutHandle: ReturnType<typeof setTimeout> | undefined;
	try {
		const jev = ctx.modelRegistry.findOfType("classifier", PROVIDER, cfg.model);
		if (!jev) {
			logJev({ error: `classifier ${PROVIDER}/${cfg.model} not in catalog` });
			return undefined;
		}
		// Un temporizador real (no AbortSignal.timeout, cuyo timer es unref) para que la carrera de abajo siempre termine.
		const timeout = new AbortController();
		const timer = new Promise<"timeout">((resolve) => {
			timeoutHandle = setTimeout(() => {
				timeout.abort();
				resolve("timeout");
			}, cfg.timeoutMs);
		});
		const signal = request.signal ? AbortSignal.any([request.signal, timeout.signal]) : timeout.signal;
		const result = await Promise.race([
			ctx.modelRegistry.classify(jev, { state: { message: text.slice(0, 4000) }, questions: { kind: JEV_QUESTION } }, { signal }),
			timer,
		]);
		const ms = Date.now() - started;
		if (result === "timeout" || result.stopReason !== "stop") {
			logJev({ ms, error: result === "timeout" ? "timeout" : (result.errorMessage ?? result.stopReason) });
			return undefined;
		}
		const answer = result.answers.kind;
		if (!answer || answer.type !== "choice") {
			logJev({ ms, error: "no choice answer" });
			return undefined;
		}
		const p = answer.probabilities;
		let role: Role = "execPrimary";
		if ((p.hard ?? 0) >= cfg.hardThreshold) role = cfg.hardTarget === "opus" ? "escalate" : "plan";
		else if ((p.planning ?? 0) >= cfg.planThreshold || (p.hard ?? 0) >= cfg.planThreshold) role = "plan";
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

function route(request: Req, ctx: ExtensionContext, role: Role, userIndex: number, via?: "jev"): ModelRoute<RouterState> {
	const state: RouterState = via ? { role, userIndex, via } : { role, userIndex };
	const same = request.state && request.state.role === role && request.state.userIndex === userIndex && request.state.via === via;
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
		async route(request, ctx) {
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
				const text = textOf(request.messages[userIndex]);
				const picked = pickRoleForUserMessage(text);
				// Jev opcional: solo el primer mensaje de usuario de la sesión, y solo si no aplica ninguna regla explícita.
				const isFirstMessage = !request.state && request.messages.filter((m) => m.role === "user").length === 1;
				if (!picked.explicit && isFirstMessage && request.reason === "user") {
					const cfg = jevConfig(pi);
					if (cfg.enabled) {
						const jev = await classifyFirstMessage(cfg, request, ctx, text);
						if (jev) return route(request, ctx, jev.role, userIndex, "jev");
					}
				}
				return route(request, ctx, picked.role, userIndex);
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
					`Clasificador Jev del primer mensaje (${JEV_DEFAULTS.model}): ${jevConfig(pi).enabled ? "ACTIVO" : "apagado"}`,
				].join("\n"),
				"info",
			);
		},
	});
}
