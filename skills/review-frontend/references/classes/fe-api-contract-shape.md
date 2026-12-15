---
id: fe-api-contract-shape
title: API contract and shape - optional fields, new enum values, round trips
floor: true
severity_default: Bug
signals:
  - 'interface \w*(Response|Dto|Payload|Request)\b'
  - '\w!\.'
  - '\sas\s+I?[A-Z]\w+'
  - 'transformResponse'
  - 'switch\s*\(\s*\w*\.?(status|type|kind|state)\s*\)'
  - 'JSON\.parse\('
  - 'method:\s*.(PUT|PATCH).'
---

## Mechanism
The client's types are a claim about the server. When the claim is wrong, the code trusts undefined.
- A response field is typed required but the server omits it on some variants. Code reads `x.y.z` and crashes, or takes the wrong branch.
- A non-null assertion or a cast hides the gap from the compiler.
- The server adds an enum value; a `switch` with no default renders nothing or throws. Or the client sends a new value the server does not accept yet.
- Round trip: a form GETs a document and PUTs it back. A new field, a new default, or a removed key makes the PUT fail validation, or overwrites server fields the form does not know about.
- A request or response shape shared with other clients (mobile apps, other screens) is reshaped for one screen.

Settle it against the server's serializer and validator (the twin repo), not the client type.

## Diff signal
- New or changed response interfaces with non-optional fields.
- `!.` and `as Type` on response data.
- A `switch` on a server enum with no default.
- A form that sends back the whole fetched object.

## False-positive trap
- Fields the server always sends. Verify in the serializer before flagging.
- Fields behind a version or feature gate the client also checks.

## Severity
Bug. Contract and null-crash are floor invariants.

## Fix pattern
- Type variant-only fields as optional and handle the missing case.
- Add a default branch that renders a safe fallback for unknown enum values.
- Send only the fields the form owns (a PATCH of changed fields, or an explicit pick).
- Cite the server line that proves the shape.

## Example
```ts
// Before: `carrier` is only present once a shipment is dispatched.
interface IShipmentResponse { id: string; carrier: { name: string } }
const label = shipment.carrier.name;

// After
interface IShipmentResponse { id: string; carrier?: { name: string } }
const label = shipment.carrier?.name ?? 'Not dispatched';
```
```ts
// Before: PUT sends back every fetched field, including server-computed ones the validator rejects.
updateProfile({ ...fetchedProfile, phone });
// After
updateProfile({ id: fetchedProfile.id, phone });
```
