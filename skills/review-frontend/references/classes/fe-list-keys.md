---
id: fe-list-keys
title: List keys attach row state to the wrong item
floor: false
severity_default: Should fix
signals:
  - 'key=\{\s*(index|idx|i)\s*\}'
  - 'key=\{`[^`]*\$\{(index|idx|i)\}'
  - 'key=\{\s*Math\.random\(\)'
  - 'key=\{[^}]*Date\.now\(\)'
---

## Mechanism
Keys tell React which item a component instance belongs to.
- Index keys on a list that is inserted into, removed from, reordered or filtered move state to the wrong item.
  Inputs, focus, expanded rows and local edits follow the position, not the entity.
- Random or time-based keys remount every render; inputs lose focus on each keystroke.
- A key reused across entities keeps the old entity's local state alive.

## Diff signal
- `key={index}` (or `idx`, `i`) on rows that hold inputs, local state, or can be removed or reordered.
- `Math.random()` or `Date.now()` in a key.

## False-positive trap
- Static display lists that are never reordered, filtered or edited.
- Items with no identity of their own and no local state.

## Severity
Should fix. Bug when a typed value can land on the wrong row and be saved.

## Fix pattern
- Use the entity's stable id.
- For new unsaved rows, assign a client id once at creation and keep it.

## Example
```tsx
// Before: deleting row 2 moves row 3's typed quantity into row 2's item.
{lines.map((line, index) => <LineEditor key={index} line={line} />)}

// After
{lines.map((line) => <LineEditor key={line.clientId} line={line} />)}
```
