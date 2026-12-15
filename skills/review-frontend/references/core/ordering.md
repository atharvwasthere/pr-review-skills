# Ordering pass

Finds code whose content is right but whose position is wrong ([CWE-696, Incorrect Behavior Order](https://cwe.mitre.org/data/definitions/696.html)). Run it per changed function, handler, effect and module top level.

## Step 1. Tag

List the statements in execution order and tag each one.

| Tag | Meaning |
|---|---|
| R | read |
| G | guard: authenticate, scope, permission, validate |
| W | write |
| C | commit or transaction boundary |
| S | response send |
| X | external side effect: queue message, analytics or search sync, mail, push, outbound HTTP, toast, navigate, close dialog |
| L | log or metric |
| A | await point |
| E | early return or throw |

## Step 2. Server chain

The required order is:
parse → scope → validate (on the same snapshot as the write) → write (atomically) → commit → respond → side effects (idempotent, after commit, outside the response's try) → log the real outcome.

Check each rule. A violation is a candidate.
1. Scope is the first G. It runs before any expensive R and before any error that reveals entity data ("<name> is archived" to another tenant). See [CWE-696](https://cwe.mitre.org/data/definitions/696.html) children CWE-408 and CWE-551, and the [OWASP Authorization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html).
2. Every G that protects a W reads on the same session or snapshot as the W, after the last A before the W. A check run before the transaction, whose result is reused inside it, is a time-of-check/time-of-use race ([CWE-367](https://cwe.mitre.org/data/definitions/367.html)).
3. No W before a G that can refuse, unless both sit in one transaction that the refusal rolls back.
4. No X between transaction start and C. Transaction callbacks are retried as a whole ([MongoDB, transactions in applications](https://www.mongodb.com/docs/manual/core/transactions-in-applications/)), so an X inside runs once per attempt, including aborted ones. Queue it after commit (after-commit hook or [transactional outbox](https://microservices.io/patterns/data/transactional-outbox.html)).
5. No awaited X before S. A notification that throws after a successful save returns an error, and the client retries a write that already happened.
6. Anything after S runs outside the try whose catch sends an error response, or catches its own errors ([Express error handling](https://expressjs.com/en/guide/error-handling.html)).
7. Every E sits below the resets and cache clears that apply on its branch.
8. L reports an outcome only after the A that produces it.
9. Operations on one transaction session run in sequence. No catch inside the transaction body that swallows an error and continues: it commits partial work.

## Step 3. Client chain

1. A value read before an A is re-read after it, or the handler stops if the entity changed.
2. A fetch keyed on an id or query resets its state when it starts and ignores or aborts stale responses in cleanup ([React useEffect](https://react.dev/reference/react/useEffect), the `ignore` flag).
3. An effect cleanup that tears down asynchronously does not share a resource with the next setup. React runs cleanup(old) and then setup(new) back to back.
4. Close the dialog, show the success toast or navigate only after the write is confirmed. If the submit function catches internally, the caller cannot know it failed: read the function.
5. An optimistic update patches, awaits, and undoes on failure. Cache invalidation runs only on success.
6. A "saved" baseline is updated only after the save resolves.
7. All hooks sit above every early return ([Rules of Hooks](https://react.dev/reference/rules/rules-of-hooks)).

## Step 4. Module scope and registration

- Every binding a top-level statement reads is bound above it ([temporal dead zone](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Statements/let#temporal_dead_zone_tdz)). Use inside a function body is safe; module-scope evaluation is not.
- An import-block reorder in a file with side-effect imports, or a bundler chunk-config change, needs a real app load or server boot. Type check, lint and build do not execute the module graph.
- Schema hooks are registered before the model is compiled ([Mongoose middleware](https://mongoosejs.com/docs/middleware.html#defining): hooks added after compile do not run).
- Error-handling middleware is registered last ([Express](https://expressjs.com/en/guide/error-handling.html)).

## Step 5. Query and pipeline order

- Filter before join; sort with a unique tie-break before skip and limit. Never filter in code after paging: pages come back short and totals are wrong.
- Do not flag orders the optimizer already fixes. A limit before a join is wrong if a later stage filters on the join's output ([MongoDB aggregation optimization](https://www.mongodb.com/docs/manual/core/aggregation-pipeline-optimization/)).
- In append-only or replacing stores, deduplicate to the latest version per key before filtering on a mutable column ([ClickHouse ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)). Immutable keys may filter early.
- Compound index fields: equality, then sort, then range ([ESR guideline](https://www.mongodb.com/docs/manual/tutorial/equality-sort-range-guideline)).

## Step 6. Release chain

Required order: expand → backfill → switch readers → contract ([Fowler, ParallelChange](https://martinfowler.com/bliki/ParallelChange.html); [Stripe, online migrations](https://stripe.com/blog/online-migrations)).

- For every new read of a field or new filter, name the backfill and the deploy order.
- Search mappings, analytics columns and enum widening ship before the writers that use them. Writers ship before readers. Removal ships last.
- Clients tolerate the old shape until every reader has switched.
- A destructive step reports first and applies on an explicit flag ([design-questions.md](design-questions.md), Q12).

## Step 7. Tests

Seed in setup hooks. Clean up in teardown or `finally`, not at the end of the test body. Pin the start state before asserting ([Mocha hooks](https://mochajs.org/#hooks)).

## Step 8. Reorder or atomicity?

Before suggesting "move X above Y", decide whether reordering closes the scenario.
- Two requests pass the same check and each writes a different document: snapshot isolation allows this write skew. Moving the check inside the transaction does not help. The fix is a unique (partial) index, a conditional update, or an idempotency key.
- **Guard at the write.** On any at-least-once path (queue consumer, retried request, double submit), the dedupe is a conditional write, unique key or idempotency key at the write itself, not a read earlier in the function ([AWS, idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)).
- Atomic is not idempotent. An atomic append under redelivery appends twice.
- A side effect after commit is lost if the process dies between commit and send. Only an outbox or an idempotent re-sync closes that gap.

Write the fix that closes the scenario, not the reorder that looks tidy.

## Example (invented)

```js
async function finalizeInvoice(req, res) {
  const inv = await Invoice.findOne({ _id: req.params.id });                     // R  (no tenant filter)
  if (inv.status === 'FINAL') throw new Conflict('already final');               // G  (outside the transaction)
  await runTransaction(async (session) => {                                      // A
    const no = await Counter.next('invoice', { session });                       // W
    await Invoice.updateOne({ _id: inv._id }, { status: 'FINAL', no }, { session }); // W
    await mailer.send(inv.customerEmail, renderInvoice(inv, no));                // X  (inside the transaction)
  });                                                                            // C
  res.send({ ok: true });                                                        // S
}
```

Tags: R G A [W W X] C S. Three candidates.
1. The first R has no tenant filter, so any tenant can finalize any invoice by id. **Bug**, tenancy floor.
2. G reads outside the transaction. Two clicks both see `DRAFT`; each takes an invoice number, and the last write wins, leaving a gap and two sent emails with different numbers. Reordering alone is not enough: make the write conditional and check it.
   ```js
   const r = await Invoice.updateOne(
     { _id: req.params.id, tenant_id: req.tenantId, status: 'DRAFT' },
     { status: 'FINAL', no }, { session });
   if (r.matchedCount === 0) throw new Conflict('already final');
   ```
3. X inside the transaction: a transient retry sends the email again with a fresh number. Queue it after commit.
