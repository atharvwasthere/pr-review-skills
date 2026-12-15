---
id: be-tests-cannot-fail
title: Tests that cannot fail or never run
floor: false
severity_default: Should fix
signals:
  - "new test file under test/ or spec/"
  - "expect or assert on a promise without await or return"
  - "\\.only\\(|\\.skip\\(|this\\.skip\\(\\)"
  - "cleanup or restore at the end of an it() body"
  - "assertion compares the API response with the value the test just sent"
---

# Tests that cannot fail or never run

## Mechanism
A test that cannot go red gives false proof, and it hides every other class in this list.

- A promise assertion without `await` or `return` resolves after mocha has already passed the test.
- A mock asserts its own return value, so the code under test never decides the outcome.
- The assertion compares the response to the request the test sent, which any echo would satisfy.
- `.only` silences the suite; `.skip` or "skip if the seed is missing" passes on a broken setup.
- A new test file that the runner never loads (not in the index file that imports suites, not matched by the script's glob) never runs in CI.
- Cleanup at the end of an `it` body is skipped when an assertion fails, so one red test poisons the next.
- Hard-coded ids and wall-clock time make the test pass only on one machine or one day.

Claims vs proof: if the PR says "tested three scenarios", find the three tests. A bug fix needs a test that fails on the old code.

Invariant: a passing suite means the behaviour holds.

## Diff signal
- `expect(promise).to.eventually...` or `assert.rejects(...)` with no `await` or `return`.
- `sinon.stub(x).returns(v)` followed by an assertion that the result equals `v`.
- `.only(`, `.skip(`, or `if (!seed) this.skip()`.
- A new test file: grep the runner's index file and the test script globs for it.
- Restore or delete calls at the bottom of an `it` instead of in `afterEach` or `after`.

## False-positive trap
- The file is picked up by a glob in the test script or CI config. Show the glob before flagging.
- A conditional skip that guards an environment-only dependency and is documented, while CI provides that dependency.
- Echo assertions are fine when the behaviour under test is persistence and the test reads back from the store, not from the response.

## Severity
Should fix by default. Bug when the PR is a fix whose only proof is a test that cannot fail, or when a new suite never runs.

## Fix pattern
Await or return every async assertion. Assert on what the code computed, read back from the store. Move cleanup to hooks. Register the suite and show it in the CI run. For a fix, state that the new test fails on the base branch and passes on the head.

## Example
```js
// before: passes even if approve() rejects; the assertion settles after the test ends
it('rejects approval over budget', () => {
  expect(approve(orderId, 1e9)).to.be.rejectedWith('over budget');
});

// after
it('rejects approval over budget', async () => {
  await expect(approve(orderId, 1e9)).to.be.rejectedWith('over budget');
  const order = await Order.findById(orderId).lean();
  expect(order.status).to.equal('PENDING');
});
```
