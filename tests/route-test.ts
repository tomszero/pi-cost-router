// Unit test of the router rules (no network). Run: npx tsx tests/route-test.ts
import ext from "../extensions/cost-router.ts";

const KIMI = "moonshotai/kimi-k3.1-pro";
const MUSE = "meta/muse-ember-1.1:free";
const DEEPSEEK = "deepseek/deepseek-v4.1-flash-1017";
const OPUS = "anthropic/claude-opus-5.5";

let settings: any = {};
let def: any;
ext({ registerVirtualModel: (d: any) => (def = d), registerCommand: () => {}, getSettings: () => settings } as any);

let classifyImpl: (model: any, context: any, opts: any) => Promise<any> = async () => ({ stopReason: "error", errorMessage: "unset" });
let classifyCalls = 0;
const ctx: any = {
	modelRegistry: {
		find: (provider: string, id: string) => ({ provider, id }),
		findOfType: (_t: string, provider: string, id: string) => ({ provider, id }),
		classify: (m: any, c: any, o: any) => {
			classifyCalls++;
			return classifyImpl(m, c, o);
		},
	},
};
const jev = (probabilities: Record<string, number>, choice?: string) => async () => ({
	stopReason: "stop",
	answers: { kind: { type: "choice", choice: choice ?? Object.entries(probabilities).sort((a, b) => b[1] - a[1])[0][0], probabilities, confidence: 1 } },
	usage: { cost: { total: 0.00002 } },
});

const u = (t: string) => ({ role: "user", content: t });
const tr = (e: boolean) => ({ role: "toolResult", isError: e, toolName: "bash", content: [] });
const skill = (name: string, rest = "x") => u(`<skill name="${name}" location="x">\nbody\n</skill>\n\n${rest}`);

async function r(reason: string, messages: any[], state?: any, extra: any = {}) {
	const x = await def.route({ thinkingLevel: "medium", reason, messages, state, ...extra }, ctx);
	return { id: x.model.id as string, level: x.thinkingLevel as string, state: x.state };
}

let failures = 0;
async function check(name: string, run: () => Promise<{ id: string; state?: any }>, want: string, calls?: number) {
	const before = classifyCalls;
	const g = await run();
	const callsMade = classifyCalls - before;
	const ok = g.id === want && (calls === undefined || callsMade === calls);
	if (!ok) failures++;
	console.log(`${ok ? "PASS" : "FAIL"}  ${name}  -> ${g.id}${calls !== undefined ? `  (classifier calls: ${callsMade})` : ""}${ok ? "" : `   WANTED ${want}${calls !== undefined ? ` / ${calls} calls` : ""}`}`);
}

