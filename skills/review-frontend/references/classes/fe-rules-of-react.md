---
id: fe-rules-of-react
title: Impure render and hook-order violations
floor: false
severity_default: Should fix
signals:
  - '\w+Ref\.current\s*=\s*'
  - '^\s*(export\s+)?const\s+\w+\s*=\s*new\s+(Map|Set)\('
  - 'eslint-disable.*react-hooks'
  - '^\s*if\s*\([^)]*\)\s*return\b'
  - 'cellRenderer:\s*\(\s*\w*\s*\)\s*=>'
---

## Mechanism
Render must be pure, and hooks must run in the same order on every render.
- Side effects in the component body (mutating module state, consuming a one-shot flag, dispatching, writing a ref that others read as state) diverge when React renders more than once or discards a render.
- A hook placed after an early `return`, inside a condition, or inside a loop changes position between renders. State binds to the wrong hook or React throws.
- A component defined inside another component's render (or a factory that returns a new component each render) is a new type each time. React remounts it and drops its state.

## Diff signal
- Assignments to module-level maps, or "consume" calls, in a component body.
- A hook call below an `if (...) return`.
- A component created inline in render, often as a grid cell renderer or a list item.
- A suppression of the hooks lint rule.

## False-positive trap
- A `latestRef.current = value` mirror read only from stable callbacks and effects.
- Hook-order slips the hooks lint plugin already reports, if lint actually ran on the changed files.

## Severity
Should fix. Bug when a consumed one-shot flag can drop a user action, or state binds to the wrong hook.

## Fix pattern
- Move side effects into event handlers or effects.
- Move every hook above the first return.
- Define components at module scope; pass changing values as props.

## Example
```tsx
// Before: the hook runs only on some renders.
const OrderPanel = ({ order }: Props) => {
  if (!order) return null;
  const [tab, setTab] = useState('items');
  // ...
};

// After
const OrderPanel = ({ order }: Props) => {
  const [tab, setTab] = useState('items');
  if (!order) return null;
  // ...
};
```
