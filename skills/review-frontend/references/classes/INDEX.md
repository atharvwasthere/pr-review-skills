# Frontend defect classes

Read this table first. Open a class file when its trigger matches the diff, and always open the floor classes.
Signals in each file's frontmatter are candidates for a look, never findings on their own.
Order is rough priority: data correctness first, then grids and overlays, then security, build, and tests.

| id | title | floor | trigger |
|---|---|---|---|
| fe-wrong-entity-data | Wrong entity's data after an entity switch | true | Screen keyed by an id; reducer keeps old value, `data` not `currentData`, unkeyed local state, early return above resets |
| fe-out-of-order-response | Out-of-order response overwrites the newer one | true | Effect or thunk fetches by a changing key with no abort, ignore flag or request-key check |
| fe-form-seed-overwrite | Form seed or merge effect re-runs and overwrites typed input | true | Effect seeds form state from query, route or props without a once-per-source guard |
| fe-silent-success | Silent success - the UI reports success that did not happen | true | Toast, close, navigate or "saved" state after a swallowed or unchecked error |
| fe-money-precision | Money and quantity precision, and field shape in arithmetic | true | Native arithmetic, `toFixed`, `Number(` or truthiness on money or quantity; a field new to arithmetic |
| fe-tenancy-permission | Tenant isolation and permission gates in the client | true | Raw HTTP, tenant switch without cache reset, new action without a gate or with a mismatched gate |
| fe-api-contract-shape | API contract and shape - optional fields, new enum values, round trips | true | New response types, `!.` or casts on server data, enum switch with no default, GET-then-PUT forms |
| fe-derived-state-effect | Derived state synced through an effect, and effect chains | false | Effect whose body only sets state computed from props or state |
| fe-stale-closure-after-await | Stale closures in timers and listeners, and reads reused after an await | false | Timer or listener reading state with empty deps; check, await, then act on the old value |
| fe-cache-freshness | Cache freshness - missing invalidation, forced refetch, fetching read as not ready | false | New mutation or legacy write; forced refetch on mount; `isFetching` in a ready flag |
| fe-ready-gate | Missing ready gate - loading or error read as empty | false | `?? []` data fed into validation, permission or submit logic; ready from `!isLoading` |
| fe-timezone-day-shift | Calendar day shifted by timezone | false | Local-zone formatting or `toISOString` on a calendar-day field |
| fe-mutation-robustness | Double submit, optimistic update without undo, remote write before local check | false | Submit with no pending guard; optimistic patch with no undo; validation after the request |
| fe-grid-stale-cell | Data grid cell renderer paints stale values | false | Cell renderer reads context, closure state or selection with no refresh path |
| fe-grid-lifecycle | Data grid identity and row-model lifecycle | false | Unstable `columnDefs`, inline grid props, purge or datasource swap after a mutation, mount-time node loops |
| fe-render-identity | New object identity each render re-fires effects and memos | false | Inline object or array, or an empty-object fallback, in deps or memoised child props |
| fe-list-keys | List keys attach row state to the wrong item | false | Index or random keys on editable, removable or reorderable rows |
| fe-effect-cleanup | Missing effect cleanup, and cleanup racing the next setup | false | Listener, timer, observer, socket or subscription in an effect with no cleanup |
| fe-rules-of-react | Impure render and hook-order violations | false | Side effects in render, hooks below an early return, components defined inside render |
| fe-popover-portal-focus | Popovers, dialogs and menus - portals, focus traps and asChild | false | Overlay content without portal, `asChild` on a non-forwarding child, stacked modals, outside-click callbacks |
| fe-keyboard-a11y | Custom controls that keyboard and assistive tech cannot use | false | `onClick` on a div or span, `pointer-events-none` as disabled, icon-only button without a name |
| fe-class-merge-conflict | Utility-class override that does not win | false | `cn(base, className)` overriding custom theme tokens, important-prefixed overrides |
| fe-shared-primitive-blast-radius | Shared component, hook or util changed for one caller | false | Diff to a shared component's base classes, defaults, behaviour or return shape |
| fe-real-data-shape | UI built for demo data, not real data shape | false | Fixed widths or truncation on user text, unbounded `.map` lists, plain `includes` search, ambiguous labels |
| fe-client-security | XSS, unsafe URLs and secrets in the bundle | true | `dangerouslySetInnerHTML`, data-driven `href` or `window.open`, secret-like client env vars |
| fe-module-graph-order | Module init order, import cycles and chunk splitting | false | Bundler or chunk config, barrel files, import-block reorder, module-scope reads, `lazy(`, claimed reverts |
| fe-e2e-cannot-fail | End-to-end tests that cannot fail | false | Swallowed catch, `if (isVisible)` branch, cascading skip, manual assertion, unregistered spec |
| fe-e2e-flaky-coupling | End-to-end flakiness and order coupling | false | Hard waits, shared state across tests, CSS or positional selectors, hardcoded ids, cleanup in the test body |

Floor classes cannot be disabled by an overlay, and their severity can only be raised.
Security classes (`fe-client-security`) are on the core floor list: an overlay cannot disable them.
