---
id: audited-writes-need-an-actor
specializes: data-integrity
applies_to: ["src/**"]
source: "invented example"
---

# Writes to audited models name who did it

## Mechanism
`Order` and `Stock` keep a change history. A write without `opts.actorId` still succeeds, but the history row has no actor, so nobody can answer "who changed this?".

## Diff signal
A create or update on an audited model with no `actorId` in its options, including in scripts.

## False-positive trap
Models with no history. Reads.

## Severity
Should fix.

## Fix pattern
Pass the signed-in user's id, or the operator's id in a script.

## Example
```js
// before
await db.update('Stock', { _id, shopId }, { $set: { count } });
// after
await db.update('Stock', { _id, shopId }, { $set: { count } }, { actorId: user.id });
```
