---
id: comments-say-why
specializes: structure
applies_to: ["src/**"]
source: "invented example"
---

# Comments say why, not what

## Mechanism
A comment that repeats the code goes stale and misleads. A comment that gives a hidden reason is worth keeping, but it is also a claim: check it against the code.

## Diff signal
Comments that restate the next line, section banners, undated TODOs.

## False-positive trap
A stated constraint or workaround. Untouched lines.

## Severity
`nit:`, batched. If the stated reason is false, report the bug, not the comment.

## Fix pattern
Delete it, or rewrite it as the one-line reason.

## Example
```ts
// Get the book            <- drop
const book = useBook(id);
// The till app sends 0 for "unknown"   <- keep
const price = raw === 0 ? null : raw;
```
