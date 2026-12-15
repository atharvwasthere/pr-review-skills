# Seeded cases

Eight small invented pull requests: six with one planted defect, two clean. They are a **smoke test**: they show the skill still runs and has not lost an obvious check. They do not measure real-world recall, because the same person wrote the checks and the cases.

1. Give the reviewer `prs/<id>.md` and `prs/<id>.diff`. Never `answers.json`.
2. Score with [core/eval-method.md](../../core/eval-method.md): place, mechanism, consequence.
3. Cases 01 and 03 are close to the examples in `be-snapshot-delta` and `be-stale-marker`, so a catch there shows the class file loaded, not that the reviewer reasoned it out.
4. On the clean cases (see the answers), any **Bug** or **Should fix** is a false alarm.

For a real measurement, trace fix commits in an open-source repo back to the PR that introduced each bug, as the eval method describes.
