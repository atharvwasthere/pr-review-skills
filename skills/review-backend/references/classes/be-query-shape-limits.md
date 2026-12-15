---
id: be-query-shape-limits
title: Query shape, unbounded loads and hard limits
floor: false
severity_default: Should fix
signals:
  - "await inside a loop over a list (findOne, getById, HTTP call)"
  - "list endpoint or job without limit or projection"
  - "$lookup before $match/$limit; .filter( after a paginated query"
  - "$group with $push over an unbounded set"
  - "new compound index definition"
---

# Query shape, unbounded loads and hard limits

## Mechanism
Structural cost problems are visible in the diff and do not need a benchmark:
- N+1: one query per item in a loop.
- Unbounded loads: a list endpoint or job with no limit or projection loads a whole tenant into memory.
- Stage order: `$lookup` before `$match` or `$limit` joins every row before discarding most.
- Filter after paginate: `$skip`/`$limit` and then a JavaScript `.filter()` returns short pages and a wrong total.
- `$group` with `$push` over an unbounded set hits the 16 MiB document limit.
- Compound indexes not in Equality, Sort, Range order force in-memory sorts.
- Real data shape: very large lists, long names, near-duplicate names ("cement", "cements", "cement 1kg"). Search normalisation and pagination must hold at that size.

Latency-magnitude claims ("3x faster", "this is the hot path") need a measurement. Route them to a performance review. Structural problems and hard limits stay as findings.

Invariant: cost grows with the page, not with the tenant.

## Diff signal
- `for (...) { await X.findOne(...) }` or `Promise.all(items.map((i) => X.findOne(...)))` over an unbounded list.
- `find(query)` without `limit` and projection on a list path.
- `$lookup` above `$match`, `$skip` or `$limit`; `.filter(` on a paged result.
- `$push` inside `$group` with no bound.
- A new index whose range field comes before the equality or sort field.

## False-positive trap
- The aggregation optimizer already moves an independent `$match` earlier and coalesces `$sort` with `$limit`. Do not flag those orders.
- `$limit` before `$lookup` is wrong if a later `$match` filters on the lookup output.
- Loops over a small fixed set are fine.
- Serial awaits inside a transaction are required.
- Cost claims without an explain plan or a measurement are not findings, whether ours or the author's.

## Severity
Should fix by default. Bug when a hard limit (16 MiB document, request size, timeout) is reachable at current data size, or when filter-after-paginate returns wrong results.

## Fix pattern
Batch reads with `$in` and a lookup map built once. Add limit and projection. Put `$match` and `$limit` before `$lookup` unless a later stage filters on it. Filter in the query, not after paging. Bound `$push` or page the group. Order index keys Equality, Sort, Range.

## Example
```js
// before: one query per line item
for (const line of order.lines) {
  line.product = await Product.findOne({ _id: line.productId, tenantId });
}

// after: one query, map built once
const ids = order.lines.map((l) => l.productId);
const products = await Product.find({ _id: { $in: ids }, tenantId }).select('name unit price').lean();
const byId = new Map(products.map((p) => [String(p._id), p]));
for (const line of order.lines) line.product = byId.get(String(line.productId));
```
