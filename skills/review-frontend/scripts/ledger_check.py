#!/usr/bin/env python3
"""Fail a review that leaves any ledger hunk without a status (no silent skips).
Usage: ledger_check.py <ledger.json> <review.json>
review.json must have "ledger": [{"hunk": "H12", "status": "checked"|"not_checked", "reason": "..."}]
Prints coverage stats; exit 1 on any missing hunk, unknown status or not_checked without an allowed reason."""
import json, sys
ALLOWED = {'budget', 'generated', 'binary', 'deleted file'}
ledger, review = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
want = {h['id'] for h in ledger['hunks']}
got, errors = {}, []
for e in review.get('ledger', []):
    hid, st = e.get('hunk'), e.get('status')
    if hid in got:
        errors.append(f"{hid}: listed twice")
    got[hid] = e
    if st not in ('checked', 'not_checked'):
        errors.append(f"{hid}: status '{st}'")
    if st == 'not_checked' and (e.get('reason') or '').split(':')[0].strip() not in ALLOWED:
        errors.append(f"{hid}: not_checked without an allowed reason ('{e.get('reason')}')")
missing, extra = sorted(want - got.keys(), key=lambda x: int(x[1:])), sorted(got.keys() - want)
if missing:
    errors.append(f"{len(missing)} hunks with no status: {', '.join(missing[:15])}{' ...' if len(missing) > 15 else ''}")
if extra:
    errors.append(f"unknown hunk ids: {', '.join(extra[:10])}")
checked = sum(1 for e in got.values() if e.get('status') == 'checked')
print(json.dumps({"total": len(want), "checked": checked, "not_checked": len(got) - checked, "missing": len(missing), "errors": len(errors)}))
for e in errors:
    print("ERROR", e)
sys.exit(1 if errors else 0)
