---
id: be-sink-web-form-round-trip
title: "Sink card: web form round-trip (GET doc then PUT doc)"
floor: true
severity_default: Bug
signals:
  - "new schema default ([] or {}) on a field the update validator forbids or restricts"
  - "update validator gains .forbidden(), .required(), or rejects unknown keys"
  - "GET response adds computed, populated or read-only fields"
  - "new enum value the edit form does not list"
  - "PUT handler that replaces the whole document from the body"
---

# Sink card: web form round-trip (GET doc then PUT doc)

Generic shape: a web form loads a record with GET, lets the user edit some fields, and sends the whole object back with PUT or PATCH. The web client deploys with the server, so the risk is not old builds but mismatch between what GET returns and what the update validator accepts. Open tabs from before a deploy add a short window of old shapes.

## Mechanism
- A new schema default (`[]`, `{}`) appears in GET responses. If the update validator forbids that key or restricts it, every save from the form fails.
- GET adds computed, populated or read-only fields. A strict validator rejects them when the form sends them back.
- A new enum value the form's select does not list is saved back as blank or the first option.
- A PUT that replaces the whole document wipes fields the form never loaded.

Rule: GET doc → PUT doc must still validate.

Invariant: saving an unchanged form changes nothing and succeeds.

## Diff signal
See signals. For each changed field, read the GET serializer and the update validator side by side.

## False-positive trap
- The form strips read-only keys before sending (read the client code or ask).
- The update path is PATCH with an explicit field whitelist.

## Severity
Bug when an unchanged save fails or wipes data. Floor class (contract).

## Fix pattern
Let the update validator accept (and ignore) every key GET returns, or strip read-only keys in one shared place on the server. Add new enum values to the form before the server emits them. Use field-level updates instead of whole-document replace.

## Example
```js
// before: GET now returns `tags: []` by default, but the update schema forbids `tags`
const updateTicket = Joi.object({ title: Joi.string(), priority: Joi.string(), tags: Joi.forbidden() });

// after: accept what GET returns; ignore what the form must not change
const updateTicket = Joi.object({ title: Joi.string(), priority: Joi.string(), tags: Joi.any().strip() })
  .unknown(false);
```
