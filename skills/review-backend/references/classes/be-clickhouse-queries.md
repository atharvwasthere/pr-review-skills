---
id: be-clickhouse-queries
title: ClickHouse read and write semantics
floor: false
severity_default: Should fix
signals:
  - "SELECT from a ReplacingMergeTree or append-only table without FINAL, argMax or ROW_NUMBER"
  - "WHERE on a mutable column inside the dedup subquery"
  - "ALTER TABLE ... UPDATE|DELETE in a request path or live backfill"
  - "an id list interpolated into SQL, especially more than once"
  - "version column inside ORDER BY; write that does not bump the version"
---

# ClickHouse read and write semantics

## Mechanism
- `ReplacingMergeTree` removes duplicates only during background merges, at an unknown time, and does not guarantee their absence. A plain `SELECT` returns every version of a row until a merge runs.
- Filtering a mutable column (status, a latest flag) in the same scope as the dedup keeps an old version that matched the filter, even though the newest version no longer does. The query double counts or shows a stale row.
- Mutations (`ALTER ... UPDATE/DELETE`) are asynchronous, rewrite whole parts and are not atomic. In a request path they are slow and their effect is not visible right away.
- A statement longer than `max_query_size` fails at parse time. The default is 256 KiB. An inlined id list repeated in several subqueries hits it at tenant scale.
- The version column must not be in `ORDER BY` (the sorting key). If it is, each version is a distinct row and is never replaced.
- Two writes with the same version value tie, and dedup picks one arbitrarily.

Invariant: one current row per entity in every read.

## Diff signal
- A new query on a replacing or append-only table with no `FINAL`, no `argMax(col, version)` and no `ROW_NUMBER() OVER (PARTITION BY id ORDER BY version DESC) = 1`.
- `WHERE status = ...` or `WHERE is_current = 1` at the same level as the dedup.
- `ALTER TABLE ... UPDATE` or `DELETE` called from a service or an API handler.
- A template string that joins ids into the SQL, more than once in one statement.
- A DDL whose `ORDER BY` includes the version column.

## False-positive trap
- Insert-only event tables where the same row is never written twice.
- Immutable keys (tenant, id, creation date) may be filtered before the dedup.
- Small fixed lists inlined once are fine.
- `FINAL` cost is acceptable on small or well-partitioned tables; do not demand argMax rewrites without numbers.

## Severity
Should fix by default. Bug when the read feeds a user-facing total, a billing number or a decision.

## Fix pattern
Dedup first, filter after. Pass id lists as a parameter or a temporary table, once. Keep mutations to offline maintenance. Keep the version column out of the sorting key, and make every write bump it.

## Example
```sql
-- before: an older version with status='OPEN' survives the dedup filter
SELECT sum(amount) FROM (
  SELECT id, amount, ROW_NUMBER() OVER (PARTITION BY id ORDER BY version DESC) rn
  FROM orders WHERE tenant_id = {t:String} AND status = 'OPEN'
) WHERE rn = 1;

-- after: dedup on immutable keys, then filter the current version
SELECT sum(amount) FROM (
  SELECT id, amount, status, ROW_NUMBER() OVER (PARTITION BY id ORDER BY version DESC) rn
  FROM orders WHERE tenant_id = {t:String}
) WHERE rn = 1 AND status = 'OPEN';
```
