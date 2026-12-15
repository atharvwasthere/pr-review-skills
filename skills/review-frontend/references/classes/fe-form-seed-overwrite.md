---
id: fe-form-seed-overwrite
title: Form seed or merge effect re-runs and overwrites typed input
floor: true
severity_default: Bug
signals:
  - '\breset\('
  - '\bsetValue\('
  - 'set(Form|Values|Draft)\w*\('
  - 'useEffect\([^)]*isFetching'
  - 'initialValues'
  - 'location\.state'
---

## Mechanism
An effect seeds or merges form state from outside data: a query result, route state, or props.
Its dependencies include something that changes after the user starts typing:
the query result object, `isFetching`, a loading flag, or an object rebuilt every render.
A background refetch (focus, reconnect, staleness timer, another component mounting, a tag invalidation) re-runs the seed.
The user's input is replaced with server values without any message.

## Diff signal
- An effect that calls `reset()`, `setValue`, or a form setter from server or route data.
- That effect has no "already applied" guard, or depends on `isFetching`, a loading flag, or a whole object.
- Readiness built as `isLoading || isFetching` gating a seed.

## False-positive trap
- The seed is guarded by a ref holding the source identity it already applied.
- The form is remounted per source with `key={sourceId}`.
- The seed runs only while the form is pristine, and that is the intended behaviour.

## Severity
Bug. Silent loss of user input breaks the invariant "what the user typed is what gets saved".

## Fix pattern
- Seed once per source identity: keep a ref of the applied source id and skip when it matches.
- Depend on the source id, not the result object or a fetching flag.
- Or remount the form with `key={sourceId}` and pass initial values once.

## Example
```tsx
// Before: a refetch on window focus wipes what the user typed.
useEffect(() => {
  if (data) form.reset(toFormValues(data));
}, [data, isFetching]);

// After
const appliedId = useRef<string | null>(null);
useEffect(() => {
  if (!data || appliedId.current === data.id) return;
  appliedId.current = data.id;
  form.reset(toFormValues(data));
}, [data]);
```
