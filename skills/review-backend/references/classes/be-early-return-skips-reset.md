---
id: be-early-return-skips-reset
title: Early return skips a reset or linked update
floor: false
severity_default: Should fix
signals:
  - "new `if (...) return` above existing reset, cache-clear or linked-status lines"
  - "length === 1 or 'already done' shortcut placed before a filter or cleanup"
  - "continue added in a loop above per-item bookkeeping"
---

# Early return skips a reset or linked update

## Mechanism
A new shortcut (`if (nothingToDo) return`) is placed above lines that must run on every path: resetting linked records' status, clearing a cache key, releasing a lease, removing a pending marker, applying a filter. On the shortcut path those lines never run. Linked records keep the old status, a cache keeps stale data, a lock stays held.

Invariant: every exit path leaves linked state consistent.

## Diff signal
- A new early `return`, `throw` or `continue` above existing statements that reset, clear, release or update linked records.
- A "single candidate" shortcut (`if (items.length === 1) return items[0]`) above a filter that would have removed it.
- A guard clause added to the top of a delete or cancel function that also cleans up dependants.

## False-positive trap
- The skipped lines do not apply on that branch. List the branches and show it.
- The cleanup happens in a `finally` or a caller.

## Severity
Should fix by default. Bug when the skipped line leaves money, stock or a user-visible status wrong.

## Fix pattern
Do the resets first, then return. Or move cleanup into `finally`. When adding a shortcut, read every line below it and decide for each whether the shortcut path needs it.

## Example
```js
// before: deleting a payment with no allocations skips reopening its linked invoices
async function deletePayment(id, session) {
  const payment = await Payment.findById(id).session(session);
  if (payment.allocations.length === 0) return Payment.deleteOne({ _id: id }, { session });
  await Invoice.updateMany({ paymentId: id }, { $set: { status: 'OPEN' }, $unset: { paymentId: 1 } }, { session });
  await Payment.deleteOne({ _id: id }, { session });
}

// after: linked invoices are reopened on every path
async function deletePayment(id, session) {
  await Invoice.updateMany({ paymentId: id }, { $set: { status: 'OPEN' }, $unset: { paymentId: 1 } }, { session });
  await Payment.deleteOne({ _id: id }, { session });
}
```
