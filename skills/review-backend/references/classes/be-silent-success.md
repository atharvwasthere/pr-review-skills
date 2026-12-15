---
id: be-silent-success
title: Silent success (status claims what did not happen)
floor: true
severity_default: Bug
signals:
  - "catch block that returns a success value, an empty result or nothing"
  - ".then(() => true, () => false) or .catch(() => null) whose result is not checked"
  - "status set to COMPLETED, DONE, SUCCESS or SYNCED"
  - "res.status(200) or { success: true } after a call that can partly fail"
  - "Promise.allSettled whose rejected entries are not inspected"
---

# Silent success (status claims what did not happen)

## Mechanism
The system reports success for work that failed or never ran. Nobody retries, nobody gets paged, and the gap surfaces weeks later as missing data.

Common forms:
- `catch` that logs (or not) and returns a default success value.
- `.then(() => true, () => false)` where the `false` is never read.
- A job marked COMPLETED after enqueueing the work, not after it ran.
- An export or sync with zero rows marked done when zero rows is impossible.
- `Promise.allSettled` treated as "all done" without checking rejections.
- HTTP 200 with `{ success: false }` that clients do not read.
- A batch that stops on the first failure but marks the whole batch processed.

Trace every status write back to what actually happened.

Invariant: status equals reality.

## Diff signal
- A new or changed status write (`status: 'COMPLETED'`, `synced: true`, a success response). Read the path from the work to that write.
- A `catch` that does not rethrow and does not record failure.
- Swallowing helpers: `.catch(() => {})`, `.catch(() => null)`, `try { ... } catch { return [] }`.
- `allSettled` results used without filtering `status === 'rejected'`.

## False-positive trap
- Best-effort side work that is explicitly optional (an analytics ping) and is logged on failure. Say so in the finding if unsure.
- The failure is recorded elsewhere (a failed-items list, a dead-letter queue with an alarm) and the status says "completed with errors".

## Severity
Bug whenever a user, job or downstream system acts on a success that did not happen. Floor class: never disabled, never on probation.

## Fix pattern
Write the status after the work's own outcome, from that outcome. Let errors propagate, or record them in a failed state with a reason. Count failures in batches and surface them. Pair with `be-observability-of-change` so the failure is visible.

## Example
```js
// before: a failed upload still marks the document as synced
async function syncDocument(doc) {
  await storage.upload(doc.key, doc.body).catch((err) => log.warn('upload failed', err));
  await Document.updateOne({ _id: doc._id }, { $set: { syncState: 'SYNCED' } });
}

// after
async function syncDocument(doc) {
  try {
    await storage.upload(doc.key, doc.body);
    await Document.updateOne({ _id: doc._id }, { $set: { syncState: 'SYNCED' } });
  } catch (err) {
    await Document.updateOne({ _id: doc._id }, { $set: { syncState: 'FAILED', syncError: err.message } });
    throw err;
  }
}
```
