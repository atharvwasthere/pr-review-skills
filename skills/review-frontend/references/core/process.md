# Review process

Core version: 1.0.0. The overlay's `core_version` is checked against this ([overlay-contract.md](overlay-contract.md)).

Every review runs these steps in order. Each step ends with a gate. Do not start the next step until its gate holds.

Step numbers here are the reference. The stack skill's own list is a summary with its own numbering; when it cites "step N" of this file, it means these.

Linked files are in this folder. The stack skill adds its own class files and its do-confirm list.

## 0. Pin the head

- Record the PR's head SHA, base branch and merge-base. Every finding is checked against this head.
- Re-read the head SHA before posting (step 7). If it moved, review the new delta and re-check every anchor.
- Reason: findings written against code that has since changed get rebutted as "not applicable to current code".

Gate: head SHA, base and merge-base are written down.

## 1. Intake

### 1.1 PR type
Pick one primary type from the diff, title, base branch and labels.

| Type | Signal |
|---|---|
| bugfix | fixes a reported failure; links a bug ticket or crash report |
| feature | new behaviour, new surface |
| refactor | claims no behaviour change |
| migration/script | schema or index change; one-off or recurring data script |
| tests-only | only test files change |
| docs-only | only docs change |
| merge/sync | a merge between long-lived branches (release into main, back-merge), or a squash that re-lands an already-reviewed PR |

### 1.2 Hotfix mode
Hotfix mode is a flag on top of the type. It is on when any of these hold: the base is a release or production branch; the PR has a hotfix label; it links a production bug or crash report; the user says it is urgent.

Hotfix mode cuts scope, not depth.
- Off: design pass, nits, refactor suggestions, split suggestions, tone.
- Still inline: floor classes ([invariants.md](invariants.md)), the skill's do-confirm items, the flow walk of the fix (including one case the fix must not block), and "does the fix's own test fail on the old code?".
- Everything else becomes a **Follow-up** ([output-format.md](output-format.md)): non-blocking, tracked.
- Hotfix mode never reduces coverage. Every hunk in the ledger (step 2.9) is still checked or reported as not checked.
- Reason: a fix shipped under pressure is a risky change in its own right.

### 1.3 Merge/sync PRs
- The ledger lists every hunk of the PR diff against its base, like any other PR. "Already reviewed in the constituent PRs" is not a reason to skip a hunk: escaped defects reach release through reviewed constituents.
- Also read what the merge itself changed (`git show --remerge-diff <merge-sha>`; for a sync PR, the diff against the original PR). Conflict resolutions are higher risk.
- Run the linter and type checker on the touched files yourself. Do not assume CI ran them. Conflict resolutions produce duplicate members, lost lines and stale imports that only a linter run shows.
- No design, split or style comments.

