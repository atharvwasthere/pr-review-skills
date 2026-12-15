---
id: be-release-order
title: Deploy and data-change order
floor: false
severity_default: Should fix
signals:
  - "new $match, filter or index on a field that existing documents lack"
  - "search mapping or analytics column change shipped together with its writer"
  - "enum value added on the writer before the sink or client schema accepts it"
  - "reseed or reset step that runs before existing data is preserved"
  - "PR description lists deploy steps or a manual run; new minimum client version"
---

# Deploy and data-change order

## Mechanism
A schema or data change is safe only in this order: expand (add the new field, accept both shapes) → backfill → switch readers → contract (remove the old shape). Skipping or reordering a step breaks the window between deploys.

- A reader that filters on a new field before the backfill hides every legacy record.
- A writer that emits a new enum value before the analytics column, search mapping or client decoder accepts it fails inserts or crashes old clients.
- A reseed that runs before preserving what users customised wipes their data.
- A strict mapping change before the indexer sends the field rejects documents.
- A minimum client version meant to require a feature must name a release that actually contains it. Ask for the release tag.

Invariant: every intermediate deploy state serves correct data.

## Diff signal
- A new `$match`, search filter or analytics `WHERE` on a field added in this PR, with no backfill and no legacy fallback.
- A new enum value in the writer with no matching change (or prior release) for the analytics enum column, the search mapping or the clients.
- A seed or reset script ordered before a preserve or migrate step.
- Deploy steps in the PR body, or a script that must run before or after deploy.
- A new client version floor.

## False-positive trap
- The field is new, and the new filter reads only documents written after it (state why).
- The consumer already accepts unknown values (lenient decoder, string column).
- The deploy pipeline enforces the order (migration step before app start). Read it.

## Severity
Should fix by default. Bug when an intermediate state loses data, hides records or locks users out, and nothing in the PR prevents it.

## Fix pattern
Split into ordered steps, each safe alone. Read with a legacy fallback until the backfill is done. Widen sink and client schemas one release before the writer emits. Preserve before reseed. Write the deploy order and the undo for each step in the PR.

## Example
```js
// before: legacy tickets have no `channel`; the list goes empty until a backfill nobody scheduled
const filter = { tenantId, channel: req.query.channel ?? 'web' };

// after: legacy fallback until the backfill completes
const channel = req.query.channel ?? 'web';
const filter = channel === 'web'
  ? { tenantId, $or: [{ channel: 'web' }, { channel: { $exists: false } }] }
  : { tenantId, channel };
```
