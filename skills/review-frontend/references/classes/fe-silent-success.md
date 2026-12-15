---
id: fe-silent-success
title: Silent success - the UI reports success that did not happen
floor: true
severity_default: Bug
signals:
  - 'catch\s*(\([^)]*\))?\s*\{\s*\}'
  - '\.catch\(\s*\(\)\s*=>'
  - 'toast\.success|showSuccess|notifySuccess'
  - '(onClose|handleClose|closeDialog|navigate)\('
  - '\.then\(\s*\(\)\s*=>\s*true'
  - 'finally\s*\{'
  - 'Promise\.allSettled'
---

## Mechanism
A success signal must be caused by a confirmed success. Common ways it is not:
- A catch swallows the error and execution continues to the toast, close, or navigate.
- A hook catches internally and returns `undefined`. The caller awaits it and closes the dialog as if it worked.
- `.then(() => true, () => false)` whose result nobody checks.
- The toast or close sits in `finally`.
- A batch with partial failures is reported as done (`allSettled` with no check of rejected items).
- An error boundary or suspense fallback that does not catch async errors, so a failure shows as an empty screen that looks like "no data".

The invariant: status shown equals what actually happened.

## Diff signal
- Any success toast, close, navigate, or "saved" state after an await whose error path is swallowed.
- An `await onSubmit()` followed by `onClose()` where `onSubmit` comes from a hook. Read the hook body.
- Empty catch blocks, or catches that only log.

## False-positive trap
- The hook rethrows or returns a result the caller checks. Read the body before flagging.
- Fire-and-forget telemetry or prefetches, where failure is meant to be silent.

## Severity
Bug. This is a floor class: it cannot be disabled and is never put on probation.

## Fix pattern
- Put success effects after the confirmed result, inside the success path.
- Let the hook rethrow (or return an explicit result) so the caller can stay open and show the error.
- For batches, report counts of succeeded and failed items.

## Example
```tsx
// Before: the hook swallows errors, so the dialog closes and says "Saved" on a failed save.
const saveAddress = async (input: AddressInput) => {
  try { await updateAddress(input).unwrap(); } catch (e) { console.error(e); }
};
const handleSave = async () => { await saveAddress(values); toast.success('Saved'); onClose(); };

// After
const saveAddress = (input: AddressInput) => updateAddress(input).unwrap();
const handleSave = async () => {
  try {
    await saveAddress(values);
    toast.success('Saved');
    onClose();
  } catch (error) {
    showError(error);
  }
};
```
