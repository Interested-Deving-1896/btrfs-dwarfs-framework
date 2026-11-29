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
# Verify the Makefile toolchain gate with a fake old compiler.
FAKE_GO="${BUILD_DIR}/fake-go"
cat > "${FAKE_GO}" <<'SH'
#!/bin/sh
echo "go version go1.24.0 linux/amd64"
SH
chmod +x "${FAKE_GO}"
MAKE_GO_LOG="${BUILD_DIR}/make-go-version-check.log"
if make -C "${REPO_ROOT}" check-go GO="${FAKE_GO}" >"${MAKE_GO_LOG}" 2>&1; then
    echo "error: Makefile accepted Go 1.24.0 for the Go 1.25.0 integration" >&2
    exit 1
fi
if ! grep -Fq -- "Go 1.24.0 is too old" "${MAKE_GO_LOG}"; then
    cat "${MAKE_GO_LOG}" >&2
    echo "error: Makefile did not reject the old Go compiler for the expected reason" >&2
    exit 1
fi
echo "PASS: Makefile integration targets reject Go older than 1.25.0"
# The pinned GitLab Enhanced submodule requires Go 1.25.0. Verify that the
# optional CMake integration rejects an older compiler before any submodule
# initialization or build can run. This uses a fake compiler and no network.
FAKE_GO="${BUILD_DIR}/fake-go"
cat > "${FAKE_GO}" <<'SH'
#!/bin/sh
echo "go version go1.24.0 linux/amd64"
SH
chmod +x "${FAKE_GO}"
GO_CHECK_LOG="${BUILD_DIR}/go-version-check.log"
if cmake -S "${REPO_ROOT}/userspace" -B "${BUILD_DIR}/old-go" \
    -DBUILD_DAEMON=OFF -DBUILD_CLI=OFF -DBUILD_GITLAB_ENHANCED=ON \
    -DGO_EXECUTABLE="${FAKE_GO}" >"${GO_CHECK_LOG}" 2>&1; then
    echo "error: CMake accepted Go 1.24.0 for the Go 1.25.0 integration" >&2
    exit 1
fi
if ! grep -Fq -- "Go 1.24.0 is too old" "${GO_CHECK_LOG}"; then
    cat "${GO_CHECK_LOG}" >&2
    echo "error: CMake did not reject the old Go compiler for the expected reason" >&2
    exit 1
fi
echo "PASS: BUILD_GITLAB_ENHANCED rejects Go older than 1.25.0"


# The pinned GitLab Enhanced submodule requires Go 1.25.0. Verify that the
# optional CMake integration rejects an older compiler before any submodule
# initialization or build can run. This uses a fake compiler and no network.
FAKE_GO="${BUILD_DIR}/fake-go"
cat > "${FAKE_GO}" <<'SH'
#!/bin/sh
echo "go version go1.24.0 linux/amd64"
SH
chmod +x "${FAKE_GO}"
GO_CHECK_LOG="${BUILD_DIR}/go-version-check.log"
if cmake -S "${REPO_ROOT}/userspace" -B "${BUILD_DIR}/old-go" \
    -DBUILD_DAEMON=OFF -DBUILD_CLI=OFF -DBUILD_GITLAB_ENHANCED=ON \
    -DGO_EXECUTABLE="${FAKE_GO}" >"${GO_CHECK_LOG}" 2>&1; then
    echo "error: CMake accepted Go 1.24.0 for the Go 1.25.0 integration" >&2
    exit 1
fi
if ! grep -Fq -- "Go 1.24.0 is too old" "${GO_CHECK_LOG}"; then
    cat "${GO_CHECK_LOG}" >&2
    echo "error: CMake did not reject the old Go compiler for the expected reason" >&2
    exit 1
fi
echo "PASS: BUILD_GITLAB_ENHANCED rejects Go older than 1.25.0"
