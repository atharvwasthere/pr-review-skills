---
id: be-null-and-lean-reads
title: Null crashes and lean read shape
floor: true
severity_default: Bug
signals:
  - "new schema field with a default, read through .lean()"
  - "doc.id, a virtual or a getter used on a lean result"
  - "ObjectId compared with === or !=="
  - "property access on an optional field or a populated ref without a guard"
  - "if (value) or value || fallback on a field where 0, '' or false is valid"
---

# Null crashes and lean read shape

## Mechanism
`lean()` returns plain objects. It skips defaults, virtuals, getters, setters and casting. Consequences:
- A new schema field with a `default` is missing on legacy documents read through `lean()`. The code that assumes the default sees `undefined`.
- `doc.id` (a virtual) is `undefined`; only `_id` exists.
- `_id` is an ObjectId. `a._id === b._id` is false for equal ids.

Optional fields and populated references are `null` or missing on old data, deleted parents or partial writes. A dereference crashes the request or the job.

Truthiness checks drop valid values. `if (discount)` skips 0. `status || 'DRAFT'` overwrites an enum whose first value is 0.

Invariant: every legacy and edge-case document reads without crashing and with the right value.

## Diff signal
- A new field with `default:` in a schema, with readers that use `.lean()` or a `db_wrapper` read whose lean flag is on.
- `.id`, a virtual or a getter used on a lean result.
- `===` or `!==` between ObjectIds, or `includes(id)` on an ObjectId array.
- `x.y.z` where `y` is optional, populated, or added in this PR.
- `if (value)` or `value || fallback` where 0, empty string or false is a valid value.

## False-positive trap
- A migration has backfilled the field on every document. Find it and its run.
- A lean-defaults or lean-virtuals plugin is installed for that schema.
- The read path does not use lean. Check the `db_wrapper` default before flagging.
- The field is required at write time and has been since the collection was created.

## Severity
Bug when a reachable document crashes a request or computes a wrong value. Should fix when only data that no longer exists could trigger it; say how you checked. Floor class (null-crash).

## Fix pattern
Default at the read (`doc.field ?? DEFAULT`) or backfill first. Compare ids with `.equals()` or as strings. Use `?.` with a real fallback, not a silent skip. Use `??` and explicit `=== undefined` checks where 0 is valid.

## Example
```js
// before: legacy docs have no `reminderDays`; lean skips the schema default
const tasks = await Task.find({ tenantId }).lean();
for (const t of tasks) scheduleReminder(t, t.reminderDays * DAY_MS); // NaN for legacy docs

// after
for (const t of tasks) scheduleReminder(t, (t.reminderDays ?? DEFAULT_REMINDER_DAYS) * DAY_MS);
```
