#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Regression tests for the pinned GitLab Enhanced Go toolchain contract.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TEST_TMP="$(mktemp -d "${TMPDIR:-/tmp}/bdfs-go-toolchain.XXXXXX")"
cleanup() {
    rm -rf -- "${TEST_TMP}"
}
trap cleanup EXIT

make_fake_go() {
    local version="$1" path="$2"
    printf '%s\n' '#!/bin/sh' "echo \"go version go${version} linux/amd64\"" > "${path}"
    chmod +x "${path}"
}

FAKE_GO_124="${TEST_TMP}/go-1.24.0"
FAKE_GO_125="${TEST_TMP}/go-1.25.0"
make_fake_go "1.24.0" "${FAKE_GO_124}"
make_fake_go "1.25.0" "${FAKE_GO_125}"

MAKE_LOG="${TEST_TMP}/make-go-check.log"
if make -C "${REPO_ROOT}" check-go GO="${FAKE_GO_124}" >"${MAKE_LOG}" 2>&1; then
    echo "error: Makefile accepted Go 1.24.0; expected rejection" >&2
    exit 1
fi
grep -Fq -- "Go 1.24.0 is too old" "${MAKE_LOG}" || { cat "${MAKE_LOG}" >&2; exit 1; }
echo "PASS: Makefile rejects Go 1.24.0"

if ! make -C "${REPO_ROOT}" check-go GO="${FAKE_GO_125}" >"${MAKE_LOG}" 2>&1; then
    cat "${MAKE_LOG}" >&2
    echo "error: Makefile rejected the minimum supported Go 1.25.0" >&2
    exit 1
fi
echo "PASS: Makefile accepts Go 1.25.0"

CM_LOG="${TEST_TMP}/cmake-go-check.log"
if cmake -S "${REPO_ROOT}/userspace" -B "${TEST_TMP}/cmake-old-go" \
    -DBUILD_DAEMON=OFF -DBUILD_CLI=OFF -DBUILD_GITLAB_ENHANCED=ON \
    -DGO_EXECUTABLE="${FAKE_GO_124}" >"${CM_LOG}" 2>&1; then
    echo "error: CMake accepted Go 1.24.0; expected rejection" >&2
    exit 1
fi
grep -Fq -- "Go 1.24.0 is too old" "${CM_LOG}" || { cat "${CM_LOG}" >&2; exit 1; }
echo "PASS: CMake rejects Go 1.24.0 before submodule initialization"
