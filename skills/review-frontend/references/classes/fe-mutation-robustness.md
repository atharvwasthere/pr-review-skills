---
id: fe-mutation-robustness
title: Double submit, optimistic update without undo, remote write before local check
floor: false
severity_default: Should fix
signals:
  - 'onSubmit'
  - 'use\w+Mutation\('
  - 'onQueryStarted'
  - 'updateQueryData'
  - 'patchResult'
  - 'disabled=\{'
  - 'onKeyDown'
---

## Mechanism
- Double submit: no in-flight guard, so a double click, or Enter plus a click, sends the create twice.
- Optimistic patch with no undo: the cache shows the change; the request fails; the screen keeps showing it.
- Remote write before the local check: a network call fires, then a local validation refuses the save.
  The server already holds half of the change.
- A second write fires before the first is confirmed, so the second runs on assumptions the first may break.

## Diff signal
- A submit handler or button with no disabled-while-pending state.
- `onQueryStarted` with `updateQueryData` and no `undo()` in a catch.
- A handler that awaits a request, then runs validation that can return early.
- Two sequential writes where the second does not wait for or check the first.

## False-positive trap
- Idempotent endpoints (a PUT of the same state) or a server-side idempotency key.
- A form library that already blocks resubmission while submitting. Read its config.

## Severity
Should fix. Bug when a duplicate creates a record or a charge, or a half-applied change is persisted.

## Fix pattern
- Disable the submit control while pending, and guard the handler itself.
- `const patch = dispatch(updateQueryData(...)); try { await queryFulfilled } catch { patch.undo() }`.
- Validate everything locally first, then write.
- Chain dependent writes on the confirmed result of the previous one.

## Example
```tsx
// Before: two clicks create two refunds.
<Button label="Refund" onClick={() => createRefund({ orderId, amount })} />

// After
const [createRefund, { isLoading }] = useCreateRefundMutation();
<Button label="Refund" disabled={isLoading} onClick={() => !isLoading && createRefund({ orderId, amount })} />
```
