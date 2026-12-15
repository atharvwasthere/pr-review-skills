---
id: server-data-lives-in-the-query-cache
specializes: structure
applies_to: ["src/**"]
source: "invented example"
---

# Server data lives in the query cache, not in a second store

## Mechanism
The team chose one query cache for server data. A second copy in a global store must be updated by every writer, and the one that forgets leaves a stale screen. Trade-off accepted: cache tags need care, in return for one source of truth.

## Diff signal
A new global-store slice that holds an API response; a forced refetch on every mount standing in for invalidation.

## False-positive trap
UI-only state (open panels, a draft form). Existing legacy slices being maintained.

## Severity
Should fix (trade-off).

## Fix pattern
Add an endpoint to the query API, provide tags for what it returns, and invalidate them from every writer.

## Example
```ts
// before: every writer must remember to update this copy
dispatch(setBooks(await api.get('/books')));
// after
const { data: books } = useListBooksQuery({ shopId });
```
