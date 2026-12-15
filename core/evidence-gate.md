# Evidence gate

The precision step. Every candidate from generation passes through it before it can be posted.

Headline rule: **no finding without a failure scenario, and no concession on an invariant.**

## Finding schema

Fill every field. A field you cannot fill is a gate result, not a blank.

| Field | Content |
|---|---|
| claim | One sentence: what is wrong. |
| anchor | `file:line` on a changed line at the pinned head. For an omission: the new gate or guard line that has the gap ([omissions.md](omissions.md)). |
| scenario | Concrete inputs, actors and sequence that lead to a wrong outcome. Use numbers when you can. |
| invariant | What it breaks: tenant isolation, no double charge, status matches reality, one source of truth, released clients keep working, money is exact. Or `structure` (naming, layering, abstraction, file shape). |
| kind | `defect` or `trade-off`. |
| reachability | Can a real user, job or client reach it? Did this PR introduce it or make it reachable? |
| premise | The strongest reason the author's choice is right, plus any rationale comment on the code. Result: true, false or uncheckable. |
| fix | The smallest change that closes the scenario, checked against every consumer of what it changes. |
| evidence | A quoted line, a test result, command output or a query result. If you have none: the exact query or command that would settle it. |
| label | **Bug**, **Should fix**, **Question**, **Follow-up** or `nit:` (rule 9). |

## Gate rules, in order

