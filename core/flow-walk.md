# Flow walk

Trace real user sequences through the changed code, step by step, carrying state across files. Defects that span a hook, an effect, a service and the next screen show up only here.

## When

- Runs on any PR that changes behaviour, including hotfixes.
- Skipped for docs-only PRs and pure renames. Merge/sync PRs get it like any other PR.

## Steps

### 1. Pick 1 to 3 sequences
- The main path the PR exists for.
- The riskiest variant: switching entity, editing an existing record, retry, back navigation, a second actor.
- For a fix: the reported failure, plus one nearby case the fix must not block (an input that worked before the fix).

### 2. Pick inputs from real data shapes
Toy values hide the defects. Use:
- empty, one and very large lists; zero, negative and very large amounts; many decimals;
- long names, non-Latin scripts, near-duplicate names (`Glue`, `glue `, `Glue 50ml`);
- legacy records that lack a newer field; records in every status, including the terminal-negative ones (rejected, cancelled, reversed);
- the client versions and timezones the overlay's runtime facts list.

### 3. Walk
For each step, write one row: actor action → code entry (`file:line`) → state read → state written → what the user or consumer sees next.

Cross every boundary on the way: component → hook → effect → request → service → database → sink → next screen, next job, other client.

### 4. Ask at every step
- Which value is read here, and who last wrote it? Is it still current after an await, a refetch or an entity switch?
- What does the base branch do at this step? If the behaviour differs, is the difference stated in the PR? Undeclared differences are candidates.
- What if this step fails? Does the status shown (toast, closed dialog, `COMPLETED`, HTTP 200) match what happened? See silent success in [invariants.md](invariants.md).
- What if it runs twice, or two actors do it at once? Apply the concurrency gate in [invariants.md](invariants.md).
- What if it stops halfway? What state is left behind?

### 5. Follow the output past the PR
The next screen, the export, the report, the mobile client, the analytics row, the invoice, the email. A wrong value that nobody downstream reads is lower severity than one that reaches money or a customer.

### 6. Turn divergence into a candidate
Where traced state differs from the intended state, write a candidate. The walk is its scenario. Record the step where state diverged and the `file:line` of both the write and the read.

## Worked example (invented)

PR: "Invoice editor: prefill the discount from the customer's terms, and let the user override it." The diff adds an effect that seeds the discount field.

```tsx
// InvoiceEditor.tsx (changed lines 52-60)
const { data: terms } = useCustomerTerms(customerId);   // { discountPct: 20 } for Acme
const [discountPct, setDiscountPct] = useState<number>();

useEffect(() => {
  if (discountPct === undefined && terms) setDiscountPct(terms.discountPct);
}, [terms]);

const total = minus(subtotal, percentOf(subtotal, discountPct ?? 0));
```

Sequence: the user starts an invoice for one customer, then switches to another.

| Step | Action | Read | Written | User sees |
|---|---|---|---|---|
| 1 | Pick customer "Acme" (20% terms) | `terms(Acme)` | `discountPct = 20` | discount 20% |
| 2 | Switch customer to "Birch" (0% terms) | `discountPct` is defined, effect skips | nothing | discount still 20% |
| 3 | Add lines worth 1,000.00 | `discountPct = 20` | `total = 800.00` | total 800.00 |
| 4 | Save and send | `total` | invoice 800.00 | toast "Sent" |
| 5 | Payment reconciliation | Birch pays 800.00 | invoice marked paid | 200.00 never billed |

Base branch: no prefill; discount always typed by hand. The difference at step 2 is not declared in the PR.

Premise check: the "only if undefined" guard exists so a refetch does not overwrite a discount the user typed. That premise is true, so "derive it, drop the state" is the wrong fix. The defect is that the guard keys on "has a value" instead of "which customer the value came from".

Rendered finding:

> **Bug** — the discount is never re-seeded when the customer changes (`InvoiceEditor.tsx:57`).
> Start an invoice for Acme (20%), switch to Birch (0%) and add 1,000.00 of lines: it sends 800.00. Breaks: an invoice uses the selected customer's terms.
> Fix: seed once per customer, so refetches still keep the user's override.
> ```tsx
> const seededFor = useRef<string>();
> useEffect(() => {
>   if (!terms || seededFor.current === customerId) return;
>   seededFor.current = customerId;
>   setDiscountPct(terms.discountPct);
> }, [terms, customerId]);
> ```
> Also gate Send on `terms` having loaded: `discountPct ?? 0` sends a full-price invoice if the user is fast.

Why the walk found it: the diff alone shows a reasonable seed effect. The defect appears only at step 2, where a value written for one entity is read for another, and becomes money at step 5.

## Output of the pass

For each candidate: the sequence, the step where state diverged, the `file:line` of the write and the read, and the downstream step where it causes harm. Then send it to [evidence-gate.md](evidence-gate.md).
