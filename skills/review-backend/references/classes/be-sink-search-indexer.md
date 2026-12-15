---
id: be-sink-search-indexer
title: "Sink card: search index fed by an indexer"
floor: false
severity_default: Should fix
signals:
  - "new term or filter in a search query builder"
  - "dotted or positional $set ('items.0.name', 'vendor.name', 'lines.$.qty') on an indexed collection"
  - "replaceOne|findOneAndReplace on an indexed collection"
  - "sort or aggregation on _id or on a text field in a search query"
  - "index name, alias or mapping changed; refresh: true; search right after a write"
---

# Sink card: search index fed by an indexer

Generic shape: a change stream (or app listeners) feeds an indexer that projects each document into a search index. The indexer reindexes an update only when a changed key matches its trigger list. Fire this card only for collections the overlay's system map lists as indexed.

## Mechanism
- A new filter field that the indexer never writes makes documents disappear from search. The query is correct; the documents lack the field.
- Indexers that match top-level keys miss dotted or positional updates (`'vendor.name'`, `'lines.$.qty'`). The index goes stale. Check how the trigger list matches keys.
- `replace` events may be dropped by an indexer that only handles insert, update and delete.
- An index name, alias or mapping changed in one repo but not in the indexer breaks writes or reads.
- A mapping type change needs a reindex; strict mappings reject documents with the new shape.
- Search is near real time: a document is searchable only after a refresh (default 1 s). A search right after a write misses it. `refresh: true` in a bulk path creates many tiny segments.
- Sorting or aggregating on `_id` or a `text` field loads fielddata into heap. The fielddata circuit breaker (default 40% of heap; unverified here) rejects the query, and newer versions disable `_id` fielddata by default (unverified).
- Bulk requests are capped by `http.max_content_length` (default 100 MB; unverified). Keep bulk batches to a few MB.
- Deep pagination past `index.max_result_window` (default 10,000; unverified) fails; use `search_after`.

Invariant: a document that matches the query is found, with current values.

## Diff signal
See signals. Also: a new document type or status added to an index whose queries filter by type or status.

## False-positive trap
- The read after the write goes to the primary database, not search.
- The indexer matches dotted keys or reindexes the whole document on any change. Read its trigger code.
- The filter field already exists in every indexed document (show the indexer projection).

## Severity
Should fix by default. Bug when records vanish from a user-facing list or a query fails at current data size.

## Fix pattern
Add the field to the indexer projection and backfill before the filter ships. Update the whole parent key, or extend the trigger match, for nested changes. Sort on a keyword field. Read from the database after a write, or wait for the refresh in tests only. Batch bulk requests by size.

## Example
```js
// before: the new filter hides every document indexed before `isActive` existed
filters.push({ term: { isActive: true } });

// after: tolerate legacy documents until the backfill completes
filters.push({ bool: { should: [
  { term: { isActive: true } },
  { bool: { must_not: { exists: { field: 'isActive' } } } },
], minimum_should_match: 1 } });
```
