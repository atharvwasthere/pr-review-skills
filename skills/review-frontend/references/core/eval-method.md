# Evaluation method

How to measure whether a review skill catches real defects without adding noise. Use it before changing a check, a budget or a gate, and before claiming one configuration beats another.

## 1. Build the positive corpus (escaped defects)

Use SZZ-style tracing from fix commits back to the PR that introduced the defect.

1. Collect fix commits from the repo's history (fix-titled squash commits, commits linked to bug tickets or crash reports).
2. For each fix, blame the lines it changed or removed on the parent commit to find candidate introducing commits.
3. **Token check.** Keep a candidate only if its added lines contain the faulty token or expression. This removes blames that land on reformats, moves and unrelated touches.
4. **Add-only fixes** (a missing guard): blame the neighbouring lines and confirm the introducing PR created the path the guard now protects.
5. **Cross-repo cases**: a defect introduced in one repo and fixed in another (a server field change fixed on the client) is kept, attributed to the introducing repo.
6. Check each kept case by hand: is it a defect (not a spec change), with one clear introducer? Reject bundles of several defects and cases hidden behind a repo-wide reformat.
7. Record per case: introducing PR and head SHA, faulty hunks, fix commit, defect class, a one-line mechanism, and `context_needed`:
   - `diff`: visible in the diff alone;
   - `repo`: needs other code in the same repo;
   - `cross-repo`: needs another repo, a client app or a library's source;
   - `runtime`: needs runtime facts (server timezone, deploy order, shipped client versions).
8. Also record whether a reviewer flagged the defect, and whether a review suggestion introduced it.

Known biases to report: fixes with descriptive messages are easier to adjudicate; plain blame favours changed lines over omissions, so missing-guard cases are under-counted.

## 2. Build the negative corpus

- Merged PRs with no fix commit touching their lines within a fixed window (for example 60 days), sampled across PR types and sizes.
- They are presumed clean, not proven clean. Use them to count false alarms, not to prove precision.
- Date filters start at `00:00:00` of the day, so same-day fixes are not missed.

## 3. Split and freeze

- Split positives and negatives into dev and holdout, stratified by class and `context_needed`. Freeze the split in a file.
- Tune only on dev. Run the holdout once, at the end.
- **Contamination.** If the corpus informed the checklist (killer items or class files written with the cases in view), that corpus cannot certify the checklist. Build a fresh blind holdout from newer or un-adjudicated fixes, assembled by someone who has not seen the skill's design.

## 4. Run

- Run the reviewer at the introducing PR's head SHA, with no repo history after it.
- Leakage controls:
  - Hide fix messages, later commits and later rule files.
  - Pin the overlay and any rules or lesson files to the introducing date ([overlay-contract.md](overlay-contract.md)).
  - Mark cases whose lesson later became a written rule as "rule-informed" and report them separately.
  - Report overlay-on and overlay-off separately.
- Run each configuration on the same cases with the same model. Repeat runs if the reviewer is not deterministic and report the spread.

### Ablate one step at a time
- Freeze the skill, then run step sets that differ by one component (base, base + A, base + A + B) over the same cases. Grade with the stage hidden.
- Cut a component that adds no recall on clean cases, however sensible it sounds. Keep the cost per extra catch next to each number.
- A component's only catch on a case it was designed from does not count.

## 5. Score

### Matching a positive case
A finding matches when both hold:
- location: within ±10 lines of a faulty hunk, or, for omission cases, it names the missing path or guard;
- mechanism: it states the same failure mechanism.

| Score | Meaning |
|---|---|
| 2 | location + mechanism + consequence |
| 1 | right location and right risk family, vague mechanism |
| 0 | miss |

- `recall_strict` = cases scored 2 / cases.
- `recall_lenient` = cases scored 1 or 2 / cases.
- Report recall by `context_needed` and by class.
- Report **inline recall** and **body recall** separately, so a run cannot gain recall by dumping findings into the body.

### Labelling every finding
Each finding is one of: `match`, `valid-unlisted` (a real defect, proven by quoting code), `false`, `nit`.
- `precision_gt` = match / non-nit findings.
- `precision_valid` = (match + valid-unlisted) / non-nit findings. Ground truth is incomplete, so this is the honest precision number.
- `false_alarm_rate` = false **Bug** or **Should fix** findings per negative PR.
- Comments per PR, and the share that are nits.
- Recommending the faulty change in a case where a reviewer's suggestion introduced the defect counts as `false`.

### Graders
- Two graders label independently and blind to the configuration (for example one model grader and one human, with human tie-break).
- Require Cohen's κ ≥ 0.7 on both case scores and finding labels before comparing configurations. Below that, tighten the mechanism wording in the ground truth and re-grade.

## 6. Compare

- Baseline: the reviewer the team uses today, run on the same dev split.
- A change is accepted only if recall rises (strict, overall and in the target `context_needed` stratum) with no meaningful drop in `precision_valid` and no rise in `false_alarm_rate`.
- Pre-register the bar before running.
- Persona or tone changes are measured as a separate arm; they earn their place only through recall or precision, not style ([Zheng et al.](https://arxiv.org/abs/2311.10054)).

## 7. Live measurement

After deployment, the learning loop ([process.md](process.md), step 9) scores each check by correctness: a finding is false when it was wrong, not when it was ignored. Track the effective false-positive rate per check against the 10% bar ([Tricorder](https://www.cs.umd.edu/class/spring2019/cmsc414/papers/tricorder-building-a-program-analysis-ecosystem.pdf)). Resolution at merge time is a better signal than thumbs-up buttons, which developers rarely click ([RovoDev Code Reviewer](https://arxiv.org/html/2601.01129v2)).

## 8. Publishing results

Publish the method, the scorer and synthetic seeded cases. Do not publish a company's internal cases, code or PR references.
