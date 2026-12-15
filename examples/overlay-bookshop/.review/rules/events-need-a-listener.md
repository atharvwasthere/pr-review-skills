---
id: events-need-a-listener
specializes: silent-success
applies_to: ["src/**"]
source: "invented example"
---

# An emitted event has a registered listener

## Mechanism
Emitting an event nobody listens to raises no error. The feature silently does nothing.

## Diff signal
A new `events.emit(...)` with no matching entry in `src/events/register.ts`, or the same listener registered twice.

## False-positive trap
Events consumed by another service. Check that service first.

## Severity
Bug when the side effect matters to a user; otherwise Should fix.

## Fix pattern
Register the listener in the same PR, and test the effect rather than the emit call.

## Example
```ts
events.emit('order.refunded', order); // no listener: the customer never gets the email
```
