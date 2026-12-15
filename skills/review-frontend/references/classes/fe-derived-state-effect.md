---
id: fe-derived-state-effect
title: Derived state synced through an effect, and effect chains
floor: false
severity_default: Should fix
signals:
  - 'useEffect\(\s*\(\)\s*=>\s*\{?\s*set[A-Z]\w*\('
  - 'useState\(\s*props\.'
  - 'useState\(\s*\w+\s*\)'
  - 'useEffect\([^)]*\)\s*;?\s*\n\s*useEffect\('
---

## Mechanism
A value that can be computed from props or state is stored in `useState` and kept in step by an effect.
Each change renders once with the stale value, then again with the new one.
Anything that reads the value in between (a submit, a child effect, a total) sees the stale frame.
Effect chains multiply this: effect A sets `x`, effect B reads `x` and sets `y`.
Copying a prop into state also stops following the prop after the first render.

## Diff signal
- An effect whose body only calls a setter with a pure function of props or state.
- `useState(prop)` followed by an effect that copies the prop in.
- Two or more effects where one writes state that the next one reads.

## False-positive trap
- Effects that sync with an external system: DOM APIs, subscriptions, analytics, imperative widgets.
- An effect that does not write React state at all (it sets DOM attributes or calls a widget API). This class fires only when an effect writes state.
- A deliberate draft buffer: the user edits a copy and commits it later. Check the "reset when source changes" path instead (see `fe-form-seed-overwrite`).
- The render-time "adjust state when a prop changes" pattern with a previous-value guard.

## Severity
Should fix. Bug when the stale frame feeds a write, for example a submit that sends the previous total.

## Fix pattern
- Compute inline during render. Use `useMemo` only when the computation is measurably expensive.
- Replace a chain with one event handler that computes every next value together.
- Reset local state on identity change with `key={id}` rather than an effect.

## Example
```tsx
// Before
const [visible, setVisible] = useState<Ticket[]>([]);
useEffect(() => { setVisible(tickets.filter((t) => t.status === status)); }, [tickets, status]);

// After
const visible = tickets.filter((t) => t.status === status);
```
