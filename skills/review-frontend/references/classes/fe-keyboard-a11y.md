---
id: fe-keyboard-a11y
title: Custom controls that keyboard and assistive tech cannot use
floor: false
severity_default: Should fix
signals:
  - '<(div|span|li|td)\b[^>]*onClick='
  - 'pointer-events-none'
  - 'tabIndex=\{?-1'
  - 'role=.button.'
  - '<(Icon)?Button\b[^>]*\bicon='
---

## Mechanism
- A `div` or `span` with `onClick` cannot be focused or activated with Enter or Space.
- `pointer-events-none` used as "disabled" still lets a keyboard user focus and activate the control.
- An icon-only button has no accessible name. Screen readers say "button".
- These also break role-based test locators, so end-to-end tests fall back to brittle selectors.

## Diff signal
- `onClick` on a non-interactive element without `role`, `tabIndex` and a key handler.
- `pointer-events-none` or opacity used as the only disabled state.
- An icon-only button with no `aria-label`.

## False-positive trap
- Elements inside a native button or a primitive trigger that already supplies semantics.
- Click handlers on rows that also have a real button for the same action.

## Severity
Should fix. Bug when a keyboard user can trigger a disabled destructive action.

## Fix pattern
- Use a real `button` (or the shared button component).
- Use the `disabled` attribute or `aria-disabled` with a guarded handler.
- Give icon-only buttons an `aria-label`.

## Example
```tsx
// Before
<div className="cursor-pointer" onClick={handleArchive}><ArchiveIcon /></div>

// After
<button type="button" aria-label="Archive ticket" onClick={handleArchive} disabled={!canArchive}>
  <ArchiveIcon />
</button>
```
