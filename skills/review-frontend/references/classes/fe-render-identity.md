---
id: fe-render-identity
title: New object identity each render re-fires effects and memos
floor: false
severity_default: Should fix
signals:
  - '\|\|\s*\{\}'
  - '\|\|\s*\[\]'
  - '\?\?\s*\{\}'
  - '=\{\{'
  - '=\{\['
  - 'memo\('
  - '\[\s*(options|config|filters|params|columns)\s*\]'
---

## Mechanism
Inline objects, arrays and functions get a new reference on every render.
- In an effect's dependency list, the effect re-runs every render. If it fetches or sets state, it loops or refetches.
- As a prop to a memoised child or a grid, the memo never hits.
- A value computed in the parent and passed down is a new reference each parent render, so the child's effect re-runs.
- `x || {}` and `x ?? []` create a fresh fallback each time.

## Diff signal
- Object or array literals, or `|| {}` / `?? []` fallbacks, inside a dependency list or passed to a memoised child.
- A child effect that depends on an array or object prop built inline by the parent.

## False-positive trap
- Children that are not memoised and are cheap to render. Do not ask for `useMemo` everywhere.
- Effects that only read the value and do nothing costly.

## Severity
Should fix when it re-fires an effect that fetches or writes state, or resets a grid.
`nit:` otherwise, and only if no linter covers it.

## Fix pattern
- Depend on primitives (`filters.status`) instead of the object.
- Hoist constant fallbacks to module scope (`const EMPTY: Row[] = []`).
- Memoise inside the child that uses the value as a dependency, not in the parent.

## Example
```tsx
// Before: fetches on every render because filters is a new object each time.
const filters = { status, page };
useEffect(() => { loadOrders(filters); }, [filters]);

// After
useEffect(() => { loadOrders({ status, page }); }, [status, page]);
```
