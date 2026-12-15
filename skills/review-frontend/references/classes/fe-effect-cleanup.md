---
id: fe-effect-cleanup
title: Missing effect cleanup, and cleanup racing the next setup
floor: false
severity_default: Should fix
signals:
  - 'addEventListener\('
  - 'setInterval\('
  - 'setTimeout\('
  - 'new (ResizeObserver|IntersectionObserver|MutationObserver|WebSocket|Worker|EventSource)'
  - '\.subscribe\('
  - '\.on\(\s*.\w+.'
---

## Mechanism
- An effect that subscribes, times, observes or opens a connection without returning a cleanup leaks it.
  Handlers fire after unmount, stack up on each re-run, and set state on unmounted components.
- React runs the old cleanup and then the new setup in the same flush.
  If the cleanup starts an async teardown of a shared resource (a worker, a viewer, a socket), the new setup uses it mid-teardown and fails.
- Development double-invocation of effects surfaces missing cleanups. If the app does not enable it, nothing in development will. The overlay says which.

## Diff signal
- Any of the signals above inside a `useEffect` with no `return` of a cleanup.
- A module-level resource used by an effect that has dependencies and an async destroy in its cleanup.

## False-positive trap
- Effects with no external subscription.
- One-shot timers that only call a functional updater and are harmless after unmount (still worth a `nit:` at most).

## Severity
Should fix. Bug when a leaked handler performs a write, or the setup race breaks a feature after the first change.

## Fix pattern
- Return a cleanup that removes the listener, clears the timer, disconnects the observer, or aborts the request.
- Create resources per effect run and destroy them in that run's cleanup. Do not share one instance across runs with an async destroy.

## Example
```tsx
// Before: each search change adds another resize handler.
useEffect(() => {
  window.addEventListener('resize', handleResize);
}, [query]);

// After
useEffect(() => {
  window.addEventListener('resize', handleResize);
  return () => window.removeEventListener('resize', handleResize);
}, [query]);
```
