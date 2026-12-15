---
id: be-guard-order
title: Guard after the write, or scope check not first
floor: false
severity_default: Should fix
signals:
  - "a throw or validation call textually after create/save/update in the same function"
  - "first throw in a handler is not the tenant or permission check"
  - "error message that includes another entity's name or state before the scope check"
  - "expensive aggregation or external call before authorization"
  - "a new gate inserted ahead of existing checks"
---

# Guard after the write, or scope check not first

## Mechanism
The content of each check is right; its position is wrong (CWE-696, incorrect behaviour order).

- Guard after the write: the function persists, then refuses. The refusal throws, but the log row, ledger entry or remote call already happened outside any transaction.
- Scope not first: a check like "is it archived?" runs before "is it yours?". The error tells a user from another tenant that the record exists and what state it is in.
- Expensive work before authorization lets unauthorised callers trigger it.
- A new gate inserted before existing checks changes who is refused. A version gate placed before a cut-off check can refuse every write, not only old clients.

Invariant: a refused request leaves no trace and reveals nothing.

## Diff signal
- In one function: `create`, `save`, `update` or an external call, then a `throw` or validate call that could refuse.
- The first `throw` in a handler is not the tenant or permission one.
- An error message that interpolates a record's name or state before the scope check.
- A new check inserted at the top or middle of an existing check sequence.

## False-positive trap
- The write and the guard share one transaction with a session, so the throw rolls the write back. Check for the session.
- Some check orders are product decisions (which error the user sees first). Ask, do not assert.

## Severity
Should fix by default. Bug when a refused request leaves a persisted write or external effect, or when the order leaks another tenant's data (then also apply `be-tenant-scope`).

## Fix pattern
Order every function as: scope → validate → write → commit → respond → side effects → log. Load the record with the tenant filter first, so "not yours" and "does not exist" look the same.

## Example
```js
// before: tells any caller that the record exists and is archived; logs usage before refusing
async function logUsage(assetId, auth, entry) {
  const asset = await Asset.findById(assetId);
  await UsageLog.create({ assetId, ...entry });
  if (asset.archived) throw new BadRequest(`${asset.name} is archived`);
  if (String(asset.tenantId) !== auth.tenantId) throw new Forbidden();
}

// after
async function logUsage(assetId, auth, entry) {
  const asset = await Asset.findOne({ _id: assetId, tenantId: auth.tenantId });
  if (!asset) throw new NotFound('asset');
  if (asset.archived) throw new BadRequest(`${asset.name} is archived`);
  await UsageLog.create({ assetId, tenantId: auth.tenantId, ...entry });
}
```
