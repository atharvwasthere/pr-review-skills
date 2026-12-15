# Invariants: floor classes and the structure split

Floor class ids: `tenancy`, `security`, `contract`, `money`, `null-crash`, `data-integrity`, `silent-success`.

Floor classes are the defects that cost the most when they escape. Rules for all of them:
- They run in every review, including hotfix mode.
- An overlay cannot disable them. It can only raise their severity ([overlay-contract.md](overlay-contract.md)).
- They never go on probation in the learning loop ([process.md](process.md), step 9).
- Humane rules never soften them: no "trade-off", no conceding to a stated reason unless the reason holds when checked.
- Stack class files that specialise a floor class carry `floor: true` in their frontmatter. That flag decides what always runs; it is separate from severity, so a non-floor class can still produce a **Bug**.

Each class lists its mechanism, diff signal, false-positive trap and usual label.

## tenancy

- Mechanism: a client-supplied id reaches a read, update, delete, search or analytics query without the tenant key, so one tenant reads or changes another's records ([OWASP API1:2023, BOLA](https://api-security.owasp.org/editions/2023/en/0xa1-broken-object-level-authorization)). Also: the tenant taken from the fetched document instead of the request; a membership scope (project, team) that sibling reads enforce but the new read skips ([omissions.md](omissions.md), step 1); client code that bypasses the shared API client and drops the tenant header.
- Diff signal: lookup by id built from request input; a query or search filter without the tenant key; a new route, export, deep link or file URL.
- Trap: the id was already resolved from a tenant-scoped parent in the same request; a global query plugin adds the key; internal jobs with no user context.
- Label: **Bug**.

## security

- Mechanism: an attacker-controlled value reaches a sink that executes or trusts it, or a check that should stop the attacker can be skipped.
  - Client: API or user data rendered as HTML without a sanitizer; `href`, `src` or `window.open` set from data (`javascript:` URLs, open redirects); secrets placed in variables the bundler inlines into client code ([Vite, env and mode](https://vite.dev/guide/env-and-mode): `VITE_*` values are public).
  - Server: authentication or permission bypass (a route missing the auth middleware, a permission checked on the screen but not the action, a token accepted without signature or expiry checks); injection (query operators or SQL built from request input, shell or path arguments from input); secrets in code or logs.
- Diff signal: raw-HTML rendering; URLs or redirects from data; new client env variables; new routes, resolvers or handlers; middleware order changes; query, command or path construction from request fields.
- Trap: content already passed through the house sanitizer; allowlisted hosts; public identifiers (analytics keys, public DSNs); routes that are intentionally public and documented.
- Label: **Bug**.

## contract

- Mechanism: a consumer you cannot redeploy (released mobile builds, partner systems, other services, open browser tabs) gets a response or schema it rejects, or sends a request the server now rejects ([downstream.md](downstream.md), cards 4-8).
- Diff signal: a removed or renamed field; a newly required input; an argument tightened to non-null; a new enum value on a field strict clients decode; a type or nullability change; a removed route.
- Trap: the field or endpoint has never shipped; additive changes; output nullability that still validates (ask, don't block).
- Label: **Bug** when a released consumer breaks; **Question** with the version query when the shipped versions are unknown.

## money

- Mechanism: binary floating point cannot represent decimal fractions exactly ([MongoDB, monetary data](https://www.mongodb.com/docs/manual/tutorial/model-monetary-data)). Native `+ - * /` on amounts, `toFixed` before a compare, `parseFloat`, comparing numeric strings as text, rounding at the wrong step, and unit mismatches ([omissions.md](omissions.md), step 2).
- Diff signal: arithmetic or comparison on amount, price, rate, quantity or tax fields; a new field in a money calculation.
- Trap: integer counts, indices and timestamps; values already stored as integer minor units; display-only formatting through the house formatter.
- Label: **Bug** when a stored or billed value can be wrong; **Should fix** for display-only drift.

## null-crash

- Mechanism: code dereferences a value that real data leaves missing: an optional server field typed as required; legacy records without a newer field (reads that skip schema defaults see no default ([Mongoose lean](https://mongoosejs.com/docs/tutorials/lean.html))); an empty response; a lookup miss.
- Diff signal: property access or a method call on a value from a request, response, optional relation or legacy document with no guard; a new schema default read through a path that bypasses defaults.
- Trap: the value is guaranteed by validation on every writer (check them all) or by a backfill that has run.
- Label: **Bug** when a real record can trigger it.

## data-integrity

- Mechanism: a lost update (read, compute, `$set` an absolute value under concurrent writers); multi-document writes with no transaction; orphaned records; a non-idempotent consumer under at-least-once delivery; a duplicate created by get-or-create; a status that no longer matches its linked records; a guard kept in a different system from the data it protects.
- Diff signal: find-then-update; more than one write per operation; a consumer, job or listener; a submit with no in-flight guard; a cascade across collections.
- Trap: a single serialized writer; a unique index or conditional write that already makes it safe. Apply the concurrency gate below.
- Fix shape: "guard at the write" ([ordering.md](ordering.md), step 8): a conditional update, an increment instead of an absolute set, a unique key, an idempotency key.
- Label: **Bug** with a concrete interleaving.

### Concurrency gate

A race or duplicate finding is allowed only after you name how two copies actually run at the same time. Ask "what happens when there are two of you?":
- Two requests: double submit, two tabs, retries by a client or proxy, two users editing the same record.
- Two workers: at-least-once queue delivery, a visibility timeout shorter than processing, a job scheduled on every replica.
- Two pods: any in-process state that silently breaks at two replicas (module-level maps, in-memory locks or caches, abort controllers kept in a module).

If none applies (a single-writer cron, a lock held for the whole operation, a write already conditional), there is no race finding. Write the interleaving step by step in the scenario: who reads what, in which order, and which write is lost.

## silent-success

- Mechanism: a success status is written or shown without the outcome having happened: a swallowed error; a catch that falls through to a success default; `.then(() => true, () => false)` whose `false` nobody reads; an empty output marked done; a job marked `COMPLETED` after partial failure; a 200 after a failed side effect; a dialog that closes and toasts success while the hook caught the error; an error boundary or fallback that never sees the real failure.
- Method: trace every status write (`COMPLETED`, `SENT`, `PAID`, a success toast, a 200, a closed dialog) back to what actually happened on that path, including every catch between them.
- Diff signal: `catch` blocks that log and continue; default return values in catch; status writes after a loop with per-item try/catch; boolean result wrappers; new jobs, consumers and scripts.
- Trap: a deliberate best-effort step that is documented as such and whose failure is surfaced elsewhere (logged with an alert, retried by a reconciler).
- Label: **Bug**.

## The structure/invariant split

Every finding's `invariant` field is either an invariant or `structure` ([evidence-gate.md](evidence-gate.md)).

| | Invariant finding | Structure finding |
|---|---|---|
| Examples | tenant isolation, no double charge, status matches reality, one source of truth, released clients keep working, exact money | naming, layering, abstraction depth, file shape, patterns, SOLID |
| Needs | a failure scenario | a concrete cost (a change that will need N edits, a caller that will misuse it) |
| Author gives a reason | check the reason's premise; concede only if it holds | concede |
| Hotfix mode | stays inline | Follow-up, or dropped |
| Can be a trade-off | no | yes |
| Probation | never (floor classes) | yes |
