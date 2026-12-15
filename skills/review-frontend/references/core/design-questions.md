# Design questions

Thirteen questions about ownership, boundaries, contracts and failure modes. Each runs only when its signal fires in the diff. Each finding still passes [evidence-gate.md](evidence-gate.md): a concrete failing scenario, with `file:line` for both the write and the read.

Order: questions that can kill or reshape the PR first, then correctness, then maintainability. Post the biggest design finding first, before the author builds more on it ([Google, Navigating a CL](https://google.github.io/eng-practices/review/reviewer/navigate.html)).

Default to zero design comments. Design feedback is a small share of useful review and is linked to more abandoned changes when overdone ([El Zanaty et al.](https://swag.uwaterloo.ca/publications/an-empirical-study-of-design-discussions-in-code-review.html)).

## Budgets by PR type

| PR type | Questions that may run | Max design findings |
|---|---|---|
| bugfix | Q3 always; Q2, Q4, Q6 only if triggered | 1 |
| feature | every triggered question; Q11 against the design doc if one exists | 5 |
| refactor | Q4, Q5, Q9, Q10, Q11; plus "no behaviour change, or each change declared" | 3 |
| migration/script | Q12, Q7, Q1, Q6, Q2, Q8 | 3 |
| hotfix (any type), merge/sync, tests-only, docs-only | none | 0 |

- Budgets are ceilings. Beyond the budget, add one rolled-up "Optional" line in the body.
- A Q5, Q7 or Q8 finding that is a floor-class defect ([invariants.md](invariants.md)) is not a design finding. It is labelled and capped as a defect (a Bug is uncapped).

## The questions

### Q1. Should this exist? Does an owner already exist?
- Catches: a new route, script, component, helper, config option or abstraction that duplicates an existing one, or serves a future need nobody stated. Machinery with no observable effect at the system's real scale.
- Signal: a new route, script, shared component or helper; an option with one caller; an interface with one implementation; a new queue, cache, lock, table or dependency.
- Ask: what problem does this solve at our scale, and what would we observe without it?
- Trap: the existing thing has a different contract (scope, pagination, auth, shape). Read its body and callers before saying "reuse".
- Sources: [Google, What to look for](https://google.github.io/eng-practices/review/reviewer/looking-for.html) ("especially vigilant about over-engineering"); [Yagni](https://martinfowler.com/bliki/Yagni.html).

### Q2. Who owns this fact? Store or derive?
- Catches: a persisted or in-state value that can be computed; a denormalized copy with no sync; state mirrored from props by an effect; a fallback to a second source; two hand-synced lists; a backfill that exists only because something was stored.
- Also: a lock or guard kept in one system while the data it protects lives in another (a cache lock beside a database row). The guard and the data must share one system, or they drift.
- Signal: a new field; a `$set` of a computed value; state seeded from a query; `?? other.source`; a cascade update across collections; a backfill script.
- Trap: a snapshot kept on purpose (price at order time, audit history) or materialization needed for indexing or sorting. Ask "is this a snapshot by intent?" before flagging.
- Sources: [Redux style guide](https://redux.js.org/style-guide/) ("keep state minimal and derive additional values"); [You might not need an effect](https://react.dev/learn/you-might-not-need-an-effect).

### Q3. Is the logic in the layer that owns the concern? Does the fix hit the root cause?
- Catches: a business rule duplicated in a route gate and a service; a client computing a permission or an aggregate; domain logic in a generic library; filtering one server page on the client.
- For a bugfix, the one question: is the fix at the owning layer, and does it remove the cause or only the reported symptom? A one-line guard where the cause also lives in sibling copies leaves the failure reachable ([omissions.md](omissions.md)).
- Signal: the same check in two layers; client math on a permission or count; a library function taking a domain parameter.
- Trap: deliberate defence in depth. The validator checks shape, the service checks state; that split is intended.

### Q4. What is the blast radius of a shared change?
- Catches: a shared component, utility or service method changed for one caller, which silently changes every other caller. Near-duplicate copies (about 90% the same) that never import the shared function and so miss the change ([omissions.md](omissions.md), sibling copies).
- Signal: a diff to a shared component, library or helper with more than one caller; a changed default.
- Ask for: the caller list, proof the change is additive, or an opt-in parameter.
- Trap: a genuine fix for every caller. Then the right move is to list the callers and verify each, not to add an opt-in.

### Q5. Does a contract change break a consumer you cannot redeploy?
- Catches: a removed route, a newly required input field, a tightened argument type, an enum or status meaning change, a removed or renamed response field.
- Signal: validator fields made required; schema or `.graphql` edits; response keys renamed or removed; required flags on models.
- Fix shape: expand, migrate, contract ([Fowler, ParallelChange](https://martinfowler.com/bliki/ParallelChange.html)). Sink details: [downstream.md](downstream.md).
- Trap: a feature that has never shipped has no consumers yet. No shim needed.

### Q6. Who else reads this write, and does every state reach them?
- Catches: the write path is updated but a list, export, analytics table, search index, another screen or a mobile client is not. Terminal-negative states (rejected, cancelled, reversed) fall into a default bucket.
- Signal: a new status or enum value; a new write, revert or delete path; a field whose meaning changes.
- Ask: enumerate every enum value at each branch that classifies it.
- Trap: asserting a reader breaks without opening it. Cite the reader's `file:line`.

### Q7. What if it runs twice, concurrently, or stops halfway?
- Catches: multi-document writes with no transaction; get-or-create races; non-idempotent consumers; double submit; non-resumable scripts.
- Signal: more than one write per method; find-then-update; a consumer, job or listener; a submit with no in-flight guard.
- Apply the concurrency gate ([invariants.md](invariants.md)) and "guard at the write" ([ordering.md](ordering.md), step 8). Queues deliver at least once ([AWS SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html)).
- Trap: a writer that is already serialized, or a unique index that already makes the write idempotent. Demand the concrete interleaving.

### Q8. Tenancy, authorization and the trust boundary of a new surface
- Catches: an unscoped query; the tenant taken from a fetched document instead of the request; a screen guard and its actions checking different permissions; a new export, deep link or file URL that skips the scope.
- Signal: a new route, query, export, deep link or file URL.
- Ask the four threat-model questions ([Threat Modeling Manifesto](https://www.threatmodelingmanifesto.org/)). Floor class: [invariants.md](invariants.md).
- Trap: internal jobs with no user context.

### Q9. Is the new abstraction deep or shallow?
- Catches: pass-through wrappers; a "generic" strategy that still switches on concrete types; a base class, registry or factory with one user; one method doing five jobs.
- Ask: state the abstraction's payoff from the caller's side in one line.
- Signal: a new interface, base class, registry, factory or forwarding wrapper.
- Trap: a second caller already exists in the PR stack or the design doc. File splits required by house rules are not shallow modules.
- Source: [Ousterhout, modular design](https://web.stanford.edu/~ouster/cgi-bin/cs190-winter18/lecture.php?topic=modularDesign) (deep modules, information leakage, pass-through methods).

### Q10. Shotgun surgery or divergent change?
- Catches: one change needs the same literal or list in N files; adding a type means touching K switch statements; one file changing for unrelated reasons.
- Signal: the same block repeated across services; parallel lists kept in step by hand.
- Fix shape: derive one list from the other, or add a parity test.
- Trap: fan-out documented as registration by convention.
- Source: [Shotgun surgery](https://refactoring.guru/smells/shotgun-surgery).

### Q11. Does the PR make, or quietly reverse, a significant decision?
- Catches: code that contradicts a recorded decision or the design doc; new infrastructure (queue, collection, index, table, dependency) with no stated alternatives or consequences.
- Signal: a new dependency, store pattern or infrastructure; a diff that disagrees with the design doc's ownership table.
- Ask: follow the doc, or update the doc and the code together in this PR.
- Trap: re-arguing a decision inside a bugfix. Raise it with the team; do not block the PR.
- Source: [Nygard, ADRs](https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions).

### Q12. Rollout, undo and observability
- Rollout: a migration for a feature that is not live; a new script where one exists; a write that is not opt-in; no counts; no reverse path.
- Reversibility: anything that runs every release is minimal. Anything destructive reports by default and needs an explicit `--apply`. Scripts call the application's own service functions so audit and recalculation invariants hold. Every deploy-time step answers "what is the undo?".
- Observability: if this breaks at 2 a.m., which log, metric or alert shows it, and does the PR add it? Fires for new async jobs, consumers, status writes and scripts.
- Signal: schema or index changes; script files; new jobs or consumers; new status values.
- Trap: real production data for real users does need a migration.

### Q13. Is it the right primitive for the failure it must survive?
- Catches: a mechanism that works on the happy path but not under the failure it exists for. Durability confused with delivery (a dead-letter queue where an outbox is needed); pub/sub where consumers need replay (a stream); an in-memory cache, lock or map that breaks at two replicas; a timer where a scheduled job must survive restarts.
- Signal: a new queue, topic, retry, lock, cache, scheduler or background worker.
- Ask: name the failure (crash between commit and send, redelivery, second pod, restart) and show the primitive survives it.
- Trap: the failure cannot happen in this deployment (one process by design, recorded in runtime facts).

## Output shape

A design finding is 2 to 5 lines:
1. Label, claim, `file:line`.
2. Consequence as a concrete scenario, with numbers where possible.
3. The smaller alternative, naming the existing code it reuses and the class of bug it removes.
4. Trade-off: what the alternative costs, or when the current design would be right.

Example (invented):

> **Bug** — `OrderService.ts:212` stores `outstanding` on the order and adjusts it on create and delete, but not on edit.
> Record a 400 payment on a 1,000 order, edit it to 300, then delete it: `outstanding` goes 600 → 600 → 900. The order shows 100 paid with no payments left.
> Smaller: don't store it. `outstanding = total − sum(active payments)`, computed where it is read, as `InvoiceView.ts:40` already does. No backfill needed.
> Trade-off: one sum per read. Fine at hundreds of payments per order.
