#!/bin/sh
# Fail if the repo contains secrets or anything from your private deny list.
#
# Private patterns (company names, internal hostnames, real CIDRs, repo names)
# go in .leakcheck.local, one extended regex per line. That file is gitignored,
# so the patterns themselves are never published.
set -u
cd "$(dirname "$0")/.." || exit 2
status=0
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  files=$(git ls-files)
else
  files=$(find . -type f -not -path './.git/*' -not -name '.leakcheck.local')
fi

generic='-----BEGIN [A-Z ]*PRIVATE KEY-----|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}|xox[abpr]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35}'
hits=$(printf '%s\n' "$files" | xargs grep -nE "$generic" 2>/dev/null | grep -v 'tools/leak_check.sh')
if [ -n "$hits" ]; then
  echo "$hits"; echo "leak_check: possible secret above"; status=1
fi

if [ -f .leakcheck.local ]; then
  while IFS= read -r pat; do
    case "$pat" in ''|'#'*) continue;; esac
    hits=$(printf '%s\n' "$files" | xargs grep -nilE -- "$pat" 2>/dev/null)
    if [ -n "$hits" ]; then
      echo "$hits"; echo "leak_check: a private pattern matched in the files above"; status=1
    fi
  done < .leakcheck.local
else
  echo "leak_check: no .leakcheck.local, so only generic secret patterns were checked"
fi
[ "$status" -eq 0 ] && echo "leak_check: clean"
exit "$status"
