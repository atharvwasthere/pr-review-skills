---
id: be-consumer-idempotency
title: Message consumer is not idempotent
floor: true
severity_default: Bug
signals:
  - "SQS|Kafka|queue consumer handler with $inc, $push, insert, payment, email"
  - "message deleted or offset committed before processing finishes"
  - "long-running handler without a visibility heartbeat"
  - "no dead-letter queue or no alarm on it"
  - "message body shape changed for an existing queue"
---

# Message consumer is not idempotent

## Mechanism
Standard queues and most broker setups deliver at least once. The same message can arrive twice, or be picked up by a second worker while the first is still running when the visibility timeout is shorter than the processing time (SQS default 30 s, maximum 12 h).

"Atomic" is not "idempotent". An atomic `$push` or `$inc` applied twice still appends twice. The dedupe must be at the write: a conditional update, a unique key, or a stored idempotency key. A read earlier in the handler does not stop two concurrent deliveries.

Deleting the message or committing the offset before the work finishes loses it on a crash. With no dead-letter queue, a poison message retries forever; with a dead-letter queue and no alarm, failures pile up silently.

Changing the body shape of an existing queue breaks the consumers already deployed (often in another repo) and messages already in flight.

Invariant: processing a message twice has the same effect as once.

## Diff signal
- A handler that does `$inc`, `$push`, `insert`, a payment, an email or a push with no idempotency key or conditional update.
- `deleteMessage` or an offset commit before the work, or in a `finally`.
- A handler that can run longer than the queue's visibility timeout with no `ChangeMessageVisibility` heartbeat.
- A new queue with no redrive policy, or a redrive policy with no alarm.
- A changed producer payload (renamed key, new required key) for a queue with existing consumers.

## False-positive trap
- The handler is idempotent by construction: an absolute `$set` upsert of the full state by id, or a versioned row in a replacing table.
- The queue is FIFO with content-based deduplication, and the dedupe window covers the retry pattern (check it is FIFO).
- The consumer and producer ship together and the queue drains before deploy (check runtime facts).

## Severity
Bug when duplicate processing moves money, stock or sends user-visible messages. Should fix for duplicate analytics or logs. Floor class (data integrity).

## Fix pattern
Store a message or business idempotency key with a unique index and make the write conditional on it. Use absolute state writes where possible. Delete or commit only after success. Add a heartbeat for long work, a redrive policy and an alarm on the dead-letter queue. Version payloads additively.

## Example
```js
// before: redelivery credits the wallet twice
async function onPaymentSettled(msg) {
  await Wallet.updateOne({ _id: msg.walletId }, { $inc: { balance: msg.amount } });
}

// after: the dedupe is part of the write
async function onPaymentSettled(msg) {
  const res = await Wallet.updateOne(
    { _id: msg.walletId, appliedPayments: { $ne: msg.paymentId } },
    { $inc: { balance: msg.amount }, $push: { appliedPayments: msg.paymentId } },
  );
  if (res.modifiedCount === 0) log.info('payment already applied', { paymentId: msg.paymentId });
}
```
