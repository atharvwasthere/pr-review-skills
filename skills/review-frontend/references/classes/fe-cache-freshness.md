---
id: fe-cache-freshness
title: Cache freshness - missing invalidation, forced refetch, fetching read as not ready
floor: false
severity_default: Should fix
signals:
  - 'invalidatesTags'
  - 'providesTags'
  - 'refetchOnMountOrArgChange:\s*true'
  - 'isLoading\s*\|\|\s*isFetching'
  - '\brefetch\(\)'
  - 'builder\.mutation'
  - 'invalidateTags\('
---

## Mechanism
Freshness should come from tag invalidation on every write path. Four ways it breaks:
- A new mutation does not invalidate the tag that represents the changed data. Other screens stay stale.
- A legacy writer (a thunk or a raw request) changes an entity that the query cache also holds, and never dispatches an invalidation.
- A forced refetch on every mount is used instead. With N consumers it fires N requests and flips the fetching flag N times.
- A background refetch flag is folded into "ready". Every refetch then looks like "not ready" and re-runs logic gated on readiness (seeds, auto-selects, validators).

A related ordering slip: invalidating even when the mutation failed, which refetches and can hide the failure.

## Diff signal
- A new mutation with no `invalidatesTags`, or tags that do not match what the list or detail queries provide.
- A legacy write to an entity that a query also caches, with no invalidation dispatched after it.
- `refetchOnMountOrArgChange: true`, or `refetch()` in a mount effect.
- `isLoading || isFetching` used as a readiness gate.

## False-positive trap
- A numeric staleness window for genuinely volatile data.
- `isFetching` used only for a spinner.
- A mutation that patches the cache directly with the server's response.
- A write whose data no query caches.

## Severity
Should fix. Bug when the stale value drives a later write, for example a stale balance used to allow a payment.

## Fix pattern
- Provide tags by what a query represents: entity type plus id, and a list tag.
- Invalidate those tags from every writer, including legacy ones (dispatch the cache util's invalidate action).
- Gate invalidation on success: return no tags when the mutation errored.
- Readiness means first successful load only. Keep the fetching flag for spinners.

## Example
```ts
// Before: editing a shipment never refreshes the shipment list.
updateShipment: builder.mutation<Shipment, ShipmentPatch>({
  query: ({ id, ...body }) => ({ url: `/shipments/${id}`, method: 'PUT', body }),
}),

// After
updateShipment: builder.mutation<Shipment, ShipmentPatch>({
  query: ({ id, ...body }) => ({ url: `/shipments/${id}`, method: 'PUT', body }),
  invalidatesTags: (result, error, { id }) =>
    error ? [] : [{ type: 'Shipment', id }, { type: 'Shipment', id: 'LIST' }],
}),
```
```ts
// Before: a background refetch re-runs the auto-select and replaces the user's choice.
const isReady = !isLoading && !isFetching;
// After
const isReady = isSuccess;
```
