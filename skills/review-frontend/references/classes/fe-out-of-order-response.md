---
id: fe-out-of-order-response
title: Out-of-order response overwrites the newer one
floor: true
severity_default: Bug
signals:
  - 'useEffect\('
  - 'dispatch\(\s*(fetch|load|get)\w*\('
  - 'await\s+(fetch|get|load)\w*\('
  - '\.then\('
  - 'AbortController'
  - 'debounce'
---

## Mechanism
Two requests for different keys are in flight. The older one resolves last and overwrites the newer result.
Search-as-you-type, tab switches and entity switches all produce this.
Plain effect fetches and thunks have no built-in guard.
Debouncing narrows the window but does not close it.

Query-cache hooks keyed by argument are safe for a different reason: each argument gets its own cache entry.
That holds only if the consumer reads the current-argument value (see `fe-wrong-entity-data`).
Do not assume the cache layer aborts the HTTP call on unmount or argument change.
That depends on whether the base query forwards the abort signal; read it before relying on it.

## Diff signal
- An effect or thunk that fetches by an id, query string or tab, with no cleanup, no ignore flag and no request-key check.
- A thunk that does not pass an abort `signal` to the HTTP helper.
- A reducer success case that writes the payload without checking it belongs to the latest request.

## False-positive trap
- Query-cache hooks read through the current-argument value.
- A fetch whose key cannot change during the component's life (fixed id, mount-only).
- Requests that are serialised on purpose (a queue, a disabled control while loading).

## Severity
Bug when the wrong result can be shown for the current key or saved. Should fix when it only flickers.

## Fix pattern
Pick one and apply it at the place that writes the result:
- Effect: an `ignore` flag set in cleanup, or an `AbortController` whose signal reaches the request.
- Thunk and reducer: store the requested key on pending; drop a success whose key is no longer current.
- Or move the read to a query-cache hook keyed by the argument.

## Example
```tsx
// Before: typing "ab" then "abc" can end showing results for "ab".
useEffect(() => {
  searchProducts(term).then(setResults);
}, [term]);

// After
useEffect(() => {
  let ignore = false;
  searchProducts(term).then((rows) => { if (!ignore) setResults(rows); });
  return () => { ignore = true; };
}, [term]);
```
