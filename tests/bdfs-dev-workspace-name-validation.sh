#!/usr/bin/env bash
# Regression tests for BDFS dev workspace-name path containment.
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
script="$repo_root/scripts/bdfs-dev.sh"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
state="$tmp/state"
mkdir -p "$state"

invalid_names=(
  "../escape"
  "../../escape"
  "/tmp/escape"
  "nested/child"
  "."
  ".."
  "name with spaces"
)

for name in "${invalid_names[@]}"; do
  output="$tmp/output"
  if BDFS_STATE_DIR="$state" bash "$script" create --name "$name" --source "$tmp" --backend overlay >"$output" 2>&1; then
    echo "FAIL: accepted invalid workspace name: $name" >&2
    exit 1
  fi
  if ! grep -q "Invalid workspace name" "$output"; then
    echo "FAIL: invalid name did not fail validation: $name" >&2
    cat "$output" >&2
    exit 1
  fi
done

# A normal name must pass name validation. An intentionally unknown backend
# then stops execution before any mount or workspace mutation is attempted.
output="$tmp/valid-output"
if BDFS_STATE_DIR="$state" bash "$script" create --name "safe-name_01.v2" --source "$tmp" --backend invalid >"$output" 2>&1; then
  echo "FAIL: unknown backend unexpectedly succeeded" >&2
  exit 1
fi
if ! grep -q "Unknown backend" "$output"; then
  echo "FAIL: valid workspace name was rejected" >&2
  cat "$output" >&2
  exit 1
fi

if [[ -e "$tmp/escape" || -e "$tmp/state/nested" ]]; then
  echo "FAIL: invalid workspace name created a path outside or beneath the state root" >&2
  exit 1
fi

echo "BDFS workspace-name validation tests passed."
