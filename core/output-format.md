# Output format

Plain words, no emoji, no coloured severity markers, no praise, no assurance words ("safe", "verified", "robust") without the evidence that earns them.

## Labels

Exactly five, written as shown. Meaning and blocking rules are in [evidence-gate.md](evidence-gate.md), rule 9.

- **Bug**
- **Should fix** (a trade-off is written **Should fix** (trade-off))
- **Question**
- **Follow-up**: a real issue that doesn't block this merge but must not be lost. It has the same evidence as any finding (claim, anchor, scenario) plus an owner and a trigger for when it matters.
- `nit:`

Severity labels are a convention for triage; no study shows they raise acceptance ([Conventional Comments](https://conventionalcomments.org/); [Google, comments](https://google.github.io/eng-practices/review/reviewer/comments.html)).

## Inline comment

One idea per comment. Order: claim, consequence, fix, trade-off.

```
**<Label>** — <claim> (`path/file.ext:line`).
<Scenario: inputs or sequence → wrong result, with numbers>. Breaks: <invariant>.
Fix: <one line, then a snippet when it helps>
<Optional: trade-off, or the fix's own risk. "Your call." on trade-offs.>
```

Rules:
- Lead with the concrete scenario and the wrong result, not the rule name.
- Include a code snippet when the fix is not obvious from one sentence. Concise comments with a snippet lead to more code changes ([Sun et al.](https://arxiv.org/html/2508.18771v2)).
- Name the existing helper or code to reuse, with its location.
- Several sites with the same defect: one comment, then a `Where:` list of `file:line`.
- A **Question** states the risk if the answer is bad, and carries the query or check that settles it. Never a bare "why?".
- Keep it under about 8 lines plus the snippet.

## Nits

One batched comment, or none.

```
nit: (batched, non-blocking)
- `path/a.ts:14` — `custmer` → `customer`.
- `path/b.ts:90` — unused import `formatDate`.
```

## Review body

```
**Suggested verdict:** Request changes | Comment | Approve

**Before merge**
1. **Bug** — <claim> (`file:line`)
2. **Should fix** — <claim> (`file:line`)

**Follow-ups** (non-blocking, tracked)
- F1 — <claim> (`file:line`). Matters when: <trigger>. Owner: <author unless stated>.

<!-- review-followups: [{"id":"F1","anchor":"file:line","claim":"...","status":"open"}] -->

**Also found, not inline**       (ranked; budget overflow and pre-existing)
- **Should fix** — <claim> (`file:line`)
- **Question** (pre-existing) — <claim> (`file:line`)

**Optional**                      (design budget overflow, one line each)

**Coverage:** <checked> of <total> hunks checked. Not checked: <n> (<reason>: `file` H12–H40, ...). Linter run on: <files, or "not run">.
**Passes run:** <list>.
```

- Verdict: any **Bug** → Request changes. Only **Should fix** or **Question** → Comment. Nothing → Approve. The human decides; this is a suggestion.
- "Before merge" lists Bugs and Should-fix defects. Trade-offs, Questions and nits never appear there.
- Zero findings: the verdict, the Coverage line, and one line if no overlay was loaded. Nothing else. A verdict of Approve with any `not checked: budget` hunk says so in the verdict line: "Approve (partial: N hunks not checked)".
- The Follow-ups block is machine-readable so the next review round and the learning loop can track each item. Follow-ups never appear in "Before merge".
- Over the size line: one sentence saying so, and a split suggestion only if concerns are mixed ([process.md](process.md), step 1.4).

## Hotfix

In hotfix mode everything that is not floor-class or production harm becomes a Follow-up, one line each, with `file:line`. No design, refactor or split items appear anywhere. Coverage is the same as any other PR.

## Re-review

Keep the original numbering. One line per prior finding, then new findings numbered after the last one.

```
**Re-review of <short-sha>**
1. Fixed — <claim> (`file:line`)
2. Still open — <claim> (`file:line`). <What is still wrong, one line.>
3. Accepted — <claim>. Reason: <author's reason>.
4. Obsolete — code removed.
5. **Bug** — <new finding> (`file:line`)
```

## Examples (invented code)

Bug:

> **Bug** — `refundPayment` reads the order outside the transaction and writes an absolute balance (`RefundService.ts:64`).
> Two refunds of 100 on a 500 order run together: both read 500, both write 400. The customer gets 200 back, but the balance shows only 100 refunded. Breaks: balance = total − refunds.
> Fix: increment inside the update instead of reading first.
> ```ts
> await Order.updateOne(
>   { _id: orderId, tenant_id: tenantId, balance: { $gte: amount } },
>   { $inc: { balance: -amount } }, { session });
> ```

Should fix (trade-off):

> **Should fix** (trade-off) — `InvoiceTable.tsx:120` adds a `compact` prop to the shared `DataTable` for one caller (`DataTable` has 31 callers).
> Smaller: pass `className="text-sm"` from `InvoiceTable`; no change to the shared component.
> Trade-off: if more tables will need compact rows soon, the prop is the right home. Your call.

Question:

> **Question** — `OrderStatus` gains `ON_HOLD` (`order.schema.ts:18`). If any released mobile build decodes `status` into a closed enum, its order list fails to load for every tenant with an on-hold order.
> To settle it: `rg -n "enum class OrderStatus|enum OrderStatus" <mobile repos>`, and check for an unknown-value fallback.

nit batch: see "Nits" above.
