---
name: review-frontend
description: Review a frontend pull request or local diff in a React + TypeScript codebase and produce evidence-backed findings (Bug, Should fix, Question, nit:) anchored to changed lines. Use when asked to "review this PR", "review my frontend changes", "review PR #123", "code review this branch", "re-review after the fixes", "is this React change safe to merge", or "check this diff for bugs" in a repo using React, Redux or RTK Query, Tailwind/shadcn/Radix, AG Grid, Vite or Playwright. Finds defects by walking real user sequences, checking ordering, and matching frontend defect classes; posts only on the user's go-ahead. Not for backend services (use review-backend), not an auto-fixer, not a linter.
---

# review-frontend

A pull-request reviewer for React frontends. It reports defects that a user or a later change would hit, with a concrete scenario for each.
It does not restate lint, does not praise, and treats zero findings as a valid result.

Headline rule: **no finding without a failure scenario, and no concession on an invariant.**

## When to use

- A frontend PR, branch, or local diff needs review before merge.
- A re-review after the author pushed fixes to an earlier review.
- A hotfix or release PR that needs a fast, harm-only pass.
- A merge, sync or back-merge PR (reviewed as a delta only).

Do not use it for backend code (use `review-backend`), for writing fixes, or for running the test suite.
If the PR spans both repos, run both skills and pass each the other's diff as context.

## Inputs

