---
id: fe-money-precision
title: Money and quantity precision, and field shape in arithmetic
floor: true
severity_default: Bug
signals:
  - '(amount|price|qty|quantity|rate|tax|total|discount|balance|cost)\w*\s*[-+*/]\s*\w'
  - '[-+*/]\s*\w*(amount|price|qty|quantity|rate|tax|total|discount|balance|cost)'
  - '\.toFixed\('
  - '\bNumber\('
  - 'parseFloat\('
  - 'Math\.round\('
  - '!\s*\w*(amount|qty|quantity|price|rate)\b'
---

## Mechanism
Binary floating point cannot hold most decimal fractions.
- `0.1 + 0.2 !== 0.3`; sums of prices drift by a cent or more over many lines.
- `toFixed` rounds the binary value, so `1.005.toFixed(2)` is `"1.00"`.
- `Number('')` is `0`; an empty input becomes a real zero.
- `!value` treats `0` the same as missing.
- Some decimal helpers return strings. Comparing those with `<` or `>` compares text, not numbers.

Field shape: a field newly used in arithmetic may not hold what its name suggests.
An id may look like a percentage, an amount may be in minor units, a quantity may be in a base unit.
Name the writer of the field and its unit before trusting the arithmetic.

## Diff signal
- `+ - * /` on amount, price, quantity, rate, tax or total values.
- `.toFixed(`, `Number(`, `parseFloat(` or `Math.round(` on such values.
- `!amount`-style checks.
- A field used in arithmetic for the first time.

## False-positive trap
- Integer counts, indices, pagination.
- Display-only formatting through the shared formatter.
- Values already produced by the project's decimal helper and compared after conversion.

## Severity
Bug. Wrong totals break "the number shown is the number charged".

## Fix pattern
- Use the project's decimal helpers for every money or quantity operation. The overlay names them.
- Convert helper results to numbers at a stated precision before comparing or storing.
- Use explicit null checks instead of truthiness.
- For a field new to arithmetic, cite the writer and its unit in the review.

## Example
```ts
// Before
const total = lines.reduce((sum, l) => sum + l.price * l.qty, 0);
if (!discount) applyDefaultDiscount();

// After (decimal helper names are placeholders for the project's own)
const total = lines.reduce((sum, l) => decimalAdd(sum, decimalMul(l.price, l.qty)), 0);
if (discount === null || discount === undefined) applyDefaultDiscount();
```
