---
id: be-sink-released-mobile-clients
title: "Sink card: released mobile clients and embedded webviews"
floor: true
severity_default: Bug
signals:
  - "response field removed, renamed, retyped or newly nullable"
  - "new enum value on a field returned to mobile clients"
  - "GraphQL schema field removed or argument tightened"
  - "new required request field or validator tightening on a mobile route"
  - "new minimum app-version gate or app_version_gate change"
---

# Sink card: released mobile clients and embedded webviews

Generic shape: native apps ship builds that stay installed for months. They decode responses with typed models and send requests in the shape they were built with. Embedded webviews run inside the apps but may identify as web clients. Outbound webhook consumers behave the same way: you cannot redeploy them.

## Mechanism
How each decoder fails:
- Lenient JSON decoders ignore unknown fields. A missing or null field becomes null inside a non-null type and crashes later, far from the network code.
- Strict typed decoders fail the whole response on a type change. An enum decoded from a raw value fails on an unknown value even when the property is optional: "optional" tolerates missing or null, not an unknown value.
- GraphQL clients compile queries against a checked-in schema. A removed field fails the whole query on old builds; a non-null field that returns null fails parsing.
- Requests: a new required field or tighter validation rejects old builds with 400.
- A removed or renamed route returns 404 to old builds unless stubbed.
- A minimum-version gate locks out the version tail. A gate meant to require a feature must name a release that contains it.
- Webviews that send a web platform header skip app-version gates, and their traffic counts as web in monitoring.

These failures are mostly HTTP 200 on the server. APM does not see them; crash reporting and client analytics do.

Invariant: every supported build keeps working.

## Diff signal
See signals. Also any change to a response builder used by a mobile route, and any change to a shared serializer.

## False-positive trap
- The field or route is new and no released build uses it.
- The client tolerates unknown values for that field (an explicit unknown case). Check the client model if you can; otherwise ask.
- The route is web-only. Verify with traffic by platform rather than assuming.

## Severity
Bug when a released build crashes, fails to decode or is rejected. Question with the usage query attached when you cannot tell which builds hit the route: requests by platform and app version (often parsed from the user agent) over the last 7 to 30 days, split at the gate value. Floor class (contract).

## Fix pattern
Additive changes only. Keep old fields, add new ones. Return new enum values only to builds that understand them (version-gated mapping), or map them to a known fallback for old builds. Stub removed routes. Before a new minimum version, size the tail that will be locked out and name the release tag that contains the feature.

## Example
```js
// before: old builds decode `paymentMode` as a closed enum; 'BANK_AUTODEBIT' fails the whole response
res.json({ ...txn, paymentMode: txn.paymentMode });

// after: gated mapping for builds that predate the value
const legacyMode = txn.paymentMode === 'BANK_AUTODEBIT' ? 'BANK_TRANSFER' : txn.paymentMode;
res.json({ ...txn, paymentMode: app_version_gate(req, 'AUTOPAY_MODE') ? txn.paymentMode : legacyMode });
```
