#!/usr/bin/env python3
"""Split a hunk ledger into risk-ordered shards for sub-agents.
Usage: ledger_shards.py <ledger.json> [--max-shards 12] [--max-hunks 60] [--max-lines 1500] [--repo <path> --head <sha>]
Output JSON: {"shards":[{"id":"S1","hunks":[ids],"files":[...],"added":N,"risk":N}], "over_budget":[hunk ids], "generated":[hunk ids]}
Risk = shared-shape and domain signals in the path/header, plus fan-in (files importing it) when --repo/--head are given. Never diff size."""
import json, re, subprocess, sys, os

a = sys.argv[1:]
opt = lambda k, d: type(d)(a[a.index(k) + 1]) if k in a else d
ledger = json.load(open(a[0]))
max_shards, max_hunks, max_lines = opt('--max-shards', 12), opt('--max-hunks', 60), opt('--max-lines', 1500)
repo, head = opt('--repo', ''), opt('--head', '')

SIGNALS = [
    (r'validat|schema|model|migration|\.gql|graphql|types?/|interface|contract|dto', 5),
    (r'auth|permission|access|tenant|org|role|guard|middleware|token|session', 5),
    (r'payment|payable|invoice|amount|price|tax|money|math|ledger|wallet|budget|billing', 5),
    (r'transaction|after_commit|listener|consumer|queue|sqs|kafka|clickhouse|elastic|sync|webhook|event', 4),
    (r'service|controller|route|resolver|reducer|slice|api/|hook|store|baseapi|apiclient', 3),
    (r'util|helper|common|shared|lib/|components/ui', 3),
    (r'script|singlerun|command|ace', 3),
    (r'vite\.config|webpack|tsconfig|package\.json|\.env\.example', 3),
    (r'test|spec|e2e|__mocks__|fixture|\.md$|\.snap$', -2),
]
def fan_in(path):
    if not (repo and head):
        return 0
    stem = os.path.splitext(os.path.basename(path))[0]
    if stem in ('index', 'utils', 'types', 'constants') or len(stem) < 4:
        return 0
    try:
        out = subprocess.run(['git', '-C', repo, 'grep', '-l', '-F', stem, head, '--'],
                             capture_output=True, text=True, timeout=20).stdout
        return max(0, len(out.splitlines()) - 1)
    except Exception:
        return 0

files = {}
for h in ledger['hunks']:
    files.setdefault(h['file'], []).append(h)
gen = [h['id'] for h in ledger['hunks'] if h.get('generated')]
scored = []
for f, hs in files.items():
    if all(x.get('generated') for x in hs):
        continue
    text = (f + ' ' + ' '.join(x.get('header', '') for x in hs)).lower()
    risk = sum(w for pat, w in SIGNALS if re.search(pat, text))
    fi = fan_in(f) if len(files) <= 400 else 0
    risk += min(10, fi // 3)
    scored.append((risk, f, [x for x in hs if not x.get('generated')]))
scored.sort(key=lambda t: (-t[0], t[1]))

shards, cur = [], None
def new():
    return {"id": f"S{len(shards)+1}", "hunks": [], "files": [], "added": 0, "risk": 0}
for risk, f, hs in scored:
    for h in hs:
        if cur is None or len(cur['hunks']) >= max_hunks or (cur['added'] + h['added'] > max_lines and cur['hunks']):
            cur = new(); shards.append(cur)
        cur['hunks'].append(h['id']); cur['added'] += h['added']; cur['risk'] = max(cur['risk'], risk)
        if f not in cur['files']:
            cur['files'].append(f)
kept, over = shards[:max_shards], [hid for s in shards[max_shards:] for hid in s['hunks']]
json.dump({"shards": kept, "over_budget": over, "generated": gen,
           "total_hunks": ledger['hunk_count'], "shards_needed": len(shards)}, sys.stdout)
print()
