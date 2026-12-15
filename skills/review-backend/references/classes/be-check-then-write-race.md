---
id: be-check-then-write-race
title: Check-then-write race (guard not at the write)
floor: true
severity_default: Bug
signals:
  - "validate or findOne before tx_wrapper, result reused inside it"
  - "a read inside the transaction without the session"
  - "find-then-create on a record that must be unique"
  - "remaining = limit - used; then write"
  - "an in-memory or external lock guarding a database row"
---

# Check-then-write race (guard not at the write)

## Mechanism
Two requests (double tap, retry, two pods) both run the check, both pass, both write. The result is a double charge, a duplicate record, or a budget spent twice (CWE-367, time-of-check to time-of-use).

Moving the check inside the transaction helps only when both transactions write the same document, which forces a write conflict. Under snapshot isolation, two inserts of different documents still both commit (write skew). Then the guard must be at the write itself: a unique index, a conditional update (`updateOne` with the guard in the filter), or an idempotency key.

Where the truth lives matters. A lock in a cache beside a row in the database can drift from it. Keep the guard in the same system as the data it protects.

Gate: does concurrency exist here? A single-writer cron with no overlap has no race. Say why concurrency is possible (two clicks, client retry, at-least-once delivery, two replicas) or drop the finding.

Invariant: no double charge; one record per natural key.

## Diff signal
- `validate*()` or `findOne` before `tx_wrapper`, with its result passed into the callback and not re-read with the session.
- A read inside the callback without `{ session }`.
- `if (!(await X.findOne(key))) await X.create(...)` on something that must be unique.
- Arithmetic on a read value followed by a `$set` of the result (`balance - amount`), instead of a conditional `$inc`.
- A new lock in a cache or in memory guarding a database write.

## False-positive trap
- A unique index already exists on the natural key. Check the schema and the migrations.
- The write is an absolute upsert by id (idempotent by construction).
- Both transactions update the same document, so a write conflict serialises them.
- There is genuinely one writer. Show it.

## Severity
Bug when money, stock or a unique business record can double. Should fix for low-impact duplicates. Floor class (data integrity).

## Fix pattern
Put the guard in the write: a conditional update whose filter holds the invariant, a unique (partial) index on the natural key, or an idempotency key stored with the write. Re-read inside the transaction only when both writers touch the same document.

## Example
```js
// before: two concurrent spends both pass the check
const budget = await Budget.findOne({ _id: id, tenantId });
if (budget.remaining < amount) throw new Error('over budget');
await Budget.updateOne({ _id: id }, { $set: { remaining: budget.remaining - amount } });

// after: the guard is the write
const res = await Budget.updateOne(
  { _id: id, tenantId, remaining: { $gte: amount } },
  { $inc: { remaining: -amount } },
);
if (res.modifiedCount === 0) throw new ConflictError('over budget');
```
