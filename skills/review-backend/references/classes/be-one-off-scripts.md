---
id: be-one-off-scripts
title: Unsafe one-off scripts, migrations and backfills
floor: false
severity_default: Should fix
signals:
  - "new file under scripts/, migrations/, commands/ or a one-off runner folder"
  - "updateMany|bulkWrite|deleteMany|$set without a dry-run or --apply flag"
  - "find() with no cursor or batch over a whole collection"
  - "script knobs read from environment variables; process.exit inside try/finally"
  - "a script that reimplements a transition an app service already has"
---

# Unsafe one-off scripts, migrations and backfills

## Mechanism
Scripts write to production in bulk, often once, often with no review of the run. They skip what the app's normal path does:
- validators (`$set` and `updateMany` skip schema validators and save hooks);
- audit fields (who changed it, why; often a write option such as `audit_actor`);
- sink re-sync (hook-fed analytics stores miss bulk writes, see `be-sink-hook-fed-analytics-store`);
- tenant scope (a script meant for one tenant that runs on all).

Other common failures: writes by default with no dry run; unbounded `find()` loaded into memory; not resumable (the query does not exclude rows already done, no checkpoint); knobs passed in environment variables that leak into the next run; `process.exit` inside `try`/`finally` that skips cleanup; a re-insert into an analytics store without purging the old rows; independent writes sharing one transaction session run through a parallel executor instead of a plain sequential loop.

A script that edits a record by hand must change every field readers use for that concept. Moving a row in time means every date field the readers sort or group by. Soft-deleting means every field the validators require for the deleted state. Copy what the app's own operation does; better, call it.

Reversibility: anything destructive reports by default and needs `--apply` to write. Anything that runs on every release stays minimal. Every deploy-time step answers "what is the undo?".

Invariant: a script is reversible, scoped, and leaves data the app itself could have produced.

## Diff signal
- A new script with writes and no `--apply` (or equivalent) gate.
- `Model.find(query)` with no cursor, batch size or limit over a large collection.
- Queries inside the per-row loop instead of data loaded once and checked in memory.
- A query that does not exclude already-migrated rows, and no checkpoint.
- No tenant flag, or a tenant flag that is optional.
- Manual `$set` of status or delete fields where an app service performs the same transition.
- No backup, report file or undo described in the PR.

## False-positive trap
- A fix that targets a few explicit ids, with a backup taken and the ids in the PR.
- A migration framework that already wraps dry-run, batching and checkpointing. Read the runner (`script_runner`) before asking for them.
- A read-only report script.

## Severity
Should fix by default. Bug when the script can write data the app could never produce (missing required fields, wrong tenant, skipped audit on an audited model), or cannot be undone and has no backup.

## Fix pattern
Report by default, write with `--apply`. Scope by a required tenant flag. Stream with a cursor and batch the writes. Make the query skip rows already done. Reuse the app's service function for the transition. Pass the audit actor. Re-sync hook-fed sinks for the touched ids. Write the undo (or the backup location) in the PR.

## Example
```js
// before: writes on every run, all tenants, no audit, skips the app's close logic
await Ticket.updateMany({ status: 'STALE' }, { $set: { status: 'CLOSED' } });

// after
const apply = argv.includes('--apply');
const tenantId = requireArg('--tenant-id');
const cursor = Ticket.find({ tenantId, status: 'STALE' }).cursor({ batchSize: 500 });
for await (const t of cursor) {
  report.push({ id: t._id, from: t.status });
  if (apply) await ticketService.close(t._id, { audit_actor: SCRIPT_USER, reason: 'stale cleanup' });
}
writeReport(report); // the undo reads this file
```
