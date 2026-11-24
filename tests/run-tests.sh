#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
build_dir="${BDFS_TEST_BUILD_DIR:-${repo_root}/build/tests}"

cmake -S "${repo_root}/userspace" -B "${build_dir}" \
	-DCMAKE_BUILD_TYPE=Debug \
	-DBUILD_DAEMON=OFF \
	-DBUILD_CLI=OFF \
	-DBUILD_TESTS=ON \
	-DENABLE_ASAN=OFF

cmake --build "${build_dir}" --parallel
ctest --test-dir "${build_dir}" --output-on-failure
