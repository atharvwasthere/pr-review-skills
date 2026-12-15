---
id: be-enum-status-buckets
title: Incomplete enum or status classification
floor: false
severity_default: Should fix
signals:
  - "if (status === X) ... else ... on an enum with more than two values"
  - "Set or array whitelist of statuses with a default branch"
  - "switch on an enum with a default that assigns a bucket"
  - "new enum value added without updating every consumer of the enum"
---

# Incomplete enum or status classification

## Mechanism
Code buckets an enum into groups ("in flight", "done", "billable") with a whitelist and a default. Every value not named falls into the default. When the enum has, or later gains, values like REJECTED, CANCELLED or ON_HOLD, they land in the wrong bucket: cancelled orders count as open, rejected requests block a delete, on-hold items get billed.

The same happens in reverse: a PR adds a new enum value, and the existing `if/else` and `switch` statements across the codebase send it to their default.

Invariant: status shown and acted on equals the real state.

## Diff signal
- `status === 'A' ? x : y` or `if/else` on a field whose enum has more than two values.
- `const OPEN = new Set([...])` with `else` treating the rest as one bucket.
- A `switch` whose `default` assigns a meaningful bucket instead of throwing or logging.
- A new value in an enum definition: grep every `switch`, whitelist and comparison on that enum.

## False-positive trap
- The enum genuinely has only the values handled. Open its definition and check.
- The default is deliberately "everything else" and the PR or a comment says why, and the premise holds for every current value.

## Severity
Should fix by default. Bug when a wrongly bucketed value moves money, blocks a user action, or shows a wrong total.

## Fix pattern
Map every enum value explicitly (a lookup keyed by the enum, typed so a missing key fails the build or a test). Make the default throw or log loudly. When adding an enum value, list every consumer in the PR and update or confirm each.

## Example
```js
// before: CANCELLED and REJECTED orders count as open commitments
const committed = orders.filter((o) => o.status !== 'CLOSED');

// after: every value is placed; unknown values are visible
const BUCKET = { DRAFT: 'none', APPROVED: 'committed', PARTIAL: 'committed',
  CLOSED: 'none', CANCELLED: 'none', REJECTED: 'none' };
const committed = orders.filter((o) => {
  const bucket = BUCKET[o.status];
  if (!bucket) throw new Error(`unbucketed order status ${o.status}`);
  return bucket === 'committed';
});
```
