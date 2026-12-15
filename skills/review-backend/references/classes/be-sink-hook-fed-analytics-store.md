---
id: be-sink-hook-fed-analytics-store
title: "Sink card: analytics store fed by model hooks"
floor: false
severity_default: Bug
signals:
  - "updateMany|updateOne|bulkWrite|deleteMany|replaceOne|collection\\.(update|insert|delete) on a model the system map lists as hook-synced"
  - "sync function called with a write result instead of documents"
  - "new enum value on a field the analytics store keeps in an enum column"
  - "new or renamed field on a hook-synced model"
  - "insertMany of many rows on a hook-synced model"
---

# Sink card: analytics store fed by model hooks

Generic shape: a model's save hooks send the document to a queue; a processor maps it column by column into an analytics store (often ClickHouse with a replacing engine). The app may also read that store for user-facing numbers. Fire this card only for models the overlay's system map lists as hook-synced.

## Mechanism
- ODM save hooks do not run on `updateOne`, `updateMany`, `bulkWrite`, `deleteMany`, `replaceOne` or native-driver writes. Query middleware for those is separate and often not registered. The analytics copy goes stale silently.
- A sync helper called with the result of `updateMany` (counts, not documents) sends junk.
- `findOneAndUpdate` hooks receive whatever document the query returned. Without the option that returns the updated document, the store gets the old version.
- A new enum value not yet in the store's enum column fails the whole insert. The batch retries, then lands in the dead-letter queue.
- A new or renamed field is dropped until the processor maps it and the table has the column. A backfill is needed for old rows.
- Hard deletes are never removed from an append-only store.
- A write that does not bump the version column ties with the previous row.
- A hook that sends inside a transaction publishes rows that may never commit (use `after_commit`).
- `insertMany` of many rows packed into one message can exceed the queue's message size limit, so the whole write fails.

Numeric limits:
- SQS maximum message size: 1 MiB (raised from 256 KiB in 2025). A queue's `MaximumMessageSize` attribute can be set lower, and other hops (SNS, Lambda async invoke, an API gateway) may cap lower. Unverified here: check the queue attribute and every hop.
- SQS visibility timeout: default 30 s, maximum 12 h. After `maxReceiveCount` receives, messages go to the dead-letter queue.
- ClickHouse `max_query_size`: default 256 KiB for the statement text.

Invariant: the analytics copy matches the primary store for every write path.

## Diff signal
See signals. Also: a new hard delete, a write with timestamps disabled, a new field added to a synced model with no processor or DDL change in the companion repo.

## False-positive trap
- The model is not in the system map's hook-synced list.
- Query middleware for the bulk operation is registered and sends the updated documents. Read it.
- The store is fed by change data capture, not hooks (see `be-sink-cdc-pipeline`). A CDC copy looking correct says nothing about a hook-fed copy of the same collection.

## Severity
Bug when user-facing numbers read from the store go wrong, or inserts fail. Should fix when only internal analytics drift. If you cannot see the processor or the table schema, ask with the exact check (`SHOW CREATE TABLE`, processor mapping file, dead-letter depth).

## Fix pattern
After a bulk write, re-fetch the touched documents and call the re-sync helper. Widen the enum column one release before the writer emits the new value. Add the processor mapping, DDL and backfill with the new field. Use soft deletes or an explicit delete event. Batch `insertMany` sends under the message limit. Queue sends with `after_commit`.

## Example
```js
// before: status changes never reach the analytics copy
await Shipment.updateMany({ tenantId, batchId }, { $set: { status: 'DELIVERED' } });

// after
await Shipment.updateMany({ tenantId, batchId }, { $set: { status: 'DELIVERED' } });
const touched = await Shipment.find({ tenantId, batchId }).lean();
await analyticsSync.resync('shipments', touched);
```
