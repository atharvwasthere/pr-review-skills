---
id: fe-class-merge-conflict
title: Utility-class override that does not win
floor: false
severity_default: Should fix
signals:
  - '\bcn\('
  - 'twMerge\('
  - 'clsx\('
  - 'className=\{cn\('
  - 'className=.[^"]*\s!'
  - '\[&>'
---

## Mechanism
Class-merge helpers such as tailwind-merge drop a conflicting class only when they know both classes belong to the same group.
- Custom theme keys (custom spacing, font size or colour tokens) are unknown unless the merge config is extended.
  Both classes then stay, and the winner is decided by CSS source order, not by the order in the call.
- Important-prefixed classes and legacy CSS framework utilities override silently.
- Descendant selectors (`[&>td]:...`) can lose to the framework's own table rules.

The call site looks like it overrides the base. On screen it may not.

## Diff signal
- `cn(base, className)` where both sides carry classes from the same property group using custom tokens.
- New `!`-prefixed classes added to force an override.
- An override added at a call site to fix one screen.

## False-positive trap
- Overrides in a different property group.
- Default-scale classes, which merge correctly.
- Settle it by running the merge helper on the two classes (a one-line script against the installed package) before commenting.

## Severity
Should fix. The bug is visual and silent.

## Fix pattern
- Extend the merge helper's config with the custom theme keys (root fix; flag it, do not demand it in an unrelated PR).
- Or expose a variant prop on the base component instead of a className override.
- Avoid important-prefixed overrides.

## Example
```tsx
// Before: with custom spacing tokens, both classes survive and the base padding may win.
<Card className="p-lg" />            // Card renders cn('p-sm rounded', className)

// After
<Card padding="lg" />                // Card maps padding to a class; no conflicting pair
```
