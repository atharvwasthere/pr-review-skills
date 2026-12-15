---
id: be-client-contract
title: Breaking change for released clients
floor: true
severity_default: Bug
signals:
  - "\\.gql|\\.graphql: String -> String!, ID -> ID!, removed field, removed enum value, new required argument"
  - "Joi|zod|yup: .required() added to an existing route, unknown keys no longer allowed"
  - "response key renamed or removed; field type changed (number -> string, scalar -> object)"
  - "new value added to an enum that clients decode"
  - "route path removed or changed"
---

# Breaking change for released clients

## Mechanism
Clients that cannot be redeployed with the server (mobile builds, partner integrations, embedded webviews, other services) keep sending the old request and parsing the old response for months.

- GraphQL validates the whole operation before any resolver runs. Tightening an argument to non-null, adding a required argument, or removing a field or enum value fails every old query with HTTP 400.
- A request validator rejects old payloads the same way: a new `.required()` field, or unknown keys rejected by default.
- On the response side, a removed or renamed field, a type change, or a new enum value breaks strict decoders. See `be-sink-released-mobile-clients` for how each decoder fails.

A reviewer's own suggestion can cause this ("make this argument non-null"). Check the fix against consumers before suggesting it (`references/core/evidence-gate.md`).

Invariant: an old client that worked yesterday works today.

## Diff signal
- A schema file diff that adds `!` to an input argument, removes a field or enum value, or adds a required argument.
- A validator schema on an existing route gains `.required()`, loses `.unknown(true)` or equivalent, or narrows a type (`min(1)` on a value that can be fractional).
- A response builder renames or drops a key, or changes its type.
- A new enum value on a field returned to clients.
- A route deleted or its path changed with no stub for old builds.

## False-positive trap
- The field, argument or endpoint is new and has never shipped to any client.
- Additive changes: new optional field, new optional argument, new route.
- Output-field nullability changes still validate. Treat them as Should fix (decoder risk), not a validation break.
- The only consumer deploys in lockstep with the server (same release, no stale tabs that matter). Check the overlay's runtime facts.

## Severity
Bug when a released client sends or parses the changed shape. Question when you cannot tell whether any released client uses it; attach the usage query (requests by client platform and version for that route or operation). Floor class.

## Fix pattern
Make it additive. Keep the old argument nullable and default it on the server. Keep the old field and add a new one. Gate stricter validation on client version. Stub a removed route for old builds. Widen enums in clients before the server emits the new value.

## Example
```graphql
# before (released clients send null for `siteId` when no site is chosen)
type Query { reports(siteId: ID, from: String!): [Report!]! }

# after: breaks every old build that omits siteId
type Query { reports(siteId: ID!, from: String!): [Report!]! }
```
```js
// additive alternative: keep it optional, default on the server
const siteId = args.siteId ?? ctx.defaultSiteId;
```
