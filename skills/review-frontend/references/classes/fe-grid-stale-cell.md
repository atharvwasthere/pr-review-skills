---
id: fe-grid-stale-cell
title: Data grid cell renderer paints stale values
floor: false
severity_default: Should fix
signals:
  - 'cellRenderer'
  - 'params\.context'
  - 'node\.isSelected\(\)'
  - 'refreshCells\('
  - 'redrawRows\('
  - 'context=\{'
---

## Mechanism
Data grids such as AG Grid cache cell renderers.
- A cell re-renders only when change detection sees its displayed value change.
- Changes to grid context, selection, or outside state do not re-render existing cells.
- Replacing a row's data object recreates the row; updating a field keeps it.

A renderer that reads anything other than its own value or row data paints the value from its first render.
The user sees an old status, an old permission, or a stale checkbox.

## Diff signal
- A cell renderer that reads `params.context.*`, a closure variable, store state captured at creation, or `node.isSelected()`.
- No matching `refreshCells({ force: true, columns })`, no row-node event subscription, and no store selector inside the renderer.

## False-positive trap
- Renderers that read only `params.value` or `params.data`, where updates go through row-data updates or a stable row id.
- Context values that never change during the grid's life.

## Severity
Should fix. Bug when a stale cell drives an action (an enabled button for a row that is now locked).

## Fix pattern
- When the context a renderer reads changes, call `refreshCells({ force: true, columns: [...] })` for those columns.
- For selection, subscribe to the row node's selection event inside the renderer.
- Or read the outside state through a store selector inside the renderer.
- Or put the value on the row data so change detection sees it.

## Example
```tsx
// Before: toggling read-only mode does not disable existing Edit buttons.
const ActionCell = (params: ICellRendererParams) => (
  <Button disabled={params.context.readOnly} label="Edit" />
);

// After
useEffect(() => {
  gridRef.current?.api.refreshCells({ force: true, columns: ['actions'] });
}, [readOnly]);
```
