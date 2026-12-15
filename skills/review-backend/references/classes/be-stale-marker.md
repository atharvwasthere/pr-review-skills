---
id: be-stale-marker
title: "Out of date" marker set in the wrong place or never re-set
floor: false
severity_default: Should fix
signals:
  - "a *_changed_at, is_stale or dirty flag beside a saved summary"
  - "a marker write before the data write"
  - "a filter that skips locked or archived records when marking"
  - "a job that marks first and can abort later"
---

# "Out of date" marker set in the wrong place or never re-set

## Mechanism
A saved summary (a report draft, a published page, a cached total) is trusted until a marker says its inputs changed. The marker is only as good as the paths that set it.

- **Marked before the write only.** A rebuild that starts between the marker and the write reads old data, then clears the marker. Mark after the write; mark before as well if a crash in between matters.
- **Skipped while locked, forgotten on unlock.** Locked records are left unmarked on purpose. When they are unlocked, nothing marks them, so an old summary looks current.
- **Marked by a job that then aborts.** The inputs did not change, yet the summary is refused as out of date.
- **A writer that never marks.** A new write path (import, admin edit, script) changes the inputs silently.

Invariant: a summary shown as current matches its inputs.

## Diff signal
- A marker write next to, but not after, the data write.
- `$nin: lockedPeriods` or similar in the marking query, with no matching change in the unlock path.
- An abort or `throw` below a marker write.

## False-positive trap
- The marker and the data are written in one transaction, and the rebuild reads in one snapshot.
- A version number compared on read already catches the change.

## Severity
Bug when a stale summary is sent, filed or paid on. Should fix when it only blocks or confuses. A window of one database round trip needing two people is a Follow-up.

## Fix pattern
Keep marking locked records, and let readers ignore the marker while the lock holds. Or mark on unlock. Let an aborting job mark only after its results are published. Prefer comparing versions on read to a flag that every writer must remember.

## Example
```js
// before: locked months are skipped, and unlock() never marks them
await Summary.updateMany({ tenantId, month: { $gte: from, $nin: lockedMonths } }, { $set: { staleAt: now } });

// after: always mark; a locked month keeps showing what was published
await Summary.updateMany({ tenantId, month: { $gte: from } }, { $set: { staleAt: now } });
const isOutOfDate = Boolean(summary.staleAt) && !month.isLocked;
```
