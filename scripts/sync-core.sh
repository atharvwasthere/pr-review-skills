#!/usr/bin/env bash
# Copies core/ into each skill's references/core/ (skills can't import) and records a hash.
# --check: exit 1 if any skill's copy differs from core/ (use in CI).
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
hash_core() { (cd "$root/core" && find . -type f -name '*.md' | LC_ALL=C sort | xargs shasum -a 256) | shasum -a 256 | cut -d' ' -f1; }
want="$(hash_core)"
status=0
for skill in "$root"/skills/*/; do
  dest="$skill/references/core"
  if [[ "${1:-}" == "--check" ]]; then
    got="$(cat "$dest/core.sha256" 2>/dev/null || true)"
    if [[ "$got" != "$want" ]] || ! diff -rq --exclude=core.sha256 "$root/core" "$dest" >/dev/null 2>&1; then
      echo "stale core copy: $dest"; status=1
    fi
  else
    rm -rf "$dest" && mkdir -p "$dest"
    cp "$root"/core/*.md "$dest"/
    mkdir -p "$skill/scripts" && cp "$root"/scripts/{hunk_ledger.py,ledger_shards.py,ledger_check.py,find_overlay.sh} "$skill/scripts/"
    echo "$want" > "$dest/core.sha256"
    echo "synced $dest"
  fi
done
exit $status
