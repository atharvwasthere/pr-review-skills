# Backend class index

Load a class file only when its trigger matches the diff (or its sink appears in the overlay's per-model sink table). Floor classes (tenancy, security, contract, money, null-crash, data integrity, silent success) always run and cannot be disabled by an overlay.

| id | title | floor | trigger |
|---|---|---|---|
| be-tenant-scope | Missing tenant or project-membership scope | true | A client-supplied id, search or analytics filter reaches data without the tenant and membership keys the sibling module uses; or a new guard covers one of several entry points. |
| be-security-input-and-auth | Auth bypass, injection, mass assignment, secrets and unsafe deserialisation | true | New route without sibling auth, request objects in filters or updates, string-built queries or commands, secrets in code or logs, eval or unsafe merge/load. |
| be-client-contract | Breaking change for released clients | true | Schema or validator tightening, removed/renamed/retyped field, new enum value, or removed route on an existing API. |
| be-tx-side-effects | Side effects and misuse inside a transaction | true | Queue/mail/HTTP/index/sync call, `Promise.all`, missing session or swallowed error inside a `tx_wrapper` callback. |
| be-money-precision | Money and quantity precision | true | Native arithmetic or string compares on amount, rate, quantity or tax; a field newly used in arithmetic. |
| be-check-then-write-race | Check-then-write race (guard not at the write) | true | A check read before or outside the write it protects, find-then-create, or a lock kept apart from its data; concurrency is possible. |
| be-consumer-idempotency | Message consumer is not idempotent | true | Queue or topic handler that increments, appends, inserts, pays or notifies; early ack; payload shape change. |
| be-null-and-lean-reads | Null crashes and lean read shape | true | New default read through `lean()`, virtuals on lean results, ObjectId `===`, unguarded optional access, truthiness on valid zero. |
| be-silent-success | Silent success (status claims what did not happen) | true | Any status write, success response or completion flag downstream of a swallowed or unchecked failure. |
| be-snapshot-delta | Pending change measured against a saved snapshot | true | A saved copy of an approved or previous version, a pending total computed as own minus copy, or a lookup by current lines on a record that keeps a copy. |
| be-sink-released-mobile-clients | Sink card: released mobile clients and embedded webviews | true | Response or request shape change on a route that mobile builds or webviews call; new minimum version gate. |
| be-sink-web-form-round-trip | Sink card: web form round-trip (GET doc then PUT doc) | true | New default, read-only field or enum in GET output, or stricter update validator, on a record a web form edits. |
| be-in-process-state | In-process state that breaks at two replicas | false | Module-level mutable state, in-memory lock/dedupe/cache, or a scheduler started at module load; more than one replica runs. |
| be-clickhouse-queries | ClickHouse read and write semantics | false | Query on a replacing or append-only table without dedup; mutable filter inside the dedup; mutation in a request path; inlined id lists. |
| be-one-off-scripts | Unsafe one-off scripts, migrations and backfills | false | New or changed script, migration or backfill that writes. |
| be-release-order | Deploy and data-change order | false | New filter on a new field, new enum value for sinks or clients, reseed steps, deploy steps in the PR body, new version floor. |
| be-query-shape-limits | Query shape, unbounded loads and hard limits | false | Await in a loop, list without limit, `$lookup` before reduction, filter after paginate, unbounded `$push`, new compound index. |
| be-express-response-lifecycle | Async errors and response lifecycle in Express | false | Unawaited promise, async listener, awaited side effect before `res.send`, code after `res.send` in the same try, middleware order. |
| be-enum-status-buckets | Incomplete enum or status classification | false | Whitelist or two-way branch over a multi-value enum; a new enum value added. |
| be-tests-cannot-fail | Tests that cannot fail or never run | false | New or changed test file, or a fix PR whose proof is a test. |
| be-guard-order | Guard after the write, or scope check not first | false | A refusal after a write or external call, or a check sequence where scope is not first. |
| be-module-load-order | Module load and registration order | false | Require/import moved below module-scope use, new require cycle, schema hook registered after model compile. |
| be-early-return-skips-reset | Early return skips a reset or linked update | false | New early return, throw or continue above reset, cleanup or linked-status lines. |
| be-day-boundary-timezone | Day boundaries computed in the server's time zone | false | Day or month boundaries, date-only parsing, daily cron or date grouping computed without the user's or tenant's zone. |
| be-observability-of-change | Change ships with no way to see it fail | false | New consumer, job, worker, script or status transition without a log, metric or alarm; log before outcome. |
| be-sink-hook-fed-analytics-store | Sink card: analytics store fed by model hooks | false | Bulk or native write, new enum or field, hard delete, or large `insertMany` on a model listed as hook-synced. |
| be-sink-cdc-pipeline | Sink card: change-data-capture pipeline | false | Rename, removal or type change of a field on a collection listed as CDC-mirrored. |
| be-sink-search-indexer | Sink card: search index fed by an indexer | false | New search filter, dotted update or replace on an indexed collection, sort on `_id`/text, mapping or refresh change. |
| be-stale-marker | "Out of date" marker set in the wrong place or never re-set | false | A changed-at or stale flag beside a saved summary; marking that skips locked records; a job that marks and can then abort. |
| be-export-visibility | Export or report ignores a visibility setting | false | Money or personal data in a PDF, sheet or email; a report type missing its display config; a new export query without the shared sort. |
