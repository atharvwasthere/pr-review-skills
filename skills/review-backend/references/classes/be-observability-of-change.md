---
id: be-observability-of-change
title: Change ships with no way to see it fail
floor: false
severity_default: Should fix
signals:
  - "new queue consumer, scheduled job, worker or script"
  - "new status write or state machine transition"
  - "log line placed above the await it describes"
  - "catch that logs at debug level or without ids"
  - "new dead-letter queue with no alarm"
---

# Change ships with no way to see it fail

## Mechanism
New async work fails where no user is watching: consumers, scheduled jobs, scripts, sync paths. If it breaks at 2 a.m., something must show it. Without a log with ids, a metric or an alarm, the first signal is a customer report weeks later.

Ordering matters too. A log line that says "token issued" above the call that issues it records success even when the call throws. An audit entry written before the after-state is known records the wrong state.

Invariant: a failure in production is visible within one alert cycle.

## Diff signal
- A new consumer, job, worker or script with no error log carrying entity ids, no failure counter, and no alarm.
- A dead-letter queue or failed-state status with nothing that reads or alerts on it.
- `log.info('... done')` above the `await` that does it.
- Errors caught and logged at debug level, or without the ids needed to find the record.

## False-positive trap
- The framework already logs and alerts on every handler failure with context (check the runner).
- The path is synchronous to a user request, so failures surface as error responses already tracked.

## Severity
Should fix. Never Bug on its own; when the missing signal hides a false success, the finding belongs to `be-silent-success`.

## Fix pattern
Log the outcome after the await, with the entity ids and the tenant. Count failures. Alarm on dead-letter depth and on a job not finishing. Name in the PR which log, metric or alert shows a failure.

## Example
```js
// before: logs success before the call; failures are invisible
log.info('invoice pushed to ledger', { invoiceId });
await ledgerClient.push(invoice);

// after
try {
  await ledgerClient.push(invoice);
  log.info('invoice pushed to ledger', { invoiceId, tenantId });
} catch (err) {
  metrics.increment('ledger_push_failed');
  log.error('ledger push failed', { invoiceId, tenantId, err });
  throw err;
}
```
