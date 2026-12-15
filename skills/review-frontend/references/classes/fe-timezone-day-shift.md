---
id: fe-timezone-day-shift
title: Calendar day shifted by timezone
floor: false
severity_default: Bug
signals:
  - 'format\(\s*.YYYY-MM-DD.'
  - 'new Date\('
  - 'toISOString\(\)'
  - 'startOf\(\s*.day.\s*\)'
  - 'endOf\(\s*.day.\s*\)'
  - 'getTimezoneOffset'
  - '(dueDate|date|day|from|to)\w*\s*=\s*dayjs\('
---

## Mechanism
Some fields are calendar days, not instants: a due date, an attendance day, an invoice date.
- Stored as UTC midnight and formatted in a zone west of UTC, the day shows one day early.
- Built from local midnight and sent with `toISOString()`, a zone east of UTC sends the previous UTC day.
- Start and end of a range computed in the browser's zone disagree with the server's zone.

A team that works in one zone often never sees it. Users or servers in another zone do.

## Diff signal
- Formatting a calendar-day field with a local-zone formatter.
- `new Date(x)` or `toISOString()` on a day value.
- `startOf('day')` / `endOf('day')` used to build a range sent to the server.

## False-positive trap
- Instants such as "created at", where local display is correct.
- Values built and read in the same local zone that never leave the browser.

## Severity
Bug on financial, attendance or due-date fields. Should fix on display-only dates.

## Fix pattern
- Treat a calendar day as a date, not an instant: send and store `YYYY-MM-DD`, or format it in UTC.
- Use one shared helper for day fields. The overlay names it and the server's zone.
- Name the write site and the read site of the field before choosing the fix.

## Example
```ts
// Before: a due date stored as 2026-03-01T00:00:00Z shows as Feb 28 in a zone west of UTC.
const label = dayjs(task.dueDate).format('DD MMM');

// After
const label = dayjs.utc(task.dueDate).format('DD MMM');
```
