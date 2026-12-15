---
id: be-day-boundary-timezone
title: Day boundaries computed in the server's time zone
floor: false
severity_default: Bug
signals:
  - "startOf('day')|endOf('day')|setHours\\(0|new Date\\(\\).*toISOString\\(\\)\\.slice\\(0, ?10\\)"
  - "a date-only string parsed with new Date('YYYY-MM-DD')"
  - "'today', 'this month' or a day range computed on the server"
  - "cron schedule at 00:00 with no time zone"
  - "analytics GROUP BY toDate(ts) or $dateToString with no timezone"
---

# Day boundaries computed in the server's time zone

## Mechanism
Servers usually run in UTC; users live in other zones. A calendar day computed on the server is the server's day, not the user's.

- `startOf('day')` on the server is UTC midnight. For a user at UTC+5:30, the first 5.5 hours of their day fall into "yesterday".
- `new Date('2026-03-01')` parses as UTC midnight; formatted in a zone west of UTC it is 28 February.
- A cron "at midnight" with no zone runs at the server's midnight.
- Analytics `toDate(ts)` and Mongo `$dateToString` without a timezone group by UTC day.

The result is attendance, invoices or reports dated a day off, only for some hours of the day, so tests at noon pass.

Invariant: a record lands on the calendar day the user experienced.

## Diff signal
- Day or month boundaries computed with the server's local time (`startOf`, `setHours(0,0,0,0)`, `toISOString().slice(0, 10)`).
- Parsing a date-only string with `new Date`.
- A cron expression for a daily job with no time zone option.
- Date grouping in aggregation or analytics SQL without a timezone argument.

## False-positive trap
- The value is an instant (a log time, an event timestamp) compared with another instant. No calendar day is involved.
- The tenant's zone is UTC by contract. Check the overlay's runtime facts.
- The code already goes through `zone_helper` with the tenant or user zone.

## Severity
Bug when a stored or reported date can shift by a day for real users. Should fix when only display is affected and the stored value is correct.

## Fix pattern
Compute boundaries with `zone_helper` and the tenant or user zone. Store calendar dates as date strings (`YYYY-MM-DD`) or as instants with an explicit zone, consistently. Pass the timezone to aggregation and analytics date functions. Give daily jobs an explicit zone.

## Example
```js
// before: on a UTC server, check-ins between 00:00 and 05:30 local count as yesterday
const from = dayjs().startOf('day').toDate();
const checkIns = await CheckIn.find({ tenantId, at: { $gte: from } });

// after
const zone = tenant.timeZone; // e.g. 'Asia/Kolkata'
const from = zone_helper.startOfDay(new Date(), zone);
const checkIns = await CheckIn.find({ tenantId, at: { $gte: from } });
```
