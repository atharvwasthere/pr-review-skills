---
id: be-module-load-order
title: Module load and registration order
floor: false
severity_default: Bug
signals:
  - "require/import added or moved below its first module-scope use"
  - "import block reordered in a file with side-effect imports"
  - "new require that closes a cycle (A requires B requires A)"
  - "schema.pre/post/plugin call after mongoose.model()"
---

# Module load and registration order

## Mechanism
Module-scope code runs once, top to bottom, at load. Order mistakes there pass lint, type-check and many unit tests, then crash at boot or fail silently.

- Temporal dead zone: a `const`/`let`/`class` used at module scope above its declaration throws `ReferenceError: Cannot access X before initialization`. The server does not start.
- Circular requires: in CommonJS, a module that is still loading returns its partial `module.exports` (often `{}`). A destructured import from it is `undefined` at module scope.
- Side-effect imports (polyfills, instrumentation, config loaders) must run before the modules that rely on them. An import-sort autofix can move them.
- Mongoose: calling `schema.pre()`, `post()` or `plugin()` after `mongoose.model()` compiles the schema does nothing. The hook silently never runs.

Invariant: the process boots, and every registered hook runs.

## Diff signal
- A `require` or `import` moved or added below a module-scope statement that uses it.
- An import block reordered in a file that has side-effect imports.
- A new require between two modules that already require each other's dependents (check the cycle).
- `schema.pre(`, `schema.post(` or `schema.plugin(` below `mongoose.model(` in the same file.

## False-positive trap
- Use inside a function body runs later, after the module finished loading; it is safe.
- A cycle where both sides only use each other inside functions is safe.

## Severity
Bug when the server or a worker cannot boot, or a hook that guards data or sinks never runs. Should fix for a cycle that works today only because of load order.

## Fix pattern
Requires first, then module-scope code. Register hooks and plugins before compiling the model. Break cycles by moving shared code into a third module or requiring lazily inside the function. Verify by booting the process or loading the module in a test, not by type-check.

## Example
```js
// before: boots with ReferenceError; ReportBuilder is used at module scope above its require
const builders = { monthly: new ReportBuilder('monthly') };
const ReportBuilder = require('./ReportBuilder');

// after
const ReportBuilder = require('./ReportBuilder');
const builders = { monthly: new ReportBuilder('monthly') };
```
