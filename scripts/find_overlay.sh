#!/usr/bin/env bash
# Prints the overlay directory to use, read from the MERGE-BASE so a PR cannot change its own review rules.
# Usage: find_overlay.sh [--overlay <dir>] [--base <branch>]   (run inside the repo under review)
# Output: a temp dir holding .review/ as of the merge-base, or "none".
set -euo pipefail
overlay="" base=""
while [[ $# -gt 0 ]]; do
  case "$1" in --overlay) overlay="$2"; shift 2;; --base) base="$2"; shift 2;; *) shift;; esac
done
if [[ -n "$overlay" ]]; then echo "$overlay"; exit 0; fi
git rev-parse --git-dir >/dev/null 2>&1 || { echo none; exit 0; }
base="${base:-$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null || true)}"
if [[ -z "$base" ]]; then for b in origin/main origin/master main master; do git rev-parse --verify --quiet "$b" >/dev/null && { base="$b"; break; }; done; fi
[[ -z "$base" ]] && { echo none; exit 0; }
mb="$(git merge-base HEAD "$base" 2>/dev/null || true)"
[[ -z "$mb" ]] && { echo none; exit 0; }
git cat-file -e "$mb:.review/overlay.yaml" 2>/dev/null || { echo none; exit 0; }
out="$(mktemp -d)"
git archive "$mb" .review | tar -x -C "$out"
if ! git diff --quiet "$mb" HEAD -- .review 2>/dev/null; then
  echo "note: this PR changes .review/; reviewing with the merge-base version" >&2
fi
echo "$out/.review"
