---
id: be-tenant-scope
title: Missing tenant or project-membership scope
floor: true
severity_default: Bug
signals:
  - "findById\\(|findOne\\(\\{ *_id|updateOne\\(\\{ *_id|deleteOne\\(\\{ *_id"
  - "a client-supplied id reaches a read, update or delete"
  - "aggregation $match, search filter or analytics WHERE without tenant_key"
  - "tenant_key read from req.body or req.query instead of the auth context"
  - "new guard added to one entry point that mints or writes the same thing as others"
---

# Missing tenant or project-membership scope

## Mechanism
A client-supplied id reaches a read, update or delete without the tenant key (`tenant_key`) in the same filter. Any user who learns or guesses an id can read or change another tenant's record (OWASP API1:2023, broken object level authorization).

The same gap exists one level down. The query carries the tenant but not the project, team or site the user belongs to, so a user reads projects they were never added to. Check what the sibling module scopes by, and require the same.

Search and analytics stores have their own query builders. A filter added to the database query is not automatically in the search or analytics query.

Invariant: tenant isolation; a user sees only what their membership allows.

## Diff signal
- A lookup by id built from `req.params`, `req.body` or resolver args: `findById(id)`, `updateOne({ _id: id })`, `deleteOne({ _id })`.
- An aggregation `$match`, a search `bool.filter` or an analytics `WHERE` without the tenant key.
- `tenant_key` taken from the request body or query string instead of the authenticated context.
- A new endpoint that reads per-project data in a module whose siblings check membership, while the new one checks only the tenant.
- A new guard (second factor, approval state, membership) on one entry point while sibling entry points that mint the same token or write the same record stay unguarded. Run the sibling-entry-point step in `references/core/omissions.md`: grep every path that produces the same outcome, and anchor the finding on the new guard line.

## False-positive trap
- The id was resolved earlier in the same request from a tenant-scoped parent (parent loaded with the tenant, children loaded by parent id).
- A global query plugin or middleware injects the tenant key. Read it before flagging.
- Internal or admin routes behind a separate auth layer that tenant users cannot reach.
- A tenant id from the body is fine when middleware has already checked it against the caller's memberships. Find that check.

## Severity
Bug when a tenant user can reach it with a crafted id. Question when scoping might come from middleware you could not read; name the file to check. Floor class: never disabled, never on probation.

## Fix pattern
Put the tenant key, and the membership key where the sibling module uses one, in the same filter as the id. Reuse the sibling module's scoping helper rather than writing a new check. Add the same filter to the search and analytics queries for the same screen.

## Example
```js
// before: any tenant can read any invoice by id
const invoice = await Invoice.findById(req.params.id);

// after: tenant from the auth context; membership scoped like the sibling projects module
const invoice = await Invoice.findOne({
  _id: req.params.id,
  tenantId: req.auth.tenantId,
  projectId: { $in: req.auth.projectIds },
});
if (!invoice) throw new NotFoundError('invoice');
```
