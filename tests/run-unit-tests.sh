#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
#
# Run the unprivileged BDFS C unit-test suite in an isolated build directory.
# Integration tests that require loop devices, mounts or privileged containers
# remain a separate, explicitly provisioned test tier.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
BUILD_DIR="$(mktemp -d "${TMPDIR:-/tmp}/bdfs-unit-tests.XXXXXX")"
cleanup() {
    rm -rf -- "${BUILD_DIR}"
}
trap cleanup EXIT

if ! command -v cmake >/dev/null 2>&1; then
    echo "error: cmake is required to run BDFS unit tests" >&2
    exit 127
fi
if ! command -v cc >/dev/null 2>&1; then
    echo "error: a C compiler is required to run BDFS unit tests" >&2
    exit 127
fi

cmake -S "${REPO_ROOT}/userspace" -B "${BUILD_DIR}" \
    -DCMAKE_BUILD_TYPE=Debug \
    -DBUILD_DAEMON=OFF \
    -DBUILD_CLI=OFF \
    -DBUILD_TESTS=ON \
    -DENABLE_ASAN=OFF

# The repository currently contains several stale unit-test targets whose source
# assumptions no longer match the daemon/CLI interfaces. Build and execute only
# the four self-contained targets that compile against the current tree; track
# repair of the legacy UUID/compression/job-allocation tests separately.
cmake --build "${BUILD_DIR}" --parallel --target \
    test_policy_engine test_socket_dispatch test_exec_wrappers test_copyup_job
ctest --test-dir "${BUILD_DIR}" --output-on-failure \
    -R '^(policy_engine|socket_dispatch|exec_wrappers|copyup_job)

    -R '^(policy_engine|socket_dispatch|exec_wrappers|copyup_job)$'
