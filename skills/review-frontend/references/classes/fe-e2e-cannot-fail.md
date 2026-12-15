---
id: fe-e2e-cannot-fail
title: End-to-end tests that cannot fail
floor: false
severity_default: Should fix
signals:
  - '\.catch\(\s*\(\)\s*=>\s*(\{\s*\}|false|null|undefined)\s*\)'
  - 'if\s*\(\s*await\s+[^)]*\.isVisible\('
  - 'test\.skip\(\s*!'
  - 'expect\(\s*await\s+[^)]*\.(isVisible|textContent|innerText|count)\('
  - '\.toBeTruthy\(\)'
  - 'waitForResponse\([^)]*\)\.then'
---

## Mechanism
A test that cannot go red turns a regression into a pass or a skip.
- A swallowed catch around an action or assertion.
- An `if (await x.isVisible())` branch with no hard assertion after it.
- A skip that fires when a seed or earlier test's state is missing, cascading silently.
- A manual assertion (`expect(await loc.isVisible())`) that does not retry and races the UI.
- An assertion that compares the UI with the same API value the UI was built from.
- A spec file outside the runner's match pattern or project list, so it never runs.
- A test that passes on the old code too, so it does not exercise the change.

Also check the PR description's claims against what ran ("tested three scenarios" - which three, on which head?).

## Diff signal
- The signals above in new or changed specs and page objects.
- A new spec path not covered by the runner config.

## False-positive trap
- Catches in teardown or cleanup.
- Dismissing an optional banner, followed by a hard assertion.

## Severity
Should fix. Bug when the test is the stated proof for a fix in this PR.

## Fix pattern
- Use web-first assertions that retry (`await expect(loc).toBeVisible()`).
- Fail, not skip, when required seed data is missing.
- Assert against an independent expected value, not the value under test.
- Run the new test on the base commit and show it red.

## Example
```ts
// Before: passes even when the Approve button never appears.
if (await page.getByRole('button', { name: 'Approve' }).isVisible()) {
  await page.getByRole('button', { name: 'Approve' }).click();
}

// After
await page.getByRole('button', { name: 'Approve' }).click();
await expect(page.getByText('Approved')).toBeVisible();
```
