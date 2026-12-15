#!/usr/bin/env python3
"""Scripted minimum triggers per hunk (the model may add more, never fewer).
Usage: hunk_triggers.py <diff> <ledger.json>  -> JSON {hunk_id: [Q..]}"""
import json, re, sys
TEST = re.compile(r'(^|/)(test|tests|__tests__|e2e)/|\.(test|spec)\.[jt]sx?$')
Q3 = re.compile(r'\b(add|minus|multiply|divide|subtract|sum|toNumber|toFixed)\s*\(|Math\.(round|floor|ceil)|\$(sum|group|multiply|divide|add|subtract|round)\b|[\w)\]]\s[*/]\s[\w(]')
Q1 = re.compile(r'\?\?|\|\||\?\s*[^:?]+\s:\s|\{[^}]*\w\s*=\s*[^=}][^}]*\}\s*=|\(\s*\w+\s*=\s*[^=]|=\s*opts\b')
diff, ledger = sys.argv[1], json.load(open(sys.argv[2]))
by = {(h['file'], h['new_start']): h['id'] for h in ledger['hunks']}
out, file, cur, old = {}, None, None, None
for line in open(diff, errors='replace'):
    if line.startswith('diff --git '): file = cur = None
    elif line.startswith('--- '): p = line[4:].strip(); old = None if p == '/dev/null' else re.sub(r'^a/', '', p)
    elif line.startswith('+++ '): p = line[4:].strip(); file = old if p == '/dev/null' else re.sub(r'^b/', '', p)
    elif line.startswith('@@') and file:
        m = re.match(r'@@ -\d+(?:,\d+)? \+(\d+)', line); cur = by.get((file, int(m.group(1)))) if m else None
        if cur and TEST.search(file): out.setdefault(cur, set()).add('Q7')
    elif cur and line.startswith('+') and not line.startswith('+++'):
        t = line[1:]
        if t.strip().startswith(('//', '*', '/*')): continue
        if Q3.search(t): out.setdefault(cur, set()).add('Q3')
        if Q1.search(t): out.setdefault(cur, set()).add('Q1')
json.dump({k: sorted(v) for k, v in out.items()}, sys.stdout)
