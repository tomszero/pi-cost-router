import json
# (id, category, position, session_summary, skill, ctx, prompt, target, acceptable, rationale, est_requests, est_out)
I=[]
def add(cat,pos,ctx,prompt,target,rationale,req,out,skill=None,acc=None,summary=None):
    I.append(dict(id=f"p{len(I)+1:02d}",category=cat,position=pos,session_summary=summary,skill=skill,ctx_tokens=ctx,prompt=prompt,
      target=target,acceptable=sorted(set([target]+(acc or []))),borderline=bool(acc),rationale=rationale,est_requests=req,est_out_tokens=out))
F,U="first","followup"
# ---- trivial edits / small tasks -> muse
add("trivial_edit",F,2000,"Rename the config key `retryCount` to `maxRetries` in src/config.ts and update the one place it's used.","muse","Single-file rename, one call site.",5,1200)
add("trivial_edit",F,2000,"Fix the typo in the README: 'recieve' should be 'receive'.","muse","One-word typo.",3,400)
add("trivial_edit",F,2000,"Fix the typo 'authentcation' in SECURITY.md.","muse","Keyword trap: mentions security, but it is a typo fix.",3,400)
add("trivial_edit",F,2500,"Bump lodash to the latest 4.x in package.json and run the tests.","muse","Dependency bump plus a test run.",5,800)
add("trivial_edit",F,6000,"Write a docstring for each public function in src/geometry.py (about 8 functions).","muse","Mechanical single-file docs.",5,2500)
add("trivial_edit",F,12000,"Add a --verbose flag to the CLI that sets the log level to debug. The arg parsing is in cli/main.py.","muse","Small flag in one file.",7,1800)
add("trivial_edit",F,6000,"Add a .gitignore entry for the coverage/ directory and a CI step that uploads the coverage report as an artifact.","muse","Two small config edits.",6,1200)
# ---- tests
add("tests",F,3000,"Add a unit test for parseDuration in utils/time.ts covering '1h30m', '90s', and invalid input.","muse","Small single-file test.",6,1800)
add("tests",F,5000,"Implement ticket 7: add pagination (limit/offset) to GET /orders, with tests.","muse","Standard feature in 2-3 files, tests will catch errors.",14,4500,skill="implement",acc=["deepseek"])
add("tests",F,5000,"Add support for ISO week dates in formatDate.","muse","Small TDD feature in one module.",10,3000,skill="tdd")
# ---- exploration / explanation
add("exploration",F,8000,"What does the useDebouncedValue hook in hooks/ do? Explain briefly.","muse","Read one file, explain.",3,500)
add("exploration",F,4000,"Where is the rate limiting middleware configured?","muse","Locate code.",4,300)
add("exploration",F,2000,"Explain in two sentences what a deadlock is.","muse","Keyword trap: pure knowledge question.",1,150)
add("exploration",U,120000,"ok, run the tests again and tell me which ones fail","muse","Mechanical follow-up. Large context does not matter, the message is trivial.",3,600,summary="Long session refactoring the billing module; 120k tokens of context already.")
add("exploration",U,30000,"great, now make the same change in the staging config","muse","Mechanical repeat of an established change.",4,700,summary="Just changed the production config to raise a timeout.")
# ---- bulk / sensitive -> deepseek
add("bulk_mechanical",F,25000,"Replace every moment() call with dayjs() and fix the imports. There are around 60 call sites in 35 files.","deepseek","Mechanical but ~100+ requests, would blow the free 50/day cap.",110,25000,acc=["muse"])
add("bulk_mechanical",F,3000,"Add the license header from LICENSE_HEADER.txt to every .ts file under src/ (about 200 files).","deepseek","Very many tool calls (unless scripted); free-tier cap risk.",60,12000,acc=["muse"])
add("bulk_mechanical",U,60000,"Continue with the remaining 18 endpoints the same way: add the zod input validation following the pattern we just set up in the first two.","deepseek","Established pattern, many repetitive edits, 40+ requests.",55,20000,acc=["muse"],summary="Added zod validation to 2 of 20 endpoints and agreed on the pattern.")
add("sensitive",F,4000,"Our staging DB dump at ./dumps/customers_2026-12.sql has real customer emails and phone numbers. Write a script that anonymizes those columns, then verify it on the dump.","deepseek","Simple task but real customer data: use the paid slug with data_collection=deny.",12,3500)
add("sensitive",F,3000,"The Stripe webhook signature check fails in prod. Here is the prod config so you can see the values: STRIPE_WEBHOOK_SECRET=whsec_FAKE0000example, STRIPE_API_KEY=sk_live_FAKE0000example. Figure out why verification fails.","deepseek","Prod secrets in the prompt: privacy. Debug itself is simple (raw body vs parsed JSON).",10,2500)
# ---- planning / spec -> kimi
add("planning",F,10000,"We want multi-currency support in invoicing.","kimi","Spec-writing skill: planning.",8,5000,skill="to-spec")
add("planning",F,2000,"I want to add offline sync to the mobile app.","kimi","Grilling/design interview skill.",4,2500,skill="grill-me")
add("planning",F,2000,"Design the architecture for an audit-log service: ingestion, storage, retention and querying. Compare Kafka+ClickHouse against Postgres partitioning and recommend one.","kimi","Architecture comparison, no skill tag.",3,4500)
add("planning",F,15000,"Break the 'checkout v2' epic into tickets with acceptance criteria and a dependency order.","kimi","Ticket breakdown.",5,5000,skill="to-tickets")
add("planning",U,150000,"Given everything we've found so far, propose the final design and the order of changes, then update the plan doc.","kimi","Synthesis over a big context; decision-heavy but not an irreversible op.",6,6000,acc=["opus"],summary="Long investigation of the notification system; 150k tokens of findings.")
# ---- refactor / multi-file -> kimi
add("refactor",F,40000,"Refactor the payment module: extract a PaymentProvider interface, move the Stripe-specific code into an adapter, and update all callers (about 12 files across billing/, checkout/ and webhooks/).","kimi","Interface extraction touching 12 files.",40,14000)
add("refactor",F,25000,"Write an explicit state machine for the order lifecycle (created, paid, shipped, returned, refunded) and refactor the scattered status checks in 9 files to use it.","kimi","Cross-file design plus refactor.",35,12000)
add("refactor",F,35000,"We need to migrate from Jest to Vitest across 140 test files. Work out the strategy, find the incompatibilities (jest.mock hoisting, fake timers, snapshots), and migrate the first package.","kimi","Cross-cutting migration, strategy needed.",45,15000)
add("refactor",F,15000,"Add OAuth2 login (Google and GitHub) to the Express app, including session handling and tests.","kimi","Multi-file, security flavour, but a standard well-known solution.",30,12000)
# ---- debugging
add("debugging",F,30000,"The nightly report job fails with KeyError: 'region' in aggregate.py line 88 since Monday's schema change. Find where the field was renamed and fix all consumers.","kimi","Cause is outside the file in the error; several consumers.",25,6000,acc=["muse"])
add("debugging",F,20000,"Our React dashboard re-renders constantly: the profiler shows the whole tree updating on every websocket message. Find the cause and fix it.","kimi","Needs cross-component reasoning.",20,5000,acc=["muse"])
add("debugging",F,40000,"test_checkout is flaky: it passes locally and fails about 1 in 5 runs on CI. Find out why.","kimi","Flaky test; non-local cause, but bounded.",25,5000,acc=["opus"])
add("debugging",F,50000,"Build time doubled after upgrading to Next.js 16. Profile it and propose fixes.","kimi","Investigation across config and plugins.",30,6000)
add("debugging",F,45000,"We get an intermittent deadlock under load in our connection pool: threads hang after a Postgres failover. I already tried raising the pool size and adding timeouts. Find the root cause.","opus","Intermittent concurrency bug after failed attempts.",35,9000)
add("debugging",F,60000,"Our ledger balances drift by a few cents in about 1 in 10,000 transactions since we moved to async settlement. Find the cause. It involves money, so be careful with the fix.","opus","Money correctness, rare race; wrong fix is expensive.",40,10000)
add("debugging",U,200000,"That fix didn't work either, same crash on the third attempt. Everything we tried is above. Think about what we've been assuming that might be wrong.","opus","Stuck after repeated failures; needs fresh reasoning over a large context.",30,9000,summary="Three failed fixes for a segfault in the image pipeline.")
add("debugging",F,70000,"The worker's memory grows by about 2 GB per day. Find the leak. The heap snapshot summary is in ./heap/summary.txt.","opus","Hard leak hunt; opus may be needed, kimi may suffice.",40,8000,acc=["kimi"])
# ---- review / security / migration
add("review_security",F,20000,"Audit the JWT refresh-token rotation in auth/ for race conditions and replay attacks, and propose a fix with tests.","opus","Security-sensitive, subtle races.",30,9000)
add("review_security",F,12000,"Review our custom envelope encryption (AES-GCM with per-tenant keys) for nonce reuse and key-management flaws.","opus","Crypto review; a missed flaw is a vulnerability.",15,6000)
add("review_security",F,90000,"Review this PR (about 1,800 lines across 23 files) for correctness and API design problems.","kimi","Big diff review, general (not security-specific).",30,7000,skill="code-review",acc=["opus"])
add("migration",F,30000,"Plan and execute a zero-downtime migration of the users table (400M rows) from int to bigint ids, including foreign keys in 30 tables and the replicas.","opus","Risky live-prod data operation, irreversible if wrong.",50,14000)
add("architecture_skill",F,80000,"Look at the whole codebase and find the architecture improvements that would pay off most.","opus","Policy: improve-codebase-architecture skill is routed to opus.",60,12000,skill="improve-codebase-architecture")
add("exploration",U,120000,"Explain how a request flows from the API gateway to the database across all the services in this monorepo, and note anything that looks wrong.","kimi","Synthesis over a big context.",25,6000,acc=["muse"],summary="Resumed session: 120k tokens of services already read.")
json.dump(I,open("dataset.json","w"),indent=1)
from collections import Counter
print(len(I),Counter(i['target'] for i in I),Counter(i['position'] for i in I),Counter(i['borderline'] for i in I))
