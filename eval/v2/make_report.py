import json, math, subprocess
M = json.load(open("metrics.json"))
def wil(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = p + z * z / (2 * n); a = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); return f"{100*(c-a)/d:.0f}-{100*(c+a)/d:.0f}"
NAMES = [("0 baseline (shipped rules, Jev off)", "baseline: shipped rules (skills/tags), Jev off"),
 ("0b baseline + shipped Jev (3-way, 1st msg)", "baseline + shipped Jev (3-way, hard→Opus)"),
 ("0c baseline + shipped Jev with hardTarget=kimi", "baseline + shipped Jev, hardTarget=kimi"),
 ("a rules-only (extended)", "(a) rules-only (extended)"),
 ("b2 Jev-only, 4-way+ctx, opus needs P>=.7", "(b) Jev-only, 4-way + context, Opus needs P≥0.7"),
 ("b4 Jev 4-way+ctx, skills/tags override", "(b4) same, skills/tags override"),
 ("c hybrid (rules if confident, else Jev)", "(c) hybrid: rules if confident, else Jev"),
 ("b3 Jev-only, msg only (no ctx), guarded", "ablation b3: Jev, message only (no context)"),
 ("b5 Jev-only, GENERIC criteria (ablation), guarded", "ablation b5: Jev, generic criteria")]
def row(n, label):
    m1 = M[f"{n}|run1|mine"]; m2 = M[f"{n}|run2|mine"]; k = M[f"{n}|run1|kimi"]; a = M[f"{n}|run1|agreed"]
    return (f"| {label} | **{m1['s']}%** [{wil(m1['s'],100)}] (run2 {m2['s']}%) | {m1['l']}% [{wil(m1['l'],100)}] | {k['s']}% / {k['l']}% | {a['s']}/{a['n']} = {100*a['s']/a['n']:.0f}% / {100*a['l']/a['n']:.0f}% | {m1['under_l']} | {m1['uopus']} / {m1['uopus_l']} | {m1['priv']} | ${m1['cost100']:.1f} + ${m1['jev100']:.3f} |")
head = ["| strategy | strict acc, my labels [95% CI] | lenient, my labels [CI] | strict / lenient, Kimi labels | strict / lenient, agreed subset | under-routed (lenient) | unnecessary Opus (strict / lenient) | privacy miss (of 3) | est. USD / 100 sessions (models + Jev) |", "|---|---|---|---|---|---|---|---|---|"]
head += [row(n, l) for n, l in NAMES]
HEAD = "\n".join(head)
tables = open("results_tables.md").read(); post = open("results_posthoc.md").read()
vf = subprocess.run(["./verify_freeze.sh"], capture_output=True, text=True).stdout.strip().replace("\n"," ; ")
use_b = open("usage_before.txt").read().strip(); use_a = open("usage_after.txt").read().strip()
T = open("report_template.md").read()
T = T.replace("{{HEADLINE}}", HEAD).replace("{{TABLES}}", tables).replace("{{POSTHOC}}", post).replace("{{FREEZE}}", vf).replace("{{USAGE}}", use_b + " ; " + use_a)
open("results-v2.md", "w").write(T)
print(len(T))
