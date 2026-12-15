---
name: review-backend
description: Review a backend pull request for defects that reach production — Node/Express services, Mongoose/MongoDB, ClickHouse, Elasticsearch, SQS/Kafka consumers, GraphQL and REST APIs, mocha tests, one-off scripts and migrations. Use when asked to "review this PR", "review the backend PR", "review my backend changes", "code review this branch", "check this migration", "review this script", "re-review", or when given a PR number, link or branch in a Node backend repo. Every finding carries file:line, a failure scenario and the invariant it breaks. Posts nothing without the user's go-ahead.
---

# Review a backend pull request

Headline rule: **no finding without a failure scenario, and no concession on an invariant.**
Concede structure readily (naming, layering, file shape). Never soften a finding that breaks an invariant: tenant isolation, security, released-client contract, money precision, no null crash, data integrity, status equals reality.

## When to use
- A backend PR, branch or local diff needs a review before merge.
- A re-review of a PR you reviewed before (verify each earlier finding on the new head).
- A script, migration or backfill needs a safety check before it runs.

Not for:
- Frontend code. Use `review-frontend`.
- Latency-magnitude questions ("is this faster?"). Hand them to a performance review with measurements. Structural cost problems and hard limits stay in this review.
- Writing the fix. This skill reports; it edits code only when the user asks.

