---
id: be-sink-cdc-pipeline
title: "Sink card: change-data-capture pipeline"
floor: false
severity_default: Should fix
signals:
  - "field renamed or removed on a collection the system map lists as CDC-mirrored"
  - "field type changed (int -> decimal, number -> string, scalar -> object)"
  - "new field that analysts or downstream reports need"
  - "replaceOne|findOneAndReplace on a CDC-mirrored collection"
  - "values that can be NaN or Infinity"
---

# Sink card: change-data-capture pipeline

Generic shape: the database change stream feeds a broker topic; a consumer maps fields by a per-collection config into a warehouse table (often a replacing engine keyed by tenant and id). It sees every write, bulk writes included, so it does not share the hook-fed sink's bulk-write gap. It has its own failure modes. Fire this card only for collections the overlay's system map lists as CDC-mirrored.

## Mechanism
- A renamed field becomes NULL in the warehouse column, silently. A removed field does the same.
- A type change against the configured column type corrupts values: an integer parse truncates decimals; values above 2^31 wrap in a 32-bit column; a scalar that becomes an object fails or stringifies.
- A new field is absent until the mapping config, the table DDL and a backfill all ship.
- `NaN` and `Infinity` are not valid in many row formats and can fail or corrupt a row.
- One bad row can fail a whole batch insert. If offsets are committed before the insert succeeds, a restart loses the batch; if not, the topic stalls.
- Deletes and replace events may not be propagated at all. Check the connector settings before assuming either way.
- Broker message size: Kafka's default maximum message is about 1 MB (`message.max.bytes`; unverified here). Very large documents can be rejected at the source connector.

Invariant: the warehouse column means the same thing as the source field.

## Diff signal
See signals. Also: a schema change on a mirrored collection with no matching config or DDL change in the pipeline repo.

## False-positive trap
- The collection is not in the system map's CDC list.
- The field is not mapped by the pipeline config (nobody reads it downstream).
- The change is additive and nobody downstream needs the new field yet. Mention it as a Question at most.

## Severity
Should fix by default. Bug when a type change corrupts stored values or a poison row can stall the topic.

## Fix pattern
Add, don't rename: write the new field alongside the old until the pipeline maps it. Change types with a new column and a backfill. Guard numeric fields against `NaN`/`Infinity` at the write. Ship config, DDL and backfill together and say so in the PR.

## Example
```js
// before: renames `qty` to `quantity`; the warehouse column `qty` turns NULL for new rows
lineSchema.add({ quantity: Number });
lineSchema.remove('qty');

// after: expand first; contract after the pipeline maps `quantity` and backfills
lineSchema.add({ quantity: Number });
lineSchema.pre('save', function syncLegacyQty() { this.qty = this.quantity; });
```
