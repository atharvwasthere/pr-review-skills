---
id: be-tx-side-effects
title: Side effects and misuse inside a transaction
floor: true
severity_default: Bug
signals:
  - "queue send, notification, email, HTTP call, search index or analytics sync inside a tx_wrapper callback"
  - "Promise.all inside a transaction callback"
  - "an operation inside the callback without the session option"
  - "try/catch inside the transaction body that swallows an error"
  - "retry on duplicate key inside the same transaction"
---

# Side effects and misuse inside a transaction

## Mechanism
- MongoDB's callback transaction API retries the whole callback on a transient error. A queue message, email or HTTP call inside it fires once per attempt, including attempts that abort.
- If the transaction aborts, downstream stores (search, analytics, other services) already received rows that never committed.
- Mongoose does not support parallel operations on one session. `Promise.all` inside the callback can fail or misbehave.
- An operation that omits the session runs outside the transaction and commits even when the rest rolls back.
- A `try/catch` inside the callback that swallows an error lets the transaction commit partial work.
- After a duplicate-key error the transaction is already aborted; retrying inside it does not help.

After commit is also not perfectly safe: if the process dies between commit and the side effect, the effect is lost. Only an outbox row or an idempotent re-sync closes that gap.

Invariant: what other systems see equals what committed, once.

## Diff signal
- New queue send, notify, event fire, `fetch`/`axios`, search `index` or analytics sync inside the `tx_wrapper` callback, or in a model hook that runs inline during a transactional write.
- `Promise.all` or `map(async ...)` over writes inside the callback.
- A write inside the callback without `{ session }`.
- `catch` blocks inside the callback that do not rethrow.

## False-positive trap
- The send goes through `after_commit` (queued while the session is in a transaction, run after commit).
- An outbox row written inside the transaction is the right pattern.
- Serial `await` of each write inside the callback is required, not slow code.
- The write runs outside any session, so inline is fine.

## Severity
Bug when an external effect can repeat or publish uncommitted data (duplicate emails, phantom analytics rows, a charge that rolled back). Should fix for parallel operations on a session that have not failed yet. Floor class (data integrity).

## Fix pattern
Queue external effects with `after_commit`, or write an outbox row inside the transaction. Run writes sequentially with the session. Let errors abort the transaction. For a unique conflict, use one atomic upsert instead of catch-and-retry.

## Example
```js
// before: email goes out on every retry, even if the transaction aborts
await tx_wrapper(async (session) => {
  await Order.updateOne({ _id: id }, { status: 'APPROVED' }, { session });
  await mailer.send(approvedEmail(id));
});

// after
await tx_wrapper(async (session) => {
  await Order.updateOne({ _id: id }, { status: 'APPROVED' }, { session });
  after_commit(session, () => mailer.send(approvedEmail(id)));
});
```
