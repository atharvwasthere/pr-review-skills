---
id: fe-tenancy-permission
title: Tenant isolation and permission gates in the client
floor: true
severity_default: Bug
signals:
  - '\bfetch\('
  - '\baxios\.(get|post|put|patch|delete|create)\('
  - 'XMLHttpRequest'
  - 'localStorage\.(get|set|remove)Item\('
  - 'resetApiState'
  - 'switch\w*(Org|Tenant|Workspace|Account|Company)'
  - '(hasPermission|usePermission|useAccess|can[A-Z]\w*)\('
---

## Mechanism
- Raw HTTP outside the shared client drops what the client adds: the tenant header, auth refresh, error mapping.
  The request runs under the wrong tenant, or none.
- The tenant often lives in a header read from storage, so it is not part of the query cache key.
  Switching tenant without a cache reset or a full reload can show the previous tenant's cached data.
- A new action or screen has no permission gate while its siblings do.
- The client gate checks a different permission than the backend uses for the same action.
  Users either lose an allowed action or see one that fails with a 403.

## Diff signal
- `fetch(`, `axios.*(` or `XMLHttpRequest` outside the shared API client.
- A new query with no tenant in its arguments, in a code base where the tenant is a header.
- Tenant-switch code with no cache reset or reload.
- A new button, route or menu item with no gate, next to gated siblings.
- A gate whose permission key differs from the one the backend checks for that endpoint.

## False-positive trap
- Tenant-agnostic endpoints: public config, login, static assets.
- A tenant switch that already does a full page reload. Trace the switch flow before calling the cache a bug.
- A client gate is convenience; the backend must still enforce. If the backend check is missing, the finding belongs to the backend review as well.

## Severity
Bug. Tenant isolation is a floor invariant.

## Fix pattern
- Route every request through the shared client.
- Reset the query cache (or reload) on tenant switch.
- Reuse the gate the sibling screens use, with the permission key the backend checks. Cite the backend line.

## Example
```ts
// Before: no tenant header, no auth refresh.
const res = await fetch(`/api/reports/${reportId}`);

// After
const report = await apiClient.get<Report>(`/reports/${reportId}`);
```
```ts
// Before: switching workspace keeps the old workspace's cached lists.
const handleSwitch = (id: string) => { localStorage.setItem('workspaceId', id); navigate(HOME); };
// After
const handleSwitch = (id: string) => {
  localStorage.setItem('workspaceId', id);
  dispatch(api.util.resetApiState());
  navigate(HOME);
};
```
