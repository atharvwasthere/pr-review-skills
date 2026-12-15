# Downstream pass

A write or a contract change can break systems the diff never shows. Most of these failures return HTTP 200 and never reach server error tracking. This file is the generic sink model. The overlay's system map says which sinks exist and which models feed them.

## Gate: the per-model sink table

- Sink checks fire only for models the overlay's system map lists as feeding that sink ([overlay-contract.md](overlay-contract.md)).
- No overlay, or the model is not listed: do not assert a sink defect. Ask one **Question**: "Which sinks consume `<model>`?", with the search that would answer it (hooks on the model, change-stream or connector configs, index definitions).

## Sink cards

Each card: how the sink is fed, what breaks it, the diff signal.

### 1. Hook-fed sink (ORM hook → queue → analytics or search)
- Fed by: document hooks on save, insert, find-and-update.
- Breaks:
  - Bulk writes skip document hooks: update-many, bulk-write, raw driver calls, delete-many ([Mongoose middleware](https://mongoosejs.com/docs/middleware.html): save hooks do not run on updates). The sink goes stale while the source looks right.
  - The sync is called with the write result instead of the re-fetched documents.
  - A hook inside a transaction ships before commit, so an aborted transaction still syncs. It must queue after commit.
  - A new enum value that the sink's strict enum column lacks fails the whole insert. Widen the column first.
  - A new or renamed field is dropped until the sink's mapper and backfill are updated.
  - Hard deletes are never removed from append-only tables.
- Signal: a bulk write on a mapped model with no explicit re-sync; a new enum value on a mirrored field.

### 2. Change-data-capture sink (change stream → log → analytics)
- Fed by: every write, bulk writes included.
- Breaks:
  - A type change against the configured column type (integer parsing truncates decimals and wraps large values).
  - A rename: the column silently turns null.
  - A new field: absent until mapping, table change and backfill land.
  - One bad row can fail a whole batch and stall the topic.
  - Deletes and replaces may not be handled; check the connector.
- Signal: field type change, rename or removal on a captured collection.

### 3. Search index
- Fed by: hooks, change stream, or explicit index calls, each with a projection and often a whitelist of trigger fields.
- Breaks:
  - A dotted or positional update (`lines.0.price`, `customer.name`) does not match a top-level trigger-field list, so nothing reindexes.
  - A replace operation may be dropped by the indexer.
  - A new filter on a field the indexer never writes makes documents vanish from search.
  - An index name or version bumped in one repo but not the indexer; a mapping type change.
  - Reads right after a write miss it until refresh ([Elasticsearch refresh](https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-refresh.html), 1 s default). `refresh=true` on a hot path creates tiny segments.
- Signal: a new search filter or sort; a nested update on an indexed collection; index config changes.

### 4. Released mobile clients
- Old builds stay in use for months. Strict decoders turn small changes into whole-screen failures.
- Breaks:
  - A new enum value fails the whole response on a decoder with no unknown-case fallback. An optional property does not help: optional tolerates missing or null, not an unknown value.
  - A type change (number to string, scalar to object) fails decoding.
  - Null where a non-null field used to be crashes later, far from the cause.
  - A removed GraphQL field fails the whole query on old builds. Tightening an argument to non-null rejects old clients at validation, before any resolver runs.
  - A new required input field, or a validator that rejects unknown keys, returns 400 to old builds.
  - A removed route returns 404 unless stubbed.
- Evidence: decode failures are HTTP 200. Use client crash reporting, or request counts by platform and app version.
- Before a minimum-version gate: ask for the released version that contains the feature, and size the tail below it.
- Signal: response field, enum, type or nullability changes; GraphQL schema edits; new required inputs; route removal; version gates.

### 5. Embedded webviews
- Web pages running inside the apps. They may send a web platform header, so app-version gates do not apply and their traffic counts as web in monitoring.
- Signal: endpoints the webviews call; version gates that assume all non-web traffic is mobile.

### 6. Web form round-trip
- A form that GETs a document and PUTs it back.
- Rule: **GET doc → PUT doc must still validate.** A new default on read (`[]`, `null`) plus a validator that forbids or requires that key on write breaks every save from that form.
- Signal: a new default or computed field on a read path; a validator change on the matching write route.

### 7. Queue consumers and async jobs
- Breaks: a payload shape change breaks the consumer; delivery is at least once, so the consumer must be idempotent ([AWS SQS](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html)); a message over the size limit fails the producer.
- Signal: any change to a message body; a new consumer; a bulk producer.

### 8. Outbound webhooks and partner integrations
- Breaks: field renames or meaning changes break the receiver's system, which you cannot redeploy.
- Signal: changes to fields in an outbound payload or a synced entity.

### 9. Client-side downstream
- Other screens that share the same cache tag, store slice or shared component.
- End-to-end tests that locate elements by the text, role or layout the PR changes: search the test folder for the old string.

## Numeric limits

Structural limits stay in the review; they need no latency measurement ([evidence-gate.md](evidence-gate.md), rule 7). The values below are common defaults. The overlay's runtime facts hold the real ones; check them against your versions.

| Limit | Common default | Diff signal |
|---|---|---|
| Queue message size | SQS: 1 MiB (check the queue's setting) | one message carrying every row of an unbatched bulk insert |
| Document size | MongoDB: 16 MiB per document | unbounded array push; `$group` + `$push` over a tenant-sized set |
| Aggregation stage memory | MongoDB: 100 MB per stage unless spilling to disk is allowed | `$group` or `$sort` over an unbounded set |
| Sort or aggregate on `_id` or a text field | Elasticsearch: needs fielddata; heap-bound, trips the circuit breaker | a new sort on `_id` or an analyzed field |
| Search bulk request | Elasticsearch: capped by `http.max_content_length` (100 MB) | unbatched bulk indexing |
| Analytics SQL text | ClickHouse: `max_query_size` 256 KiB | id lists inlined into SQL, repeated per subquery |
| Request body | the server's body-parser limit | large batch endpoints |

## Sibling entry points into a sink

When the PR fixes or changes one writer of a mapped model, list the other writers of the same model: other services, bulk paths, scripts, consumers. Each must keep the sink correct. The general method is in [omissions.md](omissions.md), step 1.

## Production evidence

Use read-only sources. Run the query yourself when you have access; otherwise put it in the **Question**.
- Is this endpoint used, by which clients and versions, how hot: request counts by endpoint × platform × app version, with p50/p95, over 7 days.
- Did a release break something: error counts by status × platform × endpoint around the deploy time.
- Is the sink in sync: compare source and sink for the same ids (latest version per id) and the consumer's error logs and dead-letter queue depth.
- Is the sink ready for a new enum value: show the sink table's column definition.
