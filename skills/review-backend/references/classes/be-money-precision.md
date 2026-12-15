---
id: be-money-precision
title: Money and quantity precision
floor: true
severity_default: Bug
signals:
  - "native + - * / on amount, price, rate, qty, quantity, tax, total, balance"
  - "parseFloat|toFixed\\(.*\\)\\s*[<>=]|Number\\(.*amount"
  - "$multiply|$divide|$sum in an aggregation over money fields"
  - "a money_helper result compared with < or > without unwrapping"
  - "a field newly used in arithmetic"
---

# Money and quantity precision

## Mechanism
Binary floating point cannot represent most decimal fractions. Sums drift (`0.1 + 0.2 !== 0.3`), and rounding at display time does not undo drift that was stored or compared.

Two related traps:
- Decimal helpers often return strings to keep precision. Comparing two strings with `<` or `>` compares text: `'-0.5' < '-5'` is false, but `'10' < '9'` is true.
- A field newly used in arithmetic may not hold what its name says. A tax "group" id, a percent stored as 18 vs 0.18, a quantity in a different unit than the rate. Cite the writer of the field and its unit before trusting the math (`references/core/omissions.md`, field-shape trace).

Invariant: totals match to the stored precision; no unit is mixed.

## Diff signal
- `+`, `-`, `*`, `/` on amount, price, rate, quantity, tax or balance fields outside `money_helper`.
- `parseFloat`, `toFixed` followed by a compare, `Number()` on a decimal string.
- `$multiply`, `$divide` or `$sum` in an aggregation over money fields, when the result is stored or compared.
- A `money_helper` result used with `<`, `>` or sorting without converting to a number at the configured precision.
- An epsilon added to a compare of values already rounded to a fixed precision (they differ by zero or by at least one unit; compare with `!==`).

## False-positive trap
- Integer counts, indices, pagination, millisecond timestamps.
- Values stored as integer minor units (cents) and kept integer.
- Pure display formatting that is never stored or compared.
- A regex hit like `cost` inside a URL or a log string.

## Severity
Bug when a stored, compared or billed value is wrong. Should fix when the drift is display-only today but the value flows to a stored total. Floor class.

## Fix pattern
Use `money_helper` for every operation. Convert its result to a number at the configured precision before comparing or storing. For a field newly used in arithmetic, name the writer and its unit in the review.

## Example
```js
// before: money_helper.add returns a string, so the compare is text order
let running = '0';
let lowest = '0';
for (const t of txns) {
  running = money_helper.add(running, t.amount); // '-0.500', then '-5.000'
  if (running < lowest) lowest = running;        // '-5.000' < '-0.500' is false as text
}

// after: unwrap at the configured precision before comparing
let running = '0';
let lowest = 0;
for (const t of txns) {
  running = money_helper.add(running, t.amount);
  const value = money_helper.toNumber(running, AMOUNT_DP);
  if (value < lowest) lowest = value;
}
```
