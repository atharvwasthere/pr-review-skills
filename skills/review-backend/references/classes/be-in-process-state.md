---
id: be-in-process-state
title: In-process state that breaks at two replicas
floor: false
severity_default: Should fix
signals:
  - "module-level Map, Set, object or array mutated at request time"
  - "in-memory lock, mutex, rate limiter, dedupe set or abort map"
  - "setInterval or cron started at module load in a server process"
  - "cache of mutable data with no invalidation across pods"
---

# In-process state that breaks at two replicas

## Mechanism
State held in the process (a module-level map, an in-memory lock, a local cache, a timer) is per pod. It works on a laptop and on one replica. At two replicas, requests for the same entity land on different pods:
- a lock no longer excludes anyone;
- a dedupe set lets the duplicate through on the other pod;
- a cache serves stale data the other pod changed;
- a scheduled job started at module load runs once per pod.

Ask: what happens when there are two of you? Gate it: this fires only if the deployment runs more than one replica or worker. The overlay's runtime facts say how many.

Invariant: behaviour does not depend on which pod served the request.

## Diff signal
- `const pending = new Map()` (or Set, object, array) at module scope, mutated in a handler.
- An in-memory mutex, rate limiter or "recently processed" set.
- `setInterval`, `cron.schedule` or a queue poller started when a server module loads.
- A cache of mutable records with a TTL but no cross-pod invalidation.

## False-positive trap
- Read-only caches of immutable config or static lookups.
- Per-request memoisation that does not outlive the request.
- The process is a deliberate singleton (one worker, leader-elected scheduler). Show where that is enforced.
- Caches where staleness up to the TTL is acceptable and stated.

## Severity
Should fix by default. Bug when the in-process state is the only guard on money, uniqueness or an external side effect (route to `be-check-then-write-race`).

## Fix pattern
Move the state to the store that holds the data: a conditional write, a unique index, a row-level lease. Run schedulers in one designated worker or behind a distributed lock that lives with the data. Invalidate caches by event or keep TTLs short and stated.

## Example
```js
// before: works on one pod; at two pods both export the same report
const running = new Set();
export async function startExport(reportId) {
  if (running.has(reportId)) return;
  running.add(reportId);
  await runExport(reportId);
}

// after: the lease lives with the data
export async function startExport(reportId) {
  const res = await Report.updateOne(
    { _id: reportId, exportState: { $ne: 'RUNNING' } },
    { $set: { exportState: 'RUNNING', exportStartedAt: new Date() } },
  );
  if (res.modifiedCount === 0) return;
  await runExport(reportId);
}
```