### 1.4 Size
- Over 400 changed lines or over 20 files: say so in the body ([Czerwonka et al.](https://microsoft.com/en-us/research/wp-content/uploads/2015/05/PID3556473.pdf): useful feedback falls as files grow).
- Suggest a split only when the PR mixes concerns: a mechanism plus its adoption, a refactor plus a behaviour change ([Google, Small CLs](https://google.github.io/eng-practices/review/developer/small-cls.html)). Never for file count alone. Never in hotfix or merge/sync PRs.
- Then build the hunk ledger (step 2.9).

### 1.5 Intent ladder
Find what the PR is meant to do. Stop at the first rung that answers it.
1. PR description.
2. Linked ticket (fetch it).
3. Twin PR in the other repo.
4. Commit messages.
5. Behaviour on the base branch.
6. Tests in the PR.
7. One conditional question: "If the intent is X, then <scenario>."

Never comment "missing design doc" or "missing spec" on a fix.

### 1.6 Claims inventory
List every checkable claim in the description and commits. Each claim becomes a check.
- "Reverts file F": `git diff <merge-base> HEAD -- F` must be empty.
- "Tested": which test ran, and can it fail on the old code?
- "No behaviour change": compare with the base branch ([flow-walk.md](flow-walk.md)).
- "Faster" or "cheaper": needs a measurement ([evidence-gate.md](evidence-gate.md), rule 7).
- "Fixes X": does it fix the root cause or the reported symptom ([design-questions.md](design-questions.md), Q3)?

Gate: type, hotfix flag, intent (or the one question) and the claims list are written down.

## 2. Context

Most real escaped defects need more than the diff. Load in this order.
1. Diff hunks at the pinned head.
2. The call graph of each changed function: callers, the bodies of callees (not their names), and import lines. Resolve aliases and re-exports before claiming "A renders B" or "helper H fixes it".
3. Base-branch behaviour of every changed path.
4. Installed library source for any event, callback or lifecycle contract the diff relies on ([omissions.md](omissions.md)).
5. The other repo when data crosses a client-server boundary. Read the current consumer before judging a response change.
   - If a twin PR ships with this one, pin its head too and read it as part of the change. Code that exists only in the twin is not "missing".
   - Check absence claims **per caller**: match the HTTP method and request shape each caller really sends, not only the path. One screen may GET a route that another POSTs to.
   - Read other code at the base branch's main line (`git rev-list -1 --first-parent <base>`). A plain `rev-list` can land on a side-branch commit that was never the released state.
6. Review threads: comments, author replies, accepted reasons. Mark code written in response to any review comment, human or bot, as higher risk. It gets the full check.
7. Design docs and decision records, if any. The design doc is the contract: code that disagrees with it is a finding ("follow the doc, or update both in this PR").
8. The overlay, loaded from the merge-base ([overlay-contract.md](overlay-contract.md)): house rules, system map, runtime facts (server timezone, release order, shipped client versions).
9. Hunk ledger. Every PR, every size, every mode.
   - Run `scripts/hunk_ledger.py` on the PR diff. It lists every changed hunk with an id (H1, H2, ...).
   - Every hunk ends the review with exactly one status: `checked`, or `not checked` with a reason. Allowed reasons: `budget` (the developer's cap was reached), `generated` (lock file, build output, snapshot), `binary`, `deleted file`. Nothing else.
   - `checked` means the hunk's lines were read, the passes in step 3 were applied to them, and any context they needed was opened. A file name in a list is not a check. No globs.
   - No deferrals. "Did not check X" for a checked hunk (a sink, a consumer, a library contract) never lives in notes: it becomes a **Question** with the check that settles it, or the hunk is `not checked` with the reason.
   - Large PRs: split the ledger into shards (`scripts/ledger_shards.py`: at most 60 hunks or 1,500 added lines each) and give each shard to its own sub-agent with the same instructions. Order shards by risk: fan-in, shared shapes (validator, schema, response, exported type, shared helper), money, tenancy, transactions, sinks, contracts, migrations, build config. Never by diff size.
   - Budget: the developer sets the shard cap (overlay `max_shards`, default 12). Shards past the cap are reported hunk by hunk as `not checked: budget`. The cap changes what is reported, never what is claimed: nothing outside the checked hunks is described as reviewed.

   - The review output that `ledger_check.py` reads, with one `ledger` entry per hunk. The script checks that every hunk has a status; it does not judge the answers.
     `{"findings":[...],"ledger":[{"hunk":"H1","status":"checked"},{"hunk":"H2","status":"not_checked","reason":"generated"}]}`
   - Diff only, with no repo: review what is visible, say so in the body, and apply the Question rule in [evidence-gate.md](evidence-gate.md), rule 2, to everything else.

Gate: for every file you will comment on, you can name its callers or consumers. `scripts/ledger_check.py` passes on the review output: every ledger hunk has a status, and every `not checked` has an allowed reason.

## 3. Generate

Run the passes in this order. Each pass runs only when its trigger fires.

| # | Pass | Trigger | Method |
|---|---|---|---|
| 0 | Per-hunk questions | every checked hunk, by content trigger | [hunk-questions.md](hunk-questions.md) |
| 1 | Flow walk | any behaviour change | [flow-walk.md](flow-walk.md) |
| 2 | Ordering | a changed function with an await, write, transaction, side effect, effect, module-scope code or release step | [ordering.md](ordering.md) |
| 3 | Stack classes | a class's diff signal | the skill's `references/classes/` |
| 4 | Omissions | a new gate, guard or scope; a field newly used in arithmetic; a library contract; a changed shared function | [omissions.md](omissions.md) |
| 5 | Downstream | a write to a mapped model; a contract, enum or response-shape change | [downstream.md](downstream.md) |
| 6 | Design | design budget for this PR type is above 0 | [design-questions.md](design-questions.md) |
| 7 | Tests | test files change, or the PR is a fix | below |
| 8 | Do-confirm | always, after passes 1-7 | the skill's list (at most 9 items) |

Do-confirm runs after the free review, not instead of it. For each item, confirm it holds or point to the finding it produced.

### Tests pass
- Each new or changed test can fail. A fix's test must be red on the old code: run it on the base, or show the line that makes it red.
- No swallowed catch around an action or assertion. No "if visible" branch without a hard assertion after it. No assertion against the value the code under test produced.
- Missing seed data fails the test; it never skips it. No `.only`. The run shows the expected test count.
- The suite is registered with the runner (glob, index file or config).
- A failing test is never made green by loosening the assertion, an either-or expectation, a retry or a skip.

### Generation discipline
- Run generation twice, independently, with a different file order. On a PR of a few hunks, do the second pass by re-deriving each finding from the code alone. A finding survives the merge if it recurs or carries hard evidence: a quoted line that shows the trigger, a failing test, a query result ([SWR-Bench](https://arxiv.org/html/2509.01494v1); [Cursor Bugbot](https://cursor.com/blog/building-bugbot), vendor).
- A Bug with a concrete trigger survives on one pass.
- No open-ended "find more" or self-critique loops. They raise recall and add more noise than signal ([CR-Bench](https://arxiv.org/html/2603.11078v1)).

Gate: a candidate list, each with its pass and anchor.

## 4. Evidence gate

Run every candidate through [evidence-gate.md](evidence-gate.md). It drops, demotes or labels each one.

Gate: every surviving finding has claim, anchor, scenario, invariant, kind, reachability, premise result, fix check and evidence (or the query).

### 4.1 Independent check

The reviewer who wrote a finding is the worst judge of it. Before anything is drafted, someone else checks every surviving finding, nits included.

- Give the checker the claim, the scenario and the code. Hide which pass or agent produced it. Use a fresh sub-agent when you can; otherwise re-derive each finding from the code, not from your notes.
- The checker argues both ways: kill false claims, and don't wave away real ones.
- Verdicts: `valid`, `valid, lower label`, `false` (cite the line that disproves it), `unverified` (with the exact lookup that settles it).
- For every **Bug**, walk the preconditions back to a real user action and test each guard on the way. One unreachable step makes it false or lowers the label.
- An `unknown` left by a reviewer is settled here if code can settle it. Only what code cannot settle becomes a **Question**.
- Merge findings that share a mechanism into one comment that lists every site.

Gate: every finding in the draft has a verdict from someone other than its author.

## 5. Budget

- A Bug with a concrete trigger is uncapped.
- Inline Should fix plus Question: at most 7 (the overlay may change this). Rank by severity, then confidence. The rest go to the body, ranked.
- Design findings count inside the 7 and follow the per-type budgets in [design-questions.md](design-questions.md).
- Nits: one batched comment. None when a linter covers the rule and the linter ran.
- No praise. No "why did you..." without a stated risk ([Bosu et al.](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/bosu2015useful.pdf): questions and praise are rated least useful).
- Budgets are ceilings, never targets. Zero findings is a valid outcome.
- Never trim silently. If a valid finding is left out of the draft, the draft says which one and why, and the user decides. Short comments mean fewer words, not fewer findings.
- Hotfix mode: inline only floor-class and production-harm findings. The rest become Follow-ups.
- **Follow-up** findings: real, non-blocking, tracked. They go in the body's Follow-ups block, never inline, and don't count against the 7.

Gate: inline count within budget; every body item ranked.

## 6. Render

Render with [output-format.md](output-format.md). If the overlay enables a tone layer, apply it after rendering, then the safety filter ([tone-contract.md](tone-contract.md)).

## 7. Post

- Post only on the user's explicit go-ahead.
- Re-check the head SHA. Validate every anchor locally: the line exists at head and sits inside the diff.
- Post in one review call per PR. Bulk or looped calls hit the host's secondary rate limits. Never edit or submit another person's pending draft review.
- A finding whose anchor fails moves to the body with its file:line. It is never dropped.

## 8. Re-review rounds

- For each prior finding on the new head: fixed, partly fixed (name the case that still fails), still open, accepted (with the reason), ours was wrong, or obsolete (code gone). Keep its number.
- "Fixed in <commit>" is a claim. Read the commit and re-run the original scenario against it.
- Read the whole delta for defects the fixes introduced. A fix for one case often moves the gap to its neighbour: a skip added for locked records needs a matching step when they are unlocked.
- If our own suggestion caused the new gap, say so.
- Resolve a thread only after its fix is verified, and only with the user's go-ahead. Leave partly fixed and agreed-but-open threads open.
- Read the prior review's Follow-ups block. Report each one: done (with the commit or PR), still open, or dropped (with the reason). A Follow-up is never silently forgotten.
- Review only code changed since the last reviewed SHA, plus all code written in response to a comment (full check).
- Never repeat a finding of ours that the author rebutted with a reason. Structure findings: accept the stated reason.
- Invariant findings: check the rebuttal's premise. If it is false, reply once with the evidence. After that, leave it to the humans.

## 9. Learning loop

- Record each posted finding: check id, label, anchor, outcome (fixed in the PR, rebutted with reason, ignored).
- Later, record whether a fix commit touched the anchored lines within 180 days (SZZ-style). A shorter window misses defects that surface late.
- Score each check by correctness, not compliance. A finding counts as false when it was wrong (rebuttal holds on re-check, or a grader rules it false). A correct finding the author ignored, followed by a later fix on that line, counts as correct.
- Effective false-positive rate of 10% or more, over at least 20 graded findings (ungraded ones don't count): the check goes on probation. Its findings go to the body only and must show hard evidence ([Tricorder](https://www.cs.umd.edu/class/spring2019/cmsc414/papers/tricorder-building-a-program-analysis-ecosystem.pdf)). Probation means a human looks at the check; it never switches the check off. At n = 20 the rate is only known to about ±20 points.
- Floor classes never go on probation.
- Scores and suppressions live in the overlay as data ([overlay-contract.md](overlay-contract.md)), not in code.