async function main() {
	// ---- plain rules (Jev off, the default)
	await check("to-spec skill -> Kimi", () => r("user", [skill("to-spec", "hello")]), KIMI);
	await check("normal message -> Muse", () => r("user", [u("implement ticket 3")]), MUSE);
	await check("#opus -> Opus", () => r("user", [u("fix this #opus")]), OPUS);
	await check("improve-codebase-architecture -> Opus", () => r("user", [skill("improve-codebase-architecture", "")]), OPUS);
	await check("#kimi -> Kimi", () => r("user", [u("x #kimi")]), KIMI);
	await check("#cheap/#exec -> Muse", () => r("user", [u("x #exec")]), MUSE);
	await check("2 tool errors -> Kimi", () => r("continuation", [u("fix bug"), tr(true), tr(true)], { role: "execPrimary", userIndex: 0 }), KIMI);
	await check("4 tool errors -> Opus", () => r("continuation", [u("fix bug"), tr(true), tr(true), tr(true), tr(true)], { role: "execSecondary", userIndex: 0 }), OPUS);
	await check("a success resets the count -> stays on DeepSeek", () => r("continuation", [u("x"), tr(true), tr(true), tr(true), tr(false), tr(true)], { role: "execSecondary", userIndex: 0 }), DEEPSEEK);
	await check("429 on Muse -> DeepSeek", () => r("retry", [u("x")], { role: "execPrimary", userIndex: 0 }, { failed: { message: { errorMessage: "429 rate limit" } } }), DEEPSEEK);
	await check("direct (compaction) -> Muse", () => r("direct", [u("x")]), MUSE);

	// ---- Jev classifier: OFF by default
	classifyImpl = jev({ routine: 0, planning: 1, hard: 0 });
	await check("Jev off (default): planning message -> Muse, no classifier call", () => r("user", [u("design the architecture")]), MUSE, 0);

	// ---- Jev classifier: ON
	settings = { costRouter: { jevClassifier: { enabled: true } } };
	const first = [u("design the architecture of billing")];
	classifyImpl = jev({ routine: 1, planning: 0, hard: 0 });
	await check("Jev routine -> Muse", () => r("user", first), MUSE, 1);
	classifyImpl = jev({ routine: 0, planning: 1, hard: 0 });
	await check("Jev planning -> Kimi", () => r("user", first), KIMI, 1);
	classifyImpl = jev({ routine: 0, planning: 0, hard: 1 });
	await check("Jev hard -> Opus", () => r("user", first), OPUS, 1);
	classifyImpl = jev({ routine: 0.2, planning: 0.2, hard: 0.6 });
	await check("Jev hard below threshold 0.7 but >= 0.5 -> Kimi", () => r("user", first), KIMI, 1);
	classifyImpl = jev({ routine: 0.5, planning: 0.3, hard: 0.2 });
	await check("Jev unsure -> Muse", () => r("user", first), MUSE, 1);
	settings = { costRouter: { jevClassifier: { enabled: true, hardTarget: "kimi" } } };
	classifyImpl = jev({ routine: 0, planning: 0, hard: 1 });
	await check("Jev hard with hardTarget=kimi -> Kimi", () => r("user", first), KIMI, 1);
	settings = { costRouter: { jevClassifier: { enabled: true } } };

	// explicit rules always win and never call Jev
	classifyImpl = jev({ routine: 0, planning: 0, hard: 1 });
	await check("explicit #exec beats Jev(hard)", () => r("user", [u("x #exec")]), MUSE, 0);
	await check("explicit skill implement beats Jev(hard)", () => r("user", [skill("implement", "")]), MUSE, 0);
	classifyImpl = jev({ routine: 1, planning: 0, hard: 0 });
	await check("explicit skill to-spec beats Jev(routine)", () => r("user", [skill("to-spec", "")]), KIMI, 0);
	await check("explicit #opus beats Jev(routine)", () => r("user", [u("x #opus")]), OPUS, 0);
	// only the first message of a session
	await check("second user message is not classified", () => r("user", [u("a"), { role: "assistant", content: [] }, u("design stuff")]), MUSE, 0);
	await check("existing state (resumed session) is not classified", () => r("user", first, { role: "execPrimary", userIndex: 0 }), MUSE, 0);
	// error escalation still wins over Jev's choice
	classifyImpl = jev({ routine: 0, planning: 1, hard: 0 });
	await check("error escalation still applies after a Jev route", () => r("continuation", [u("x"), tr(true), tr(true), tr(true), tr(true)], { role: "plan", userIndex: 0, via: "jev" }), OPUS, 0);
	// failure fallbacks
	classifyImpl = async () => ({ stopReason: "error", errorMessage: "boom" });
	await check("Jev error -> falls back to rules (Muse)", () => r("user", first), MUSE, 1);
	classifyImpl = async () => {
		throw new Error("network");
	};
	await check("Jev throws -> falls back to rules (Muse)", () => r("user", first), MUSE, 1);
	classifyImpl = () => new Promise(() => {}); // never resolves
	settings = { costRouter: { jevClassifier: { enabled: true, timeoutMs: 50 } } };
	await check("Jev timeout -> falls back to rules (Muse)", () => r("user", first), MUSE, 1);

	// env override
	settings = {};
	process.env.PI_COST_ROUTER_JEV = "1";
	classifyImpl = jev({ routine: 0, planning: 1, hard: 0 });
	await check("PI_COST_ROUTER_JEV=1 turns it on", () => r("user", first), KIMI, 1);
	process.env.PI_COST_ROUTER_JEV = "0";
	settings = { costRouter: { jevClassifier: { enabled: true } } };
	await check("PI_COST_ROUTER_JEV=0 turns it off", () => r("user", first), MUSE, 0);


	console.log(failures === 0 ? "\nALL PASSED" : `\n${failures} FAILED`);
process.exit(failures === 0 ? 0 : 1);
}
main();
