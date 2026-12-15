---
id: be-express-response-lifecycle
title: Async errors and response lifecycle in Express
floor: false
severity_default: Should fix
signals:
  - "async call with no await, return or .catch"
  - "emitter.on(..., async ...) or setTimeout(async ...)"
  - "awaited notification or side effect above res.send"
  - "code after res.send inside a try whose catch calls next(err)"
  - "app.use order change; middleware that assigns to req.query"
---

# Async errors and response lifecycle in Express

## Mechanism
- Express 5 forwards rejected promises from route handlers. Unawaited promises, errors thrown in timers and async event listeners still escape as unhandled rejections.
- An awaited side effect (notification, email, sync) placed before `res.send` turns a successful save into a 500 when the side effect throws. The client retries, and the save happens twice.
- Code after `res.send` inside the same `try` calls `next(err)` on failure after headers are sent (`ERR_HTTP_HEADERS_SENT`).
- Error-handling middleware must be registered last, or it never runs.
- Some request properties are read-only or pinned by the validator (Express 5 makes `req.query` a getter). Assigning to them is silently lost.

Invariant: the response reflects the primary write; a side-effect failure does not change it.

## Diff signal
- A call that returns a promise with no `await`, `return` or `.catch`.
- `emitter.on('x', async (...) => ...)` without its own try/catch.
- `await notify(...)` or `await sync(...)` above `res.send` or `res.json`.
- Statements after `res.send` inside a `try` whose `catch` calls `next`.
- `app.use(errorHandler)` moved above routes; middleware assigning `req.query = ...`.

## False-positive trap
- On Express 5, do not ask for try/catch plus `next` in plain async handlers.
- Fire-and-forget with its own `.catch` that logs is fine.
- A side effect that must succeed for the request to be correct belongs before the response. Then it is not fire-and-forget, and the finding is about atomicity instead (`be-tx-side-effects`).

## Severity
Should fix by default. Bug when the order causes a duplicate write on client retry, or crashes the process.

## Fix pattern
Send the response after the primary write commits. Run optional side effects after it, outside the request `try`, each with its own `.catch` and a log line. Keep the error handler last. Write derived query values to `res.locals` or a new property.

## Example
```js
// before: a mail outage turns a saved order into a 500; the client retries and saves twice
router.post('/orders', async (req, res) => {
  const order = await orderService.create(req.body, req.auth);
  await mailer.send(orderCreatedEmail(order));
  res.status(201).json(order);
});

// after
router.post('/orders', async (req, res) => {
  const order = await orderService.create(req.body, req.auth);
  res.status(201).json(order);
  mailer.send(orderCreatedEmail(order))
    .catch((err) => log.error('order mail failed', { orderId: order._id, err }));
});
```
