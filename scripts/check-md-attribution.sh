#!/usr/bin/env bash
set -e
for f in STATUS.md DECISIONS.md; do
  if git diff --cached --name-only | grep -qx "${f}"; then
    added_lines=$(git diff --cached -U0 -- "$f" \
      | grep -E '^\+[^+]' \
      | grep -Ev '^\+(#|[[:space:]]*$|>[[:space:]]*|\| Git User|\| :---|\| _TBD_|\| _None_)' || true)
    if [ -n "$added_lines" ]; then
      if ! echo "$added_lines" | grep -qE '@[A-Za-z0-9._-]+'; then
        echo "ERROR: Changes in $f must include your git user attribution (e.g. @$(git config user.name))."
        exit 1
      fi
    fi
  fi
done
