#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
#
# Build and run the repository's unprivileged C unit tests.
# Privileged integration tests are intentionally excluded from this CI entrypoint.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="$(mktemp -d "${TMPDIR:-/tmp}/bdfs-unit-tests.XXXXXX")"
trap 'rm -rf "$BUILD_DIR"' EXIT

command -v cmake >/dev/null 2>&1 || {
  echo "error: cmake is required to build BDFS unit tests" >&2
  exit 127
}
command -v ctest >/dev/null 2>&1 || {
  echo "error: ctest is required to run BDFS unit tests" >&2
  exit 127
}

cmake -S "$SCRIPT_DIR/unit" -B "$BUILD_DIR" -DCMAKE_BUILD_TYPE=Debug
cmake --build "$BUILD_DIR" --parallel
ctest --test-dir "$BUILD_DIR" --output-on-failure
