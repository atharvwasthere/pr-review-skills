---
id: be-export-visibility
title: Export or report ignores a visibility setting
floor: false
severity_default: Should fix
signals:
  - "a money or personal field in a PDF, sheet or email template"
  - "a field rendered twice, one copy behind a setting"
  - "a template that receives its config for some report types only"
  - "the same list ordered differently on screen and in the export"
---

# Export or report ignores a visibility setting

## Mechanism
Exports are often built by a different path from the screen, so a rule that the screen applies is missed.
- A hidden field (price, phone number) is shown because the template checks "can open this record" instead of "may see prices".
- A field appears twice and only one copy respects the setting.
- One report type never receives the display config, so it falls back to defaults.
- The list is sorted one way on screen and by insertion in the file, so line numbers disagree.

## Diff signal
- New template output for money or personal data.
- A generator called for several report types, with the config passed in only some calls.
- A new export query without the shared sort.

## False-positive trap
- The document is meant for someone who always sees the amounts, such as an invoice to its payer.
- The order differs on purpose and says so.

## Severity
Bug when it shows data the setting should hide. Otherwise Should fix, or `nit:` for layout.

## Fix pattern
Gate on the visibility rule itself, in the function that builds the rows, so every output inherits it. Share one sort.

## Example
```js
// before: anyone who can open the order sees its total
const cells = canOpenOrder ? [order.title, order.total] : [];

// after
const cells = canSeePrices ? [order.title, order.total] : [order.title];
```