- The PR (number or URL) or a branch / commit range. Default base: the repo's default branch.
- Optional: `--overlay <dir>` to point at a house overlay; `--base <branch>`; `--post` intent (posting still needs the user's go-ahead); `--hotfix` to force hotfix mode.
- Read access to the repo. When available, the twin backend repo, the issue tracker, and read-only production telemetry. Without them, evidence that needs them becomes a Question with the exact query attached.

## Stack scope

React 18 (function components, hooks, concurrent rendering), TypeScript, Redux classic (actions, reducers, thunks) and RTK Query, Tailwind with a class-merge helper, shadcn/ui on Radix primitives, AG Grid, react-router v6, Vite, Playwright end-to-end tests.
The class files describe library mechanisms generically. Versions, house helpers, and house conventions come from the overlay.

## Core references

The engine is shared with `review-backend` and copied into `references/core/` (do not edit the copies; `scripts/sync-core.sh --check` in the source repo verifies them against `core.sha256`).

| file | use it for |
|---|---|
| `references/core/process.md` | the pipeline, PR types, hotfix and merge modes, size handling, intent ladder, re-review, learning loop |
| `references/core/overlay-contract.md` | finding and loading the house overlay |
| `references/core/hunk-questions.md` | the questions each changed hunk triggers, and the fact to fetch for each |
| `references/core/flow-walk.md` | tracing real user sequences through the change |
| `references/core/ordering.md` | statement tagging and the frontend ordering rules |
| `references/core/omissions.md` | sibling entry points, field-shape trace, reading library source |
| `references/core/downstream.md` | other consumers and sinks of what the change writes |
| `references/core/design-questions.md` | design questions and their budgets by PR type |
| `references/core/invariants.md` | the floor classes and the structure / invariant split |
| `references/core/evidence-gate.md` | the finding schema and the drop / demote rules |
| `references/core/output-format.md` | labels, comment template, review body |
| `references/core/tone-contract.md` | optional tone layer and its safety filter |
| `references/classes/INDEX.md` | the frontend defect classes in this skill |

## Pipeline

Follow `references/core/process.md` end to end. The frontend-specific parts of each step are below.

1. **Load the overlay.** Follow `references/core/overlay-contract.md`. Run the plugin's `scripts/find_overlay.sh` inside the repo under review; it reads `.review/` from the merge-base, never the PR head, so a PR cannot change its own rules. Note the overlay's `core_version`; warn if it differs from this core. With no overlay, run on core and classes alone and say so in the review body.

2. **Intake.** Pin the latest head SHA and re-check it before posting. Classify the PR type, detect hotfix mode and merge/sync PRs, measure size, and climb the intent ladder (`process.md`). Never ask for a design doc on a fix.

3. **Context.** Read past the diff:
   - callers and the bodies of every helper and hook the changed code calls; resolve import aliases before saying which component renders;
   - the base-branch behaviour of each changed path (regression check);
   - the twin backend repo when data crosses the boundary: the serializer, validator, and permission check for each endpoint the change touches;
   - the installed library source for any event or callback contract the diff relies on (`omissions.md`);
   - existing review threads and author replies. Never repeat a finding the author already rebutted with a reason. Code written in response to any review comment gets the full check and counts as higher risk.

4. **Hunk ledger** (`references/core/process.md`, step 2.9). Every PR, every size, every mode.
   - Run `scripts/hunk_ledger.py` on the PR diff. Every hunk (H1, H2, ...) ends the review as `checked` or `not checked: <budget | generated | binary | deleted file>`. No other reason, no globs, no "skimmed".
   - `checked` means its lines were read and step 5's passes applied, with any context they needed opened. That includes the per-hunk questions its content triggers (`references/core/hunk-questions.md`), each answered with the fact it fetched (`file:line`) or `unknown`.
   - No deferrals in notes. "Did not check the sink / consumer / library contract" becomes a **Question** with the check, or the hunk is `not checked`.
   - Large PRs: `scripts/ledger_shards.py` splits the ledger into risk-ordered shards (≤60 hunks or ≤1,500 added lines). Give each shard to its own sub-agent with these instructions. Past the cap (overlay `max_shards`, default 12), hunks are reported `not checked: budget`.
   - Before rendering, `scripts/ledger_check.py <ledger> <review>` must pass. The body carries the Coverage line.
   - Frontend shard-order raisers: shared primitives and shared hooks, the API client or base query, reducers, the store setup, bundler config, barrel files, route definitions, e2e page objects.

5. **Generate findings.** Run each pass that its trigger allows. Run the generation twice with a different file order; a finding survives if it recurs or carries hard evidence. No open-ended "find more" loops.
   1. *Flow walk* (`flow-walk.md`): pick 1-3 real user sequences through the changed code. Step through state across hooks, effects, the store, and the next screens. Include entity switches, refetches, and a failed request.
   2. *Ordering* (`ordering.md`): per changed handler, effect, thunk or reducer, check the frontend rules. A value read before an await is re-read after it. A fetch resets on pending and aborts or ignores in cleanup. No async teardown is shared with the next setup. Close, navigate and toast come only after confirmed success. Optimistic patches have an undo and invalidation is gated on success. Hooks sit above every return. Module-scope bindings are bound above their use.
   3. *Classes*: read `references/classes/INDEX.md`. Grep the diff with each class's `signals` to pick candidates, then open those class files plus every floor class. A signal match is a reason to look, never a finding.
   4. *Omissions* (`omissions.md`): when the PR adds a gate, guard, or reset, list every other path to the same outcome (other entry points, other screens, near-duplicate copies). For any field newly used in arithmetic, cite its writer's unit.
   5. *Downstream* (`downstream.md`): other screens that read the same slice, cache tag, or shared component; e2e locators and page objects that the change invalidates; web forms that send back a fetched document.
   6. *Design* (`design-questions.md`) within the budget for the PR type. Hotfix and merge PRs get none.
   7. *Tests*: can each new or changed test fail on the old code? See `fe-e2e-cannot-fail`. Check the PR description's claims ("tested X") against what actually ran.

6. **Evidence gate.** Apply `references/core/evidence-gate.md` to every candidate. Each finding needs a changed-line anchor, a scenario, the invariant it breaks, a defect or trade-off label, reachability, a premise check of any rationale comment on the line, and a suggested fix checked against its consumers. Use `references/core/invariants.md` to separate invariants (never conceded) from structure (conceded readily).

7. **Do-confirm** (below). Run it after the free review, as a check, not as the review.

   Then run the independent check (`process.md`, step 4.1) on every surviving finding, nits included: a fresh checker who cannot see which pass produced it.
8. **Budget.** Apply the caps in `process.md`. A Bug with a concrete trigger is never capped. Missing evidence turns a finding into a Question with the query attached; it never silently drops it.

9. **Render** with `references/core/output-format.md`; apply the optional tone layer only as `references/core/tone-contract.md` allows. No emoji.

10. **Post** only on the user's explicit go-ahead, in one review call, with anchors validated locally. Never touch a pending draft review.

11. **Re-review and learn** as `process.md` describes: verify each earlier finding on the new head, review only new code, keep numbering, record outcomes for the learning loop.

## Do-confirm list

Pause after the free review. For each item: confirmed, not applicable, or a finding. Each points to a class file.
In hotfix mode these items stay inline; only scope is cut.

1. **Entity switch shows only that entity's data.** Reset on pending and error, `currentData` on keyed screens, local state keyed by id, stale responses aborted or ignored. (`fe-wrong-entity-data`, `fe-out-of-order-response`)
2. **No effect overwrites truth.** No derived state synced by an effect that writes state, no effect chains, form seeds run once per source. (`fe-derived-state-effect`, `fe-form-seed-overwrite`)
3. **Every write keeps caches fresh.** Each writer, including legacy ones, invalidates the right tags; no forced refetch; ready is not fetching. (`fe-cache-freshness`, `fe-ready-gate`)
4. **Numbers and days are exact.** Money and quantity go through the decimal helpers, fields new to arithmetic cite the writer's unit, calendar days are not shifted by timezone. (`fe-money-precision`, `fe-timezone-day-shift`)
5. **No silent success.** Every success toast, close, navigate, or status traces back to a confirmed result; no swallowed error reaches a success path. (`fe-silent-success`)
6. **Shared changes are scoped.** A change to a shared primitive lists its callers and near-duplicate copies, and is additive or opt-in. (`fe-shared-primitive-blast-radius`)
7. **Tenancy and permission hold.** No raw HTTP, no cached data across a tenant switch, and each new gate matches the backend's permission for that action. (`fe-tenancy-permission`)
8. **Real data shape fits.** Long and non-Latin names, empty values, huge lists, and near-duplicate names render and search correctly. (`fe-real-data-shape`)
9. **Proof exists.** Each new e2e test can fail on the old code, and any module-graph change (imports, chunks, module-scope constants, a claimed revert) was loaded in a real browser. (`fe-e2e-cannot-fail`, `fe-module-graph-order`)

## Modes

- **Hotfix mode** (release base, urgent fix, hotfix label, or the user says urgent): changes what is posted inline, never coverage. Inline only production harm, the floor classes, the do-confirm list, and "does the fix's own test fail on the old code". No design pass, no nits, no refactor or split suggestions. Everything else becomes a **Follow-up**.
- **Merge / sync / back-merge PR**: every hunk goes in the ledger like any other PR; "reviewed in the constituent PR" is not a reason to skip. Also read the merge's own changes (`git show --remerge-diff`) and run eslint on the touched files rather than assuming it ran. No design or split comments.
- **Large PR**: shard the ledger (step 4). Suggest a split only for mixed concerns, never for file count alone.

## Overlay

The overlay (`.review/` in the repo under review, loaded per `references/core/overlay-contract.md`) supplies the house layer:
- `overlay.yaml`: core version, aliases (decimal helpers, API client, permission hook, date helper, tenant key), class enable / disable with a reason, severity changes, hotfix rules, inline cap, suppression list.
- `rules/*.md`: house rules; each names the class it specializes, using the ids in `references/classes/INDEX.md`.
- `system-map.md`, `runtime-facts.md`: shared surfaces, user and server timezones, release order, library versions, framework settings that change which classes matter.
- `principles.md`, `hld-template.md`, `voice.md`, `tone.md`: the design lens, doc template, and optional voice and tone.

Floor classes cannot be disabled by an overlay, and their severity can only be raised. Overlay house-style rules apply to new code only; never block on a touched legacy line.

## Output

Use `references/core/output-format.md` for labels (**Bug**, **Should fix**, **Question**, **Follow-up**, `nit:`), the comment template, and the review body (verdict, before-merge list, the tracked Follow-ups block, and the Coverage line: hunks checked of total, and every hunk not checked with its reason).
Show the full draft to the user before posting.
