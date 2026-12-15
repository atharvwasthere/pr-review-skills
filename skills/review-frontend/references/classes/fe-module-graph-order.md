---
id: fe-module-graph-order
title: Module init order, import cycles and chunk splitting
floor: false
severity_default: Bug
signals:
  - 'manualChunks'
  - 'vite\.config'
  - '^\+\s*export \* from'
  - '^\+\s*import\s'
  - '\blazy\('
  - '^\+\s*(export\s+)?const\s+\w+\s*=\s*\w+\.\w+'
  - '^\+\s*(const|let)\s+\w+\s*=\s*window\.\w+\.'
---

## Mechanism
Type checks, lint and the build do not execute the module graph. These pass all three and then blank the page:
- A binding read at module scope before its import finished evaluating (temporal dead zone), often through an import cycle.
- An import-order autofix that moves a side-effect import below code that depends on it.
- A chunk-splitting change that splits a cycle across chunks.
- A module-scope read of a global set by a script that has not loaded yet.
- A lazy import with no error handling, which fails when a deploy removes the old chunk.
- A file the PR says it "reverts" that does not match base exactly, silently dropping config.

## Diff signal
- Edits to the bundler config, chunk rules, barrel files, or the import block of a file with side-effect imports.
- New module-scope constants built from imported values.
- New `lazy(` calls.
- A PR description that claims a revert.

## False-positive trap
- `import type`-only changes.
- Reordering in a file with no side-effect imports and no module-scope reads.
- Module-scope reads of values from leaf modules with no imports back.

## Severity
Bug when a blank page or boot failure is shown or reasoned from the graph.
Question otherwise: ask for a page load as proof, with the command to run.

## Fix pattern
- Read imported values inside functions, not at module scope, when the import may be in a cycle.
- Keep side-effect imports first and pin them.
- Prove it: load the app (dev server for import changes, production build preview for chunk changes) with no page error.
- For a claimed revert, show `git diff <base> -- <file>` is empty.

## Example
```ts
// Before: statusLabels.ts imports from orderView.ts, which imports statusLabels.ts.
// At module scope this read happens before ORDER_STATUSES is initialised.
export const STATUS_OPTIONS = ORDER_STATUSES.map((s) => ({ value: s, label: labelFor(s) }));

// After: compute on use.
export const getStatusOptions = () => ORDER_STATUSES.map((s) => ({ value: s, label: labelFor(s) }));
```
