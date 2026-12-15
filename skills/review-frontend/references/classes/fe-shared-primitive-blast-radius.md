---
id: fe-shared-primitive-blast-radius
title: Shared component, hook or util changed for one caller
floor: false
severity_default: Should fix
signals:
  - '^\+\+\+ b/.*/(components/ui|shared|common|lib|utils|hooks)/'
  - 'defaultProps'
  - 'export const \w+ = forwardRef'
  - 'export (const|function) use[A-Z]\w*'
---

## Mechanism
A change to a shared primitive's base classes, defaults, behaviour or return shape reaches every consumer.
The author tested the screen they were fixing. Other screens change without anyone looking.

Near-duplicate copies are the other side of this.
When a shared function's contract changes, older copies that never import it keep the old behaviour.
The fix lands in one flow and the same bug stays in the copies.

## Diff signal
- A diff to a shared component's base class string, default prop, or internal behaviour.
- A shared hook or util whose return shape or meaning changes.
- A PR description that names one screen while touching a shared file.

## False-positive trap
- A change that is meant to be global, with consumers listed or updated in the same PR.
- An additive prop whose default keeps the old behaviour.

## Severity
Should fix. Bug when a named consumer visibly breaks or computes a different value.

## Fix pattern
- Make the change opt-in: a new prop, variant, or a local className at the call site.
- List the callers in the review (grep the import) and state which ones change.
- When fixing a shared function's behaviour, grep for copies by a distinctive line or name and list them.

## Example
```tsx
// Before: one screen needed tighter rows, so the shared table's base padding changed for every table.
// TableCell: className={cn('px-4 py-3', className)}  ->  cn('px-2 py-1', className)

// After: opt-in density, default unchanged.
// TableCell: className={cn(dense ? 'px-2 py-1' : 'px-4 py-3', className)}
```
