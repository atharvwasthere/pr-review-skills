# Overlay contract

The core is generic. Everything specific to one codebase or team lives in a private overlay that the core discovers at review time: helper names, house rules, the system map, runtime facts, principles, voice and tone.

Skills have no import mechanism ([Agent Skills specification](https://agentskills.io/specification)), so each skill carries a copy of the core in `references/core/` with a `core.sha256`. CI runs the sync script in check mode and fails when a copy differs from the source.

## Files

All overlay files live in `.review/` at the root of the repo under review.

| File | Required | Content |
|---|---|---|
| `overlay.yaml` | yes | settings, aliases, class overrides, scores (schema below) |
| `rules/*.md` | no | house rules, one per file |
| `system-map.md` | no | sinks, the per-model sink table, numeric limits, the diff-to-risk table, the evidence playbook |
| `runtime-facts.md` | no | server and user timezones, deploy and release order, shipped client versions and their tail, queue and index settings |
| `principles.md` | no | the house design lens, mapped onto Q1-Q13 |
| `hld-template.md` | no | the design-doc template that Q11 reviews against |
| `voice.md` | no | length and format rules for comments; anonymised; nothing traceable to a person |
| `tone.md` | no | the optional tone layer's rules ([tone-contract.md](tone-contract.md)) |

When several repos share one system (a client and its server), keep one `system-map.md` and reference it from each repo's `.review/`, so the maps cannot drift apart.

## overlay.yaml

```yaml
core_version: 1.0.0            # the core version this overlay was written against
aliases:                       # house names for core concepts
  tenant_key: tenant_id
  money_helper: "decimal.add / decimal.sub, results wrapped in toNumber()"
  tx_wrapper: "db.runTransaction"
  after_commit: "afterCommit()"
  api_client: "src/api/client.ts"
inline_cap: 7                  # Should fix + Question inline; Bugs are uncapped
max_shards: 12                 # ledger shards per PR; past this, hunks are reported 'not checked: budget'
hotfix:
  bases: [release, "release-*"]
  labels: [hotfix]
classes:                       # core or skill class ids
  key-index-lists: { enabled: false, reason: "lists here are static; 0 defects in 12 months" }
  money:           { severity: raise }            # floor classes: raise only
waiver_marker: "review: justified --"
suppressions:                  # data, not code; written by the learning loop
  - check: unused-export
    effective_fp_rate: 0.18
    findings: 34
    status: probation
```

## House rule files

`rules/*.md` use the same headings as class files: `## Mechanism`, `## Diff signal`, `## False-positive trap`, `## Severity`, `## Fix pattern`, `## Example`. Frontmatter:

```yaml
---
id: invoice-number-gap
specializes: data-integrity      # the core or skill class it narrows
applies_to: ["src/billing/**"]
source: "incident or decision record link"
---
```

- A house rule may narrow or add to a core class. It may not contradict a floor class.
- `specializes` may be a list. House style and maintainability rules use `specializes: structure`: they are never floor, never Bug, and follow the trade-off rules in [invariants.md](invariants.md#the-structureinvariant-split).
- House style rules apply to new code only. A touched legacy line is not a violation.

## Discovery order

1. An explicit `--overlay <dir>` argument.
2. `.review/` read **from the merge-base**, not the PR head (`scripts/find_overlay.sh`). A PR cannot change the rules it is reviewed under. If the PR edits `.review/`, say so in the body and review those edits as code.
3. For each changed file: every `CLAUDE.md` or `AGENTS.md` on its ancestor path, and `.claude/rules/*.md`, also read from the merge-base. The nearest file wins for path-scoped conflicts.
4. No overlay found: run the core alone. Sink checks fall back to a **Question** ([downstream.md](downstream.md)).

Config comes from the first match. Rules are the union of all matches. An explicit instruction from the user in the session overrides everything except the floor.

## Merge rules

- Floor classes always run: `tenancy`, `security`, `contract`, `money`, `null-crash`, `data-integrity`, `silent-success` ([invariants.md](invariants.md)), and every stack class marked `floor: true`.
- For a floor class the overlay may only raise severity or add house rules that specialise it. `enabled: false` or a lower severity on a floor class is ignored, and the review body says so.
- A non-floor class may be disabled only with a `reason`. A disable without one is ignored.
- Floor classes never go on probation, whatever the suppression data says.
- A waiver marker in source silences one non-floor finding on that line. It never silences a floor class.

## Version check

- Read `core_version` from `overlay.yaml` and compare it with the skill's core version.
- Major mismatch: warn at the top of the review body and run with the core's defaults for any setting the overlay names but the core no longer understands.
- Unknown keys: list them in the body; do not guess their meaning.

## What the learning loop writes

The loop ([process.md](process.md), step 9) appends to `suppressions` in `overlay.yaml`: check id, effective false-positive rate, number of findings, status (`active`, `probation`). It changes nothing else. A human reviews and commits those changes like any other code.

## Evaluation pinning

When the skill is evaluated on historical PRs, load the overlay as of the PR's introducing date, and report results with the overlay on and off separately ([eval-method.md](eval-method.md)).
