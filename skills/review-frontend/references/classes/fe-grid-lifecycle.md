---
id: fe-grid-lifecycle
title: Data grid identity and row-model lifecycle
floor: false
severity_default: Should fix
signals:
  - 'columnDefs'
  - '<AgGridReact'
  - 'purgeInfiniteCache'
  - 'refreshInfiniteCache'
  - 'setDatasource'
  - 'setRowCount'
  - 'forEachNode'
  - 'getRowId'
---

## Mechanism
Grid components react to prop identity and have row-model rules that differ by model.
- A new `columnDefs` array, or inline object props, resets column state, scroll, or the body.
- In an infinite or server-side row model, `forEachNode` on mount sees zero rows; nothing is loaded yet.
- Purging the cache blanks the grid; setting a new datasource scrolls to the top.
- Refreshing before the row count is unlocked caps results at the old count.
- Without a stable row id, updates recreate rows and lose row-level state.

## Diff signal
- `columnDefs` built in a memo whose deps include selection, rows, or search text.
- Inline object or array props on the grid element.
- Selection sync done on mount instead of on the model-updated event.
- `setDatasource` or a cache purge after a mutation.
- A refresh in an infinite model with no row-count handling.

## False-positive trap
- Memo deps limited to stable callbacks and a state ref.
- A purge that is meant to reset everything (a filter change that should scroll to top).

## Severity
Should fix. Bug when results are silently capped or a selection is lost before a bulk action.

## Fix pattern
- Keep `columnDefs` stable; read changing values through a ref or the grid context plus a refresh.
- Sync selection when the model updates, not on mount.
- After a mutation, refresh the cache rather than purge it or replace the datasource.
- Unlock the row count before refreshing when the model capped it.
- Provide `getRowId` so updates keep row identity.

## Example
```tsx
// Before: every selection change rebuilds the columns and resets the user's column widths.
const columnDefs = useMemo(() => buildColumns(selectedIds), [selectedIds]);

// After
const selectedRef = useRef(selectedIds);
selectedRef.current = selectedIds;
const columnDefs = useMemo(() => buildColumns(selectedRef), []);
```
