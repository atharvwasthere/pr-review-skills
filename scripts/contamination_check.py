#!/usr/bin/env python3
"""Flag skill text that names files or identifiers from eval cases (overfitting guard).
Usage: contamination_check.py <cases.jsonl>... [--skills <dir>]   Exit 1 if any public file hits."""
import json, os, re, sys

args = [a for a in sys.argv[1:] if not a.startswith('--')]
root = sys.argv[sys.argv.index('--skills') + 1] if '--skills' in sys.argv else os.path.join(os.path.dirname(__file__), '..')
args = [a for a in args if a != root]
stop = {'index', 'utils', 'service', 'controller', 'helpers', 'constants', 'model', 'types', 'test', 'const', 'return', 'await', 'async', 'function', 'default', 'import', 'export', 'number', 'string', 'length', 'value', 'values', 'amount', 'quantity', 'project', 'project_id', 'org_id', 'status', 'items', 'data', 'query', 'params', 'options', 'result', 'response', 'request', 'error', 'null', 'undefined', 'true', 'false'}
tokens = {}
for path in args:
    for line in open(path):
        c = json.loads(line)
        cid = c.get('id', '?')
        for h in c.get('faulty_hunks', []):
            base = os.path.splitext(os.path.basename(h.get('file', '')))[0]
            if len(base) > 6 and base.lower() not in stop:
                tokens.setdefault(base, set()).add(cid)
            for t in re.findall(r'[A-Za-z_][A-Za-z0-9_]{7,}', h.get('snippet') or ''):
                if t.lower() not in stop and (re.search(r'[a-z][A-Z]', t) or '_' in t):
                    tokens.setdefault(t, set()).add(cid)
allow = set()
ap = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'contamination-allowlist.txt')
if os.path.exists(ap):
    allow = {l.split('#')[0].strip() for l in open(ap) if l.split('#')[0].strip()}
for a in allow:
    tokens.pop(a, None)
hits = []
for d, _, files in os.walk(root):
    if any(p in d for p in ('/.git', '/_handoff', '/node_modules')):
        continue
    for f in files:
        if not f.endswith(('.md', '.yaml', '.yml', '.sh', '.py')) or f == os.path.basename(__file__):
            continue
        p = os.path.join(d, f)
        text = open(p, errors='ignore').read()
        for t, ids in tokens.items():
            if re.search(r'\b' + re.escape(t) + r'\b', text):
                hits.append((p.replace(root, '.'), t, sorted(ids)))
public = [h for h in hits if '/overlays/' not in h[0]]
for p, t, ids in hits:
    print(f"{'PUBLIC ' if '/overlays/' not in p else 'overlay'} {p}: '{t}' (from {', '.join(ids)})")
print(f"{len(hits)} hits ({len(public)} in public files)")
sys.exit(1 if public else 0)
