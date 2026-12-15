# Omissions pass

Defects in code the PR did not write: the sibling path it forgot, the copy it did not update, the unit it assumed, the library behaviour it guessed. A diff-only reviewer cannot see these. Each step below turns an omission into a finding anchored on a changed line.

## Step 1. Sibling entry points

Trigger: the PR adds or changes a gate, guard, scope, validation, rate limit or side effect on one path.

1. Name the outcome the gate protects: "a session token is issued", "an invoice is finalized", "stock leaves the warehouse", "a tenant's orders are listed".
2. Find every path that produces the same outcome. Search for the write or the mint, not the function name: the token signer, the status write, the model's create and update calls, the event emit. Include other routes, GraphQL resolvers, queue consumers, scripts, admin tools and older API versions.
3. For each path, check whether it passes the new gate or an equivalent one.
4. A path that bypasses the gate is a finding. Anchor it on the new gate line, name the sibling path with `file:line`, and give the scenario through the sibling.

Scope checks compare with the sibling module. If neighbouring reads of the same kind check the tenant **and** the project or team membership, a new read that checks only the tenant is a finding, even though tenant scope passes.

Example (invented):

> **Bug** — the new credit-limit check guards `POST /orders` (`OrderController.ts:88`), but the CSV import (`OrderImportService.ts:41`) and the recurring-order job (`RecurringOrders.ts:73`) still call `Order.create()` with no limit check. A customer at their limit gets new orders every night from the job. Breaks: no order is created over the customer's credit limit.
> Fix: move the check into `OrderService.create()`, the one door all three paths pass.

### 1a. Lookups by current content
A search for "every record that involves X" usually matches on what each record contains **now**. Records that removed X, or hold it only in a saved copy, are missed. When a diff adds such a lookup, list every place X can live (current rows, snapshots, history, pending changes) and check each one is searched. See `be-snapshot-delta`.

### 1b. Sibling copies

Trigger: the PR changes the contract, shape or meaning of a shared function, constant or query.

- Search for near-duplicate copies (about 90% the same) that never import it: the same distinctive literal, the same query shape, the same sequence of calls.
- A copy that keeps the old behaviour after the change is a finding anchored on the changed shared line. List every copy found.
- For a bugfix, a copy that still has the bug means the fix removed a symptom, not the cause ([design-questions.md](design-questions.md), Q3).

## Step 2. Field-shape trace

Trigger: a field is newly used in arithmetic, a comparison, a date calculation, a format call or a lookup key.

1. Name the WRITE site and the READ site, each with `file:line`. The transformer in the middle is not enough: it may have branches that never run on the live path.
2. State the field's unit and shape at the write site: currency minor or major units, percent or fraction, an id or a value, seconds or milliseconds, a calendar day or an instant, a number or a numeric string, null or absent.
3. Check that every writer of the field writes the same unit and shape. If two writers differ, a conversion at the read site corrupts one of them.
4. Check the read site uses the field in that unit.
5. If either end cannot be found, say so in a **Question**. Do not infer the unit from the field name.

Common mismatches:
- An id used as a value: a unit id `2` used as a multiplier.
- Percent vs fraction: `0.18` multiplied as `18`.
- Minor vs major currency units: `1999` cents shown as 1,999.00.
- Calendar day vs instant: a day stored as midnight UTC, formatted in a timezone west of UTC, shows the previous day. A day boundary computed on a UTC server ("today", "this month") is wrong for users ahead of UTC until their offset passes. Use a zone-aware helper with the user's timezone; the overlay's runtime facts give the server and user timezones.
- Numeric strings: helpers that return strings (`'-0.50'`) compare as text with `<` and `>`.
- Null vs absent vs zero: `!value` treats `0` as missing; `??` keeps `0`, `||` drops it.

Example (invented):

> **Bug** — `discount_rate` is a fraction at its writer (`PricingService.ts:120` stores `0.15`) but `InvoiceTotals.ts:58` (changed) applies it as a percent: `percentOf(subtotal, discount_rate)`. A 1,000.00 invoice with a 15% discount bills 998.50 instead of 850.00. Breaks: invoiced total = subtotal minus the agreed discount.

## Step 3. Library source

Trigger: the diff relies on how a library calls back, orders events, handles a default, or treats a return value: plugin hooks, event handlers, lifecycle callbacks, `preventDefault` semantics, focus and pointer handling in UI primitives, retry and timeout options, middleware order.

1. Open the installed package source at the installed version (`node_modules/<pkg>`, the lockfile version), not documentation from memory and not the latest release notes.
2. Find the code path the diff depends on: who calls the callback, with what, and what happens to its return value.
3. Quote the lines in the finding. If the installed behaviour differs from what the PR assumes, it is a defect with the library line as evidence.
4. If the source is not available (compiled native code, a remote service), say what was not checked, and ask a **Question** with the test that would show it.

Example (invented; the library is fictional):

> **Bug** — `InvoiceConsumer.ts:22` (changed) relies on a thrown error to make the queue redeliver the message. In the installed client (`node_modules/@acme/queue-client/lib/worker.js:88`), a rejected handler is logged and the message is acknowledged anyway; only `ctx.nack()` triggers redelivery. A failed invoice sync is dropped with no retry. Breaks: every invoice reaches the ledger.

## Output of the pass

Each finding names the sibling path, copy, writer unit or library line with `file:line`, and is anchored on the changed line that relies on it. Then send it to [evidence-gate.md](evidence-gate.md).
