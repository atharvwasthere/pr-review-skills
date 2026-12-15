---
id: be-snapshot-delta
title: Pending change measured against a saved snapshot
floor: true
severity_default: Bug
signals:
  - "a field that stores a copy of the previous or approved version"
  - "pending = own rows minus copied rows"
  - "a lookup by current lines ('seats.showId': id) on a record that also keeps a copy"
  - "unit, currency or id migration on a record type that keeps copies"
---

# Pending change measured against a saved snapshot

## Mechanism
A waiting change request often counts only its difference: its own rows minus a saved copy of the approved version. The running total then depends on two things staying true: what the request added on entry is exactly what its exit removes, and the copy stays in the same unit and version as the total.

Five ways it breaks:
- **An exit is missed.** Approve, reject, withdraw, delete, back to draft, auto-approve on edit, and bulk scripts must all remove the difference and drop the copy.
- **The removed line is invisible.** A request that dropped item X has no X line, only X in its copy. A lookup by current lines misses it.
- **The copy is not converted.** A unit, currency or id change rewrites totals and live rows but not the copy. The exit then subtracts the old unit from the new one.
- **A reader assumes a positive number.** A difference can be negative. Rates (`|amount| / |qty|`), `> 0` filters and "nothing pending" checks go wrong.
- **The copy comes from the client.** It is server-owned; an update route that accepts it lets a caller move totals.

Invariant: entry and exit cancel out exactly; data integrity.

## Diff signal
- A new `*_snapshot`, `previous_*` or `approved_*` field on a record with a status.
- Arithmetic of the form `own - copy` feeding a stored total.
- `$unset` of the copy on some status changes but not all.
- A blocking check or a repair script that finds affected records by their current lines only.

## False-positive trap
- The total is recomputed from scratch on every read, so nothing can drift.
- The copy is display-only history.
- The "open records" check already blocks the migration through another record. Confirm it for a fully completed parent too.

## Severity
Bug when a stored total stays wrong after the request is gone. Follow-up when the wrong value is display-only and ends with the request.

## Fix pattern
List every exit in one place and share one function. Search by current lines **or** copied lines. Convert the copy in the same write as the totals, or refuse the migration while a copy exists. Strip the copy from client input explicitly and test that.

## Example
```js
// before: a change request that removed the show has no seat line for it, so it is missed
const open = await ChangeRequest.find({ tenantId, status: 'WAITING', 'seats.showId': showId });

// after: the saved copy counts as "involves this show" too
const open = await ChangeRequest.find({
  tenantId,
  status: 'WAITING',
  $or: [{ 'seats.showId': showId }, { 'approvedSeats.showId': showId }],
});
```
