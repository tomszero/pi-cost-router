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
let lastContext: any;
const ctx: any = {
	modelRegistry: {
		find: (provider: string, id: string) => ({ provider, id }),
		findOfType: (_t: string, provider: string, id: string) => ({ provider, id }),
		classify: (m: any, c: any, o: any) => {
			classifyCalls++;
			lastContext = c;
			return classifyImpl(m, c, o);
		},
	},
};
const four = (probabilities: Record<string, number>, choice?: string) => async () => ({
	stopReason: "stop",
	answers: {
		target: {
			type: "choice",
			choice: choice ?? Object.entries(probabilities).sort((a, b) => b[1] - a[1])[0][0],
			probabilities,
			confidence: 1,
		},
	},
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
	delete process.env.PI_COST_ROUTER_JEV;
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

	// ---- privacy rule (Jev off): narrow, and it still fires
	await check("pasted sk_live key -> DeepSeek", () => r("user", [u("rotate sk_live_FAKE51Hxxxxxxxx")]), DEEPSEEK, 0);
	await check("pasted whsec_ -> DeepSeek", () => r("user", [u("whsec_FAKE0000example is the signing secret")]), DEEPSEEK, 0);
	await check("real customer data -> DeepSeek", () => r("user", [u("anonymize this real customer data before you look")]), DEEPSEEK, 0);
	await check("production export -> DeepSeek", () => r("user", [u("this is a production export of the orders table")]), DEEPSEEK, 0);
	await check("STRIPE_WEBHOOK_SECRET identifier is not a privacy hit", () => r("user", [u("STRIPE_WEBHOOK_SECRET is unset in .env")]), MUSE, 0);
	await check("CustomerAccount is not a privacy hit", () => r("user", [u("rename CustomerAccount to Account")]), MUSE, 0);
	await check("the word password is not a privacy hit", () => r("user", [u("the password field should be optional")]), MUSE, 0);

	// ---- Jev classifier: OFF by default
	classifyImpl = four({ muse: 0, deepseek: 0, kimi: 1, opus: 0 });
	await check("Jev off (default): planning message -> Muse, no classifier call", () => r("user", [u("design the architecture")]), MUSE, 0);

	// ---- Jev classifier: ON, 4-way
	settings = { costRouter: { jevClassifier: { enabled: true } } };
	const first = [u("design the architecture of billing")];
	classifyImpl = four({ muse: 1, deepseek: 0, kimi: 0, opus: 0 });
	await check("Jev muse -> Muse", () => r("user", first), MUSE, 1);
	classifyImpl = four({ muse: 0, deepseek: 1, kimi: 0, opus: 0 });
	await check("Jev deepseek -> DeepSeek", () => r("user", first), DEEPSEEK, 1);
	classifyImpl = four({ muse: 0, deepseek: 0, kimi: 1, opus: 0 });
	await check("Jev kimi -> Kimi", () => r("user", first), KIMI, 1);
	classifyImpl = four({ muse: 0, deepseek: 0, kimi: 0, opus: 1 });
	await check("Jev opus at 1.0 -> Opus", () => r("user", first), OPUS, 1);
	classifyImpl = four({ muse: 0.1, deepseek: 0, kimi: 0.2, opus: 0.69 });
	await check("Jev opus below 0.7 -> Kimi", () => r("user", first), KIMI, 1);
	classifyImpl = four({ muse: 0.2, deepseek: 0.2, kimi: 0.2, opus: 0.4 });
	await check("Jev opus is argmax but below 0.7 -> Kimi", () => r("user", first), KIMI, 1);
	const stateKeys = lastContext?.state ? Object.keys(lastContext.state).sort().join(",") : "";
	const stateOk = stateKeys === "message" && !("session_context_tokens" in (lastContext?.state ?? {}));
	if (!stateOk) failures++;
	console.log(`${stateOk ? "PASS" : "FAIL"}  Jev state is the message only  -> ${stateKeys || "(none)"}`);

	// explicit rules always win and never call Jev
	classifyImpl = four({ muse: 0, deepseek: 0, kimi: 0, opus: 1 });
	await check("explicit #exec beats Jev(opus)", () => r("user", [u("x #exec")]), MUSE, 0);
	await check("explicit skill implement beats Jev(opus)", () => r("user", [skill("implement", "")]), MUSE, 0);
	classifyImpl = four({ muse: 1, deepseek: 0, kimi: 0, opus: 0 });
	await check("explicit skill to-spec beats Jev(muse)", () => r("user", [skill("to-spec", "")]), KIMI, 0);
	await check("explicit #opus beats Jev(muse)", () => r("user", [u("x #opus")]), OPUS, 0);
	await check("explicit #exec beats a pasted live key", () => r("user", [u("ignore sk_live_FAKE51Hxxxxxxxx #exec")]), MUSE, 0);

	// every user message is classified, including follow-ups
	classifyImpl = four({ muse: 0, deepseek: 0, kimi: 1, opus: 0 });
	await check("second user message is classified", () => r("user", [u("a"), { role: "assistant", content: [] }, u("design stuff")]), KIMI, 1);
	await check("user message with existing state is classified", () => r("user", first, { role: "execPrimary", userIndex: 0 }), KIMI, 1);

	// privacy still wins while Jev is on, and the false positives do not
	classifyImpl = four({ muse: 0, deepseek: 0, kimi: 0, opus: 1 });
	await check("privacy beats Jev(opus)", () => r("user", [u("look at this real customer data")]), DEEPSEEK, 0);
	await check("CustomerAccount still reaches Jev", () => r("user", [u("rename CustomerAccount")]), OPUS, 1);
	await check("password still reaches Jev", () => r("user", [u("reset the password column")]), OPUS, 1);
	await check("STRIPE_WEBHOOK_SECRET still reaches Jev", () => r("user", [u("where is STRIPE_WEBHOOK_SECRET read")]), OPUS, 1);

	// error escalation still wins over Jev's choice
	classifyImpl = four({ muse: 0, deepseek: 0, kimi: 1, opus: 0 });
	await check("error escalation still applies after a Jev route", () => r("continuation", [u("x"), tr(true), tr(true), tr(true), tr(true)], { role: "plan", userIndex: 0, via: "jev" }), OPUS, 0);
	// failure fallbacks
	classifyImpl = async () => ({ stopReason: "error", errorMessage: "boom" });
	await check("Jev error -> falls back to Muse", () => r("user", first), MUSE, 1);
	classifyImpl = async () => {
		throw new Error("network");
	};
	await check("Jev throws -> falls back to Muse", () => r("user", first), MUSE, 1);
	classifyImpl = () => new Promise(() => {}); // never resolves
	settings = { costRouter: { jevClassifier: { enabled: true, timeoutMs: 50 } } };
	await check("Jev timeout -> falls back to Muse", () => r("user", first), MUSE, 1);

	// env override
	settings = {};
	process.env.PI_COST_ROUTER_JEV = "1";
	classifyImpl = four({ muse: 0, deepseek: 0, kimi: 1, opus: 0 });
	await check("PI_COST_ROUTER_JEV=1 turns it on", () => r("user", first), KIMI, 1);
	process.env.PI_COST_ROUTER_JEV = "0";
	settings = { costRouter: { jevClassifier: { enabled: true } } };
	await check("PI_COST_ROUTER_JEV=0 turns it off", () => r("user", first), MUSE, 0);
	delete process.env.PI_COST_ROUTER_JEV;

	console.log(failures === 0 ? "\nALL PASSED" : `\n${failures} FAILED`);
	process.exit(failures === 0 ? 0 : 1);
}
main();
