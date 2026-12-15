---
id: fe-e2e-flaky-coupling
title: End-to-end flakiness and order coupling
floor: false
severity_default: Should fix
signals:
  - 'waitForTimeout\('
  - 'describe\.serial|mode:\s*.serial.'
  - 'locator\(\s*.[.#]'
  - '\.nth\(\d+\)'
  - '\b[0-9a-f]{24}\b'
  - '(saveState|loadState|sharedState)\w*\('
---

## Mechanism
- Hard waits are too short on a slow run and waste time on a fast one.
- Shared mutable state between tests means one red test turns everything after it red or skipped.
- Class or id selectors break on a style change; positional `nth` picks the wrong row when data grows.
- Hardcoded record ids and fixed names collide across runs and environments.
- Cleanup at the end of a test body is skipped when the test fails, so the next run starts dirty.

## Diff signal
- The signals above in new or changed specs.
- A new dependency on state written by a test in another file.
- Created names with no run-unique suffix.

## False-positive trap
- The project may mandate serial runs. Flag new coupling, not the mandate itself (the overlay says which).
- Hard waits that are documented workarounds for a known library animation, with a reason.

## Severity
Should fix.

## Fix pattern
- Wait on a condition: a locator assertion, a response, or a URL.
- Use role and label locators.
- Create data per test with a run id; clean up in an after hook.
- Keep each test independent, or make the dependency explicit and fail loudly when it is missing.

## Example
```ts
// Before
await page.click('.btn-primary');
await page.waitForTimeout(3000);
await page.locator('tr').nth(1).click();

// After
await page.getByRole('button', { name: 'Create ticket' }).click();
await expect(page.getByRole('row', { name: ticketName })).toBeVisible();
await page.getByRole('row', { name: ticketName }).click();
```
