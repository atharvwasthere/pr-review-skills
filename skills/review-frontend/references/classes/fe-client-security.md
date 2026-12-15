---
id: fe-client-security
title: XSS, unsafe URLs and secrets in the bundle
floor: true
severity_default: Bug
signals:
  - 'dangerouslySetInnerHTML'
  - '\.innerHTML\s*='
  - 'href=\{'
  - 'window\.open\('
  - 'location\.(href|assign|replace)'
  - 'import\.meta\.env\.\w*(KEY|SECRET|TOKEN|PASSWORD|PRIVATE)'
  - '\beval\(|new Function\('
---

## Mechanism
- HTML from the API or a user rendered with `dangerouslySetInnerHTML` or `innerHTML` runs script.
- React escapes text, but not URLs. `href={value}` with `javascript:` runs script (some versions only warn).
- `window.open(value)` or `location.href = value` from data is an open redirect.
- Every client-exposed environment variable (for example `VITE_*`) is inlined into the public bundle.
  A key or token placed there is public. A house rule that says otherwise is wrong; flag it.

## Diff signal
- Any of the signals above, with a value that comes from the API, the URL, or user input.
- A new client env var whose name suggests a secret.

## False-positive trap
- HTML passed through a sanitiser before rendering. Read the sanitiser call, do not assume it.
- URLs checked against an allowlist of hosts or schemes.
- Public identifiers meant for the browser: analytics write keys, error-reporting DSNs, map keys restricted by referrer.

## Severity
Bug.

## Fix pattern
- Sanitise HTML with the project's sanitiser, or render text.
- Allowlist URL schemes (`https:`, `mailto:`) and hosts before using a data URL.
- Move secrets to the server; call an endpoint that uses them.

## Example
```tsx
// Before
<div dangerouslySetInnerHTML={{ __html: comment.body }} />
<a href={profile.website}>Website</a>

// After
<div dangerouslySetInnerHTML={{ __html: sanitizeHtml(comment.body) }} />
<a href={isSafeHttpUrl(profile.website) ? profile.website : undefined}>Website</a>
```
