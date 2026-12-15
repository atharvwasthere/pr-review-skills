---
id: fe-real-data-shape
title: UI built for demo data, not real data shape
floor: false
severity_default: Should fix
signals:
  - '\btruncate\b'
  - 'whitespace-nowrap'
  - 'overflow-hidden'
  - 'w-\[\d+px\]'
  - '\.map\(\s*\(\s*\w+'
  - '\.slice\(\s*0\s*,'
  - 'toLowerCase\(\)\.includes\('
---

## Mechanism
Screens are built and tested with short ASCII names and a handful of rows. Production has:
- long names, and names in non-Latin scripts that wrap and measure differently;
- thousands of rows in a list or dropdown;
- near-duplicate names that differ only by a space, a plural or a suffix;
- empty values and very large numbers.

Failures: text clipped with no way to read it, broken layout, unvirtualised lists that freeze the tab,
search that misses matches (case, extra spaces, Unicode forms), dropdowns where two items look identical,
number columns that overflow, and empty values misread as zero.

## Diff signal
- Fixed widths, `truncate` or `nowrap` on user-entered text with no tooltip or title.
- A list or dropdown that renders every row with `.map` from an unbounded source.
- Client-side search with a plain `includes` and no normalisation.
- An option label built from the name alone when names can repeat.

## False-positive trap
- Bounded data: enums, fixed option sets, small lookup tables.
- Lists the server already pages to a small size.

## Severity
Should fix. Bug when a near-duplicate label makes users pick the wrong record for a write.

## Fix pattern
- Truncate with a tooltip or `title`, and let long text wrap where layout allows.
- Virtualise or page long lists.
- Normalise search input and data (trim, collapse spaces, case-fold, Unicode normalise).
- Add a disambiguating field (code, unit, parent) to labels of repeatable names.

## Example
```tsx
// Before: two "Printer paper A4" items in different pack sizes look identical.
options={items.map((i) => ({ value: i.id, label: i.name }))}

// After
options={items.map((i) => ({ value: i.id, label: `${i.name} (${i.unit})` }))}
```
