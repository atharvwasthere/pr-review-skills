#!/usr/bin/env python3
"""List every changed hunk of a PR diff as a ledger the review must fill.
Usage: hunk_ledger.py <diff-file>            (or: git diff base..head | hunk_ledger.py -)
Output: JSON {"hunks":[{"id","file","new_start","new_lines","old_start","old_lines","added","removed","header"}], "files":N, "hunk_count":N}
Generated/lock files are listed too (marked generated: true) so nothing is silently dropped."""
import json, re, sys

GENERATED = re.compile(r'(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|\.snap$|\.min\.js$|(^|/)dist/|(^|/)build/|\.map$)')
if len(sys.argv) > 1 and sys.argv[1] in ('-h', '--help'):
    sys.exit(print(__doc__))
src = sys.stdin if len(sys.argv) < 2 or sys.argv[1] == '-' else open(sys.argv[1], errors='replace')
hunks, file, files, cur, old = [], None, set(), None, None
for line in src:
    if line.startswith('diff --git '):
        file = None; cur = None
    elif line.startswith('--- '):
        p = line[4:].strip()
        old = None if p == '/dev/null' else re.sub(r'^a/', '', p)
    elif line.startswith('+++ '):
        p = line[4:].strip()
        file = old if p == '/dev/null' else re.sub(r'^b/', '', p)  # deleted file keeps its old path
    elif line.startswith('@@') and file:
        m = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(.*)', line)
        if not m:
            continue
        os_, ol, ns, nl, hdr = m.groups()
        files.add(file)
        cur = {"id": f"H{len(hunks)+1}", "file": file, "new_start": int(ns), "new_lines": int(nl or 1),
               "old_start": int(os_), "old_lines": int(ol or 1), "added": 0, "removed": 0,
               "header": hdr.strip()[:80], "generated": bool(GENERATED.search(file))}
        hunks.append(cur)
    elif cur is not None:
        if line.startswith('+') and not line.startswith('+++'):
            cur["added"] += 1
        elif line.startswith('-') and not line.startswith('---'):
            cur["removed"] += 1
json.dump({"files": len(files), "hunk_count": len(hunks), "hunks": hunks}, sys.stdout, indent=None)
print()
