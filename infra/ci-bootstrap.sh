#!/usr/bin/env bash
# Install the repository-declared hook before running governed checks.
set -euo pipefail
repo_root="$(git rev-parse --show-toplevel)"
cd "$repo_root"
# CI runs on a detached merge commit. Require the exact event base and
# never substitute the PR head when comparison history is unavailable.
if [[ "${1:-}" == --event-base ]]; then
  base="${EVENT_BASE:-}"
  if [[ "${GITHUB_EVENT_NAME:-}" == workflow_dispatch ]]; then
    base="$(git rev-parse HEAD^)"
  fi
  [[ "$base" =~ ^[0-9a-f]{40}$ ]]
  git cat-file -e "$base^{commit}"
  printf 'WELLMANIFEST_BASE_SHA=%s\n' "$base"
  exit 0
fi
test -x .githooks/pre-commit
git config --local core.hooksPath .githooks
# Keep the caller's argument boundaries and run the requested governed check.
if (( $# )); then
  exec "$@"
fi
