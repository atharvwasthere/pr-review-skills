---
id: fe-ready-gate
title: Missing ready gate - loading or error read as empty
floor: false
severity_default: Should fix
signals:
  - '\?\?\s*\[\]'
  - '\|\|\s*\[\]'
  - '!isLoading'
  - '\.length\s*===\s*0'
  - '\.some\(|\.every\(|\.includes\('
---

## Mechanism
While a query loads, or after it fails, its data is undefined. Code that defaults it to `[]`, `false` or `{}`
treats "not loaded" as "loaded and empty".
- A duplicate-name check passes because the list is empty.
- A permission or feature check reads "no restrictions".
- An empty state flashes, or an auto-select picks nothing and locks.
- A ready flag built as `!isLoading` turns true on error, so gated logic runs on nothing.

## Diff signal
- Hook data with `?? []` or `|| []` passed into validation, permission, or submit logic.
- `.some`, `.every`, `.includes` or `.length === 0` on data that may not have loaded.
- A readiness flag derived from `!isLoading` without checking success.

## False-positive trap
- Queries skipped on purpose where undefined is the real answer.
- Display-only defaults with a loading state shown elsewhere on the screen.

## Severity
Should fix. Bug when a submit or validation can pass on data that never loaded.

## Fix pattern
- Gate on success (`isSuccess`, or `isReady = isSuccess && data !== undefined`).
- Give the error state its own branch.
- Disable submit until the data the validation depends on is ready.

## Example
```tsx
// Before: the duplicate check passes while the list is still loading.
const { data: existing = [] } = useGetProjectsQuery();
const isDuplicate = existing.some((p) => p.name === name);

// After
const { data: existing, isSuccess } = useGetProjectsQuery();
const isDuplicate = isSuccess && existing.some((p) => p.name === name);
<Button disabled={!isSuccess || isDuplicate} label="Create" />;
```
