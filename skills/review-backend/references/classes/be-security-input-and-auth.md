---
id: be-security-input-and-auth
title: Auth bypass, injection, mass assignment, secrets and unsafe deserialisation
floor: true
severity_default: Bug
signals:
  - "new route or resolver without the auth middleware its siblings use"
  - "req.body or req.query object passed straight into a query filter or update"
  - "$where|\\$function|$accumulator|eval\\(|new Function\\(|vm\\.run"
  - "string-built SQL, shell command or search query from request input"
  - "secret, token or key literal; secrets or full request bodies written to logs"
  - "deep merge of request input into an object; yaml.load or deserialise of untrusted input"
---

# Auth bypass, injection, mass assignment, secrets and unsafe deserialisation

## Mechanism
- **Auth bypass.** A new route, resolver or webhook is mounted outside the router that applies authentication, or skips the permission check its siblings run. Anyone can call it.
- **Operator injection.** A request object reaches a MongoDB filter as-is. `{ "password": { "$ne": null } }` matches every document; `{ "$where": ... }` runs code.
- **String-built queries and commands.** SQL for the analytics store, a shell command or a search query string built by concatenating input lets the caller change the query.
- **Mass assignment.** `req.body` spread into an update lets a caller set fields they must not: role, tenant key, status, price.
- **Secrets.** Keys or tokens committed in code, or written to logs with full request bodies or headers.
- **Unsafe deserialisation and prototype pollution.** `eval`, `new Function`, an unsafe YAML load, or a deep merge of request input that accepts `__proto__` or `constructor` keys.

Invariant: only an authenticated, permitted caller can do this, and input is data, never code or structure.

## Diff signal
See signals. Also: a new webhook or callback endpoint with no signature check; a permission constant different from the one the sibling route uses.

## False-positive trap
- A validator upstream (schema validation middleware) already restricts the input to scalars and an allow-list of keys. Read it before flagging.
- The route is public by design (health check, login, signed webhook). Check the design or ask.
- Parameterised queries with bound values are safe even when the statement text is built in parts.
- Test fixtures with fake credentials.

## Severity
Bug when an unauthenticated or under-privileged caller can reach it, or input can change query structure. Question when a middleware you could not read might cover it; name the file. Floor class: never disabled, never on probation.

## Fix pattern
Mount the route under the authenticated router and reuse the sibling's permission check. Validate input to scalars and an allow-list of keys before it reaches a query. Pick allowed fields explicitly for updates. Use bound parameters for SQL and argument arrays for commands. Load secrets from the secret store, and redact them in logs. Use safe loaders, and reject `__proto__`, `constructor` and `prototype` keys in merges.

## Example
```js
// before: the caller can set role and tenant, and send { "$ne": null } as a filter
router.put('/users/:id', auth, async (req, res) => {
  await User.updateOne({ _id: req.params.id, email: req.body.email }, { $set: req.body });
  res.sendStatus(204);
});

// after
router.put('/users/:id', auth, requirePermission('users.edit'), validate(updateUserSchema), async (req, res) => {
  const { name, phone } = req.body; // scalars, checked by the schema
  await User.updateOne({ _id: req.params.id, tenantId: req.auth.tenantId }, { $set: { name, phone } });
  res.sendStatus(204);
});
```
