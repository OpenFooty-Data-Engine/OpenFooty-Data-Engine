#!/usr/bin/env bash
# Run repository tests and save durable, timestamped evidence for a PR.
# Usage: bash scripts/verify_pr.sh <pr-number>
set -u

PR_NUMBER="${1:-}"
if [[ ! "${PR_NUMBER}" =~ ^[0-9]+$ ]]; then
  echo "Usage: bash scripts/verify_pr.sh <pr-number>" >&2
  exit 2
fi

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || {
  echo "Run this script from inside the Git repository." >&2
  exit 2
}
cd "$ROOT"

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="verification-results/pr-${PR_NUMBER}/${STAMP}"
mkdir -p "$OUT"

HEAD_SHA="$(git rev-parse HEAD 2>/dev/null || echo unknown)"
BRANCH="$(git branch --show-current 2>/dev/null || true)"
[[ -n "$BRANCH" ]] || BRANCH="detached-HEAD"

{
  echo "# PR #${PR_NUMBER} local verification"
  echo
  echo "- UTC time: ${STAMP}"
  echo "- Tested commit: ${HEAD_SHA}"
  echo "- Checked-out branch: ${BRANCH}"
  echo "- Python: $(python --version 2>&1 || echo unavailable)"
  echo "- Git: $(git --version 2>&1)"
  echo
  echo "These results were produced locally in GitHub Codespaces. They are not GitHub Actions results."
  echo
} > "$OUT/summary.md"

FAILED=0
run_check() {
  local label="$1"
  shift
  echo "Running: $*"
  "$@" 2>&1 | tee "$OUT/${label}.log"
  local rc=${PIPESTATUS[0]}
  {
    echo "### ${label}"
    echo "- Command: `$*`"
    echo "- Exit code: ${rc}"
    echo
  } >> "$OUT/summary.md"
  if [[ "$rc" -ne 0 ]]; then FAILED=1; fi
}

run_check pytest python -m pytest -q
run_check ruff python -m ruff check .

{
  echo "## Overall result"
  if [[ "$FAILED" -eq 0 ]]; then
    echo "- **PASS** — both pytest and Ruff exited successfully."
  else
    echo "- **FAIL** — at least one check failed; inspect the matching log."
  fi
  echo
  echo "Full logs are in this directory."
} >> "$OUT/summary.md"

echo
echo "Saved verification evidence to: $OUT"
cat "$OUT/summary.md"
exit "$FAILED"