### 1. Anchor
- On a changed line: keep. A rewritten statement counts as changed in full, so a gap it carried over (a missing tenant key in a query the PR rewrote) is in scope.
- On an unchanged line that this PR made reachable or worse: anchor on the changed line that did it.
- An omission: anchor on the new gate line and name the sibling path.
- Otherwise: move to the body marked "pre-existing", or drop.
- Reason: most noise from automated reviewers lands on unmodified lines ([AutoCommenter](https://arxiv.org/html/2405.13565v1): 80%).

### 2. Scenario
- No concrete trigger: drop.
- "Could be a problem", "might break", "consider edge cases" are not scenarios.
- If the trigger depends on code or data you cannot see, it can still be a **Question**, but only when you can name all three: the value or path that would trigger it, the wrong result, and the one lookup that settles it. Otherwise drop it. "This field might be undefined" with no sign that it can be is dropped.

### 3. Reachability
- No real user, job or client can reach it: drop.
- It predates the PR and the PR does not touch its path: body, marked "pre-existing".
- A race finding must pass the concurrency gate in [invariants.md](invariants.md).
- State the interleaving step by step, and name what could serialise it (transaction, unique index, conditional update, lock). If the window is one database round trip and needs two people on the same record, it is at most a **Follow-up**, unless the damage is permanent and silent.
- Ask whether the damage heals. A wrong value that the next ordinary action corrects ranks below one that stays.

### 4. Premise check
- Write the strongest reason the author's choice is right.
- A rationale comment in the code ("caller already checked the tenant", "this queue delivers exactly once") is a claim, not a shield. Check it against the code it describes: schema defaults, the real callers, the installed library's behaviour.
- Premise false: assert the defect and quote what disproves it.
- Premise true: drop the finding.
- Premise uncheckable here: label it **Question** and include the check that would settle it.

### 5. Kind
- `defect`: the code gives a wrong result under the scenario.
- `trade-off`: both choices work and their costs differ. Never blocking. Label **Should fix**, mark it "(trade-off)", end with "Your call."
- An invariant finding is a defect or a Question, never a trade-off. The humane rules (accept stated reasons, hotfix scope, trade-offs never block) apply to structure findings. They never soften an invariant finding ([invariants.md](invariants.md)).

### 6. Evidence
- Usage claims need evidence: "dead", "unused", "no callers", "nobody hits this", "hot path", "always set", "never null". Acceptable evidence is a search over every import form (re-exports, barrels, dynamic access, configs, tests, build output) or production data: request counts by client and version, logs, read-only counts.
- If you have access, run the query yourself and quote the result.
- If you do not, the finding becomes a **Question** that carries the exact query or command. Never drop a finding for lack of access. Never ask the author to go fetch production data without giving the query.
- A check with a high historical rebuttal rate (overlay scores) shows its proof in the comment itself: the zero-result search, the rule text, the count.

- A claim that rests on law, tax or regulation is checked against a current primary or well-sourced page before posting, and the source is kept with the finding. Code and memory are not evidence for what the law says. If sources disagree, it is a **Question**.
- A claim that rests on a third-party API's behaviour is a **Question** naming the one call or stored value that settles it.
- Missing or weak tests are at most a **Follow-up**, and only when the finding names the behaviour to pin (input, then expected outcome). Never ask for a test that restates a constant ("assert the timeout is 6 hours"). If the code is wrong, the code is the finding.

### 7. Cost claims
- A latency or throughput claim, the author's or ours, needs a measurement: an explain plan, a benchmark with a baseline, a production percentile. Without one it is a **Question** that names the measurement. Magnitude claims go to a measurement step, not into review prose.
- Structural cost stays a normal finding and needs no measurement: stage order, unbounded loads, N+1 queries, a hard limit that will be hit ([downstream.md](downstream.md), numeric limits).

### 8. Fix check
- The suggested fix must not break another consumer. List them: callers, released clients, sinks, tests.
- Tightening a type, making a field required, adding a validator rule, renaming: check [downstream.md](downstream.md) first. Reviewer suggestions of exactly this kind have introduced production defects.
- If the fix carries its own risk, say so in the comment.

### 9. Label

| Label | When | Blocks merge |
|---|---|---|
| **Bug** | Defect, concrete trigger, reachable, wrong result for data, money, users or security. | yes |
| **Should fix** | Defect with smaller impact, or a structural problem with a concrete cost. With "(trade-off)": a trade-off. | defect: expected before merge unless the author gives a reason; trade-off: no |
| **Question** | Premise or evidence missing. Carries the query, or the one fact needed, and the risk if the answer is bad. | no |
| **Follow-up** | A real issue (same evidence bar as a defect) that does not need to block this merge: pre-existing code the PR touches, a deploy-order or later-release step, a hotfix's non-urgent item, a cleanup with a concrete cost. Names the trigger that makes it matter and an owner. Tracked in the body's Follow-ups block. Never used for a floor-class defect the PR introduces. | no |
| `nit:` | Style, naming, typos that no linter covers. Batched. | no |

## Uncapped Bug rule

A **Bug** with a concrete trigger is never capped, never needs to recur across generation passes, and never moves to the body for budget reasons. Hotfix mode does not demote it.

## Special inputs

- Code written in response to a review comment (human or bot) gets the full check and counts as higher risk. "Never re-litigate" covers only our own findings that the author rebutted.
- A file the PR claims to revert must show zero diff against the merge-base.
- Comments already on the PR from bots or AI-drafted reviews are unverified claims. Do not repeat them. If you agree, confirm with your own evidence.
- House style rules apply to new code only. A touched legacy line is not a violation.
- A claim in the PR description ("tested three scenarios", "no behaviour change") is checked like a code claim (process step 1.6).

## Never post

- Praise.
- Findings on unchanged code that this PR does not make reachable.
- Rules a linter enforces, when the linter ran.
- Duplicates of an open thread.
- "Missing design doc" on a fix.
- Requests for code that serves a future need nobody stated ([Yagni](https://martinfowler.com/bliki/Yagni.html)).

## Sources

- False positives are the main class of "not useful" comments; functional defects and corner cases are rated useful ([Bosu et al.](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/bosu2015useful.pdf)).
- "Technical facts and data overrule opinions" ([Google, the standard of code review](https://google.github.io/eng-practices/review/reviewer/standard.html)).
- Effective false positive: a report the developer chooses not to act on; keep it under 10% ([Tricorder](https://www.cs.umd.edu/class/spring2019/cmsc414/papers/tricorder-building-a-program-analysis-ecosystem.pdf)).