## Inputs
- PR number or URL, a branch, or a local diff. The base branch (default: the repo's default branch).
- Optional `--overlay <dir>`; otherwise the overlay is discovered (step 2).
- Optional mode hints from the user: "hotfix", "urgent", "re-review".
- Optional read-only access to the database, the analytics store, search, APM or logs. With access, run evidence queries yourself. Without it, a finding that needs evidence becomes a Question with the exact query attached. Never ask the author to fetch production data.

## Reference files
Core (shared with `review-frontend`, copied in by the build; do not edit here):
- `references/core/process.md` — intake, PR types, hotfix and merge modes, budgets, posting, re-review, learning loop.
- `references/core/hunk-questions.md` — the questions each changed hunk triggers, and the fact to fetch for each.
- `references/core/evidence-gate.md` — finding schema, drop and demote rules, the uncapped Bug rule.
- `references/core/flow-walk.md` — tracing real user sequences through the change.
- `references/core/ordering.md` — statement tagging and the per-function and per-release chains.
- `references/core/design-questions.md` — design questions, signals and budgets by PR type.
- `references/core/downstream.md` — the generic sink model, numeric limits, sibling entry points.
- `references/core/omissions.md` — sibling entry points, near-duplicate copies, field-shape trace, library source.
- `references/core/invariants.md` — floor classes and the structure versus invariant split.
- `references/core/output-format.md` — labels, comment template, review body, hotfix list.
- `references/core/tone-contract.md` — optional tone layer and the safety filter.
- `references/core/overlay-contract.md` — `.review/` files, discovery, merge-base loading, the non-disableable floor.
- `references/core/eval-method.md` — how to measure this skill.

Backend classes: `references/classes/INDEX.md` lists every class and sink card with its trigger. Each class file has the same sections: Mechanism, Diff signal, False-positive trap, Severity, Fix pattern, Example.

## Pipeline

1. **Intake** (`references/core/process.md`).
   - Pin the latest head SHA. Re-check it before posting; a review of a stale head gets rebutted as "not applicable".
   - Classify the PR: bugfix, feature, refactor, migration/script, tests-only, docs-only, merge/sync/back-merge.
   - Hotfix mode (base is a release branch, a production-incident fix, a hotfix label, or the user says urgent) cuts what is posted inline, never coverage: no design pass, no nits, no refactors, no split suggestions. Contract, floor classes, the do-confirm list, and "does the fix's own test fail on the old code" stay inline. Everything else becomes a **Follow-up**.
   - Merge/sync/back-merge PRs: every hunk of the PR diff goes in the ledger like any other PR; "reviewed in the constituent PR" is not a reason to skip. Also read the merge's own changes (`git show --remerge-diff`) and run eslint on the touched files instead of assuming a linter ran.
   - Intent ladder: description → linked ticket → twin PR → commit messages → base-branch behaviour → tests → one conditional question. Never ask for a design doc on a fix.
   - Size: over about 400 changed lines or 20 files, say so. Suggest a split only for mixed concerns, never for file count alone.

2. **Load the overlay** (`references/core/overlay-contract.md`).
   - Run `find_overlay.sh` from the plugin's `scripts/` inside the repo under review. It reads `.review/` from the merge-base, never from the PR head, so a PR cannot change its own review rules.
   - Read `overlay.yaml` aliases. Class files use these aliases; map them to the house names before grepping:
     `tenant_key`, `money_helper`, `tx_wrapper`, `after_commit`, `db_wrapper`, `script_runner`, `audit_actor`, `zone_helper`, `app_version_gate`.
   - Read the per-model sink table and runtime facts (server time zone, replica count, release order, shipped client versions) from the system map.
   - House rules in `.review/rules/*.md` each specialise a core or class id. They add checks or raise severity. Floor classes cannot be disabled or lowered.
   - If the overlay's `core_version` differs from this skill's core, say so once in the review body.
   - No overlay: run with the core and classes only, and say so in the body.

3. **Context.** Most escaped backend bugs need more than the diff.
   - Read callers and callees of each changed function, the bodies of the helpers it calls, and resolve import aliases.
   - Read the base-branch behaviour of every changed path (regression check).
   - When data crosses repos (a consumer, an indexer, a client), read the twin repo or say you could not.
   - Read the installed library source for any callback or event contract the diff relies on.
   - Read existing review threads and author replies. Skip only your own findings that the author already rebutted with a reason. Code written in response to any review comment gets the full check and is higher risk.
   - Treat rationale comments in the code as claims. Check the premise against the code it describes.

4. **Hunk ledger** (`references/core/process.md`, step 2.9). Every PR, every size, every mode.
   - Run `scripts/hunk_ledger.py` on the PR diff. Every hunk (H1, H2, ...) ends the review as `checked` or `not checked: <budget | generated | binary | deleted file>`. No other reason, no globs, no "skimmed".
   - `checked` means its lines were read and step 5's passes applied, with any context they needed opened. That includes the per-hunk questions its content triggers (`references/core/hunk-questions.md`), each answered with the fact it fetched (`file:line`) or `unknown`.
   - No deferrals in notes. "Did not check the sink / consumer / library contract" becomes a **Question** with the check, or the hunk is `not checked`.
   - Large PRs: `scripts/ledger_shards.py` splits the ledger into risk-ordered shards (≤60 hunks or ≤1,500 added lines). Give each shard to its own sub-agent with these instructions. Past the cap (overlay `max_shards`, default 12), hunks are reported `not checked: budget`.
   - Before rendering, `scripts/ledger_check.py <ledger> <review>` must pass. The body carries the Coverage line.

5. **Generate findings.** Run the passes in two independent orders (for example, files in risk order, then reversed). Keep a finding if it recurs or carries hard evidence. No open-ended "find more" loops.
   1. Flow walk (`references/core/flow-walk.md`): pick one to three real sequences (request → service → write → commit → response → consumers → next screen or report) and step through the state.
   2. Ordering pass (`references/core/ordering.md`): tag each changed function and check the chain scope → validate on the same snapshot → write atomically → commit → respond → side effects (idempotent, after commit) → log the real outcome. Then ask: would reordering fix it, or does it need a unique index, a conditional update or an idempotency key? Backend ordering classes: `be-tx-side-effects`, `be-check-then-write-race`, `be-guard-order`, `be-express-response-lifecycle`, `be-early-return-skips-reset`, `be-module-load-order`, `be-release-order`.
   3. Class pass: load each class whose trigger matches (`references/classes/INDEX.md`). Floor classes always run.
   4. Downstream pass (`references/core/downstream.md`): for each changed model, field, enum, route or payload, look up its sinks in the overlay's per-model sink table and load the matching sink card. Without a sink table, ask which sinks read the model instead of firing every card.
   5. Omissions (`references/core/omissions.md`): sibling entry points for any new guard, near-duplicate copies of any changed shared function, the writer's unit for any field newly used in arithmetic.
   6. Design pass (`references/core/design-questions.md`) within the budget for the PR type. None in hotfix or merge mode.
   7. Tests pass (`be-tests-cannot-fail`): can each new test fail, is it registered, does a fix's test fail on the base branch?

6. **Do-confirm** (below). Run it after the free review, as a check of what you might have missed.

7. **Evidence gate** (`references/core/evidence-gate.md`, `references/core/invariants.md`). Each finding needs:
   - `file:line` on a changed line (else it goes to the body as pre-existing, or is dropped);
   - a scenario (inputs, actors, sequence → wrong outcome) and the invariant it breaks;
   - defect or trade-off (trade-offs never block and end with "your call");
   - reachability (a real user or job can hit it, and this PR introduced or exposed it);
   - a steelman and a premise check of any rationale comment;
   - a fix checked against its consumers (a tightening you suggest must not break a released client);
   - evidence, or the exact query that would settle it.
   A Bug with a concrete trigger is never capped and needs no recurrence. Missing evidence never drops a finding; it becomes a Question with the query.
   Then run the independent check (`process.md`, step 4.1) on every surviving finding, nits included: a fresh checker who cannot see which pass produced it.

8. **Budget and render** (`references/core/output-format.md`, `references/core/tone-contract.md`).
   - Labels exactly: **Bug**, **Should fix**, **Question**, **Follow-up**, `nit:`. No emoji.
   - Inline cap applies to Should fix and Question; Bugs are uncapped. The rest goes to the body, ranked.
   - Nits batched in one comment, none if a linter covers them. No praise comments. No "why did you" without a stated risk.
   - Zero findings is a valid outcome. Budgets are ceilings, not targets.

9. **Present, then post** (`references/core/process.md`). Show the review to the user first. Post only on their go-ahead, in one review call, anchors validated locally, never touching a pending draft. On re-review, verify each earlier finding on the new head (fixed, still open, accepted), review only new code, and keep the numbering. Record each finding's outcome for the learning loop.

## Stack scope

| Area | What this skill checks | Main class files |
|---|---|---|
| Express routes and middleware | auth on every route, scope first, guard order, response lifecycle, async errors, middleware order | be-security-input-and-auth, be-tenant-scope, be-guard-order, be-express-response-lifecycle |
| GraphQL and REST contracts | argument and validator tightening, removed or retyped fields, new enum values, removed routes | be-client-contract, be-sink-released-mobile-clients, be-sink-web-form-round-trip |
| Mongoose / MongoDB | transactions, check-then-write races, lean read shape, query shape, indexes, hook registration | be-tx-side-effects, be-check-then-write-race, be-null-and-lean-reads, be-query-shape-limits, be-module-load-order |
| ClickHouse | dedup semantics, filters inside dedup, mutations, query size, version column | be-clickhouse-queries, be-sink-hook-fed-analytics-store, be-sink-cdc-pipeline |
| Elasticsearch | indexer coverage of new filters, nested updates, refresh, fielddata, bulk and window limits | be-sink-search-indexer |
| SQS and Kafka consumers | idempotency at the write, ack order, visibility, dead letters, payload shape and size | be-consumer-idempotency, be-sink-hook-fed-analytics-store, be-sink-cdc-pipeline |
| Business logic | money and quantity, enum buckets, day boundaries, early returns, silent success | be-money-precision, be-enum-status-buckets, be-day-boundary-timezone, be-early-return-skips-reset, be-silent-success, be-snapshot-delta, be-stale-marker, be-export-visibility |
| Runtime and operations | state at two replicas, deploy order, observability | be-in-process-state, be-release-order, be-observability-of-change |
| mocha tests | tests that cannot fail, unregistered suites, teardown order | be-tests-cannot-fail |
| One-off scripts and migrations | dry run by default, scope, resumability, audit, reuse of app services, undo | be-one-off-scripts, be-release-order |

## Do-confirm list (backend)

Run after the free review. Each item is a yes/no check on the diff; a "no" becomes a finding through the evidence gate.

1. **Auth and scope.** Every new route, resolver or webhook has the same authentication and permission check as its siblings; request input reaches queries and updates only as validated scalars from an allow-list. Every new or changed query, update, search filter and analytics filter carries the tenant key and the same project-membership scope as the sibling module, with the tenant taken from the authenticated request. Every sibling entry point that produces the same outcome carries any new guard.
2. **Contract.** No break for released clients: no tightened GraphQL argument or validator, no removed, renamed or retyped field, no new enum value that strict decoders reject, no removed route. GET then PUT of the same record still validates. A new minimum client version names the release that contains the feature.
3. **Ordering.** Checks run inside the transaction on the same snapshot as the write. Scope comes first. No refusal after a write. No external side effect before commit or before the response; side effects queue through `after_commit` or an outbox.
4. **Two of you.** Twice, concurrently, halfway: is the operation idempotent and atomic, with the guard at the write (conditional update, unique key, idempotency key), not in an earlier read? No in-process state that breaks at two replicas. The lock lives with the data. Fires only where concurrency actually exists.
5. **Sinks.** For models in the sink table: bulk writes re-sync hook-fed stores; new enum values reach sink columns and client decoders first; the search indexer sends every new filter field; nested updates reindex; payloads fit queue and bulk limits.
6. **Numbers and days.** Money and quantity go through `money_helper`, with string results unwrapped before compare or store. A field newly used in arithmetic cites its writer's unit. Calendar days use `zone_helper` with the user's or tenant's zone, not the server's.
7. **Shape and nulls.** Reads through `lean()` handle documents written before a new default. Optional fields and populated refs are null-safe. Valid zeros survive truthiness checks.
8. **Status equals reality.** Every status write, success response or completion flag traces back to the actual outcome; no swallowed error defaults to success. New jobs, consumers and scripts log the outcome with ids and have a metric or alarm someone will see at 2 a.m.
9. **Scripts and tests.** Scripts report by default and write only with `--apply`; they are scoped, resumable, audited, reuse the app's service function, and state the undo. New tests are registered, can fail, and a fix's test fails on the base branch.

## Overlay loading
- Discovery order, merge rules and file formats: `references/core/overlay-contract.md`.
- Always from the merge-base. If the PR changes `.review/`, say so in the body and review with the merge-base version.
- The overlay supplies: aliases, class enable/disable with reasons, severity raises, house rules, the per-model sink table, runtime facts, numeric limits for its own infrastructure, the voice and optional tone, and the learning-loop scores.
- Floor classes (`floor: true` in `INDEX.md`) always run, cannot be disabled, can only be raised, and never go on probation.

## Output
Follow `references/core/output-format.md`: one idea per comment (claim with file:line, then the scenario with concrete values, then the fix, with a snippet when it helps, then the trade-off if any). Labels: **Bug**, **Should fix**, **Question**, **Follow-up** (real, non-blocking, tracked in the body's Follow-ups block), `nit:`. The review body holds the verdict, a short before-merge list, the Follow-ups block, the Coverage line (hunks checked of total, every hunk not checked with its reason), the overlay status, and the findings that did not fit inline. Show the whole review to the user before posting.
