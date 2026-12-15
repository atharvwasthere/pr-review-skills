---
id: fe-stale-closure-after-await
title: Stale closures in timers and listeners, and reads reused after an await
floor: false
severity_default: Should fix
signals:
  - 'setInterval\('
  - 'addEventListener\('
  - 'eslint-disable.*exhaustive-deps'
  - 'getState\(\)'
  - '\bawait\s'
  - '\[\s*\]\s*\)\s*;?\s*$'
---

## Mechanism
A callback sees the values from the render that created it.
- A timer or listener registered in an effect with `[]` reads the first render's state forever.
- An async handler reads state, props, a store snapshot or a ref, then awaits, then acts on the old value.
  The user or another request changed it during the await. This is check-then-act across an await.

## Diff signal
- `setInterval`, `setTimeout` or `addEventListener` in an effect with empty or partial deps that reads state.
- A dependency-lint suppression on an effect or callback.
- An async handler that checks a condition, awaits, then writes based on that check.
- A value captured before `await` and passed to a write after it.

## False-positive trap
- Functional updaters (`setX((prev) => ...)`), which always see the latest value.
- Values read through a ref or `getState()` at call time, after the await.
- Constants and values the handler created itself.

## Severity
Bug when the stale value is written or sent (saved, posted, used to validate a write).
Should fix when it only affects display.

## Fix pattern
- Use a functional updater, or read through a ref that is updated each render.
- Re-read the value after the await, at the point of the write.
- Compare a request token after the await and stop if it changed.
- Fix the dependency list instead of suppressing the lint.

## Example
```tsx
// Before: autosave keeps sending the first draft.
useEffect(() => {
  const id = setInterval(() => saveDraft(draft), 10_000);
  return () => clearInterval(id);
}, []);

// After
const draftRef = useRef(draft);
draftRef.current = draft;
useEffect(() => {
  const id = setInterval(() => saveDraft(draftRef.current), 10_000);
  return () => clearInterval(id);
}, []);
```
```ts
// Before: two quick clicks both pass the check, both reserve the last seat.
const handleReserve = async () => {
  if (seatsLeft <= 0) return;
  await reserveSeat(eventId);
  setSeatsLeft(seatsLeft - 1);
};
// After: let the server own the check; update from its answer.
const handleReserve = async () => {
  const { seatsLeft: next } = await reserveSeat(eventId);
  setSeatsLeft(next);
};
```
