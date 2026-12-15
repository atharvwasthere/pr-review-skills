---
id: fe-wrong-entity-data
title: Wrong entity's data after an entity switch
floor: true
severity_default: Bug
signals:
  - '\|\|\s*state\.'
  - '\?\?\s*state\.'
  - 'case\s+\w*_(PENDING|REQUEST|ERROR|FAILURE|REJECTED)'
  - '\{\s*data\b[^}]*\}\s*=\s*use\w+Query\('
  - 'useParams\('
  - 'useState\(\s*(props\.)?\w+(Id|ID)\b'
---

## Mechanism
A screen is keyed by an id (route param, selected row, tab), but some piece of its state is not.
When the id changes, the old entity's data stays on screen under the new entity's header.
The user can then edit or submit it against the new entity.

Four common shapes:
- A reducer keeps the old value: `payload || state.x` on success, or pending and error cases that only flip a flag.
- A query hook's `data` is the last successful result for any argument. While B loads, or after B fails, it still holds A. `currentData` (or the library's equivalent) is the result for the current argument only.
- The router keeps the same component instance when only the param changes. Local `useState` survives the switch.
- A per-key map is filled, then an early `return` (after a toast or a guard) skips the line that clears the old key.

## Diff signal
- Reducer cases with `payload || state.` or `?? state.`, or pending/error cases that leave the entity slice untouched.
- `data` (not `currentData`) rendered on a screen whose query argument comes from a route param or a selection.
- `useState` seeded from an id prop or param inside a route component, with no `key={id}` on the route element.
- A new early `return` placed above existing reset or clear lines.

## False-positive trap
- Paged or filtered lists where showing the previous page while the next loads is intended. Ask only if a header, total or action button changes with the argument.
- Components that are not keyed by an entity at all.
- A parent that already remounts the child with `key={id}`. Read the parent before flagging.
- An early return on a branch the reset does not apply to. Enumerate the branches first.

## Severity
Bug when another entity's data can be shown under the current header or submitted.
Should fix when it only flashes during load and nothing can be submitted from it.

## Fix pattern
- Reducer: clear the entity slice on pending and on error. Never fall back to the previous value.
- Query hooks: render `currentData` on entity screens and show a loading state while it is undefined.
- Local state: `key={entityId}` on the route element, or derive the value instead of copying it.
- Early return: run the resets first, then bail.

## Example
```tsx
// Before: going from invoice 7 to invoice 8 shows 7's lines until 8 arrives, and forever if 8 fails.
const { data } = useGetInvoiceQuery(invoiceId);
return <InvoiceLines lines={data?.lines ?? []} />;

// After
const { currentData } = useGetInvoiceQuery(invoiceId);
if (!currentData) return <Spinner />;
return <InvoiceLines lines={currentData.lines} />;
```
```ts
// Before
case FETCH_CUSTOMER_SUCCESS: return { ...state, customer: action.payload || state.customer };
// After
case FETCH_CUSTOMER_PENDING: return { ...state, customer: null, loading: true };
case FETCH_CUSTOMER_SUCCESS: return { ...state, customer: action.payload, loading: false };
case FETCH_CUSTOMER_ERROR:   return { ...state, customer: null, loading: false };
```
