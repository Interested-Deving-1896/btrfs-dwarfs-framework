# SPDX-License-Identifier: GPL-2.0-or-later
cmake_minimum_required(VERSION 3.16)
project(bdfs_unit_tests LANGUAGES C)

# Unit tests for userspace components.
# These do not require root or real block devices.

enable_testing()

include_directories(
    ${CMAKE_CURRENT_SOURCE_DIR}/../../include
    ${CMAKE_CURRENT_SOURCE_DIR}/../../include/uapi
    ${CMAKE_CURRENT_SOURCE_DIR}/../../userspace/cli
    ${CMAKE_CURRENT_SOURCE_DIR}/../../userspace/daemon
)

# ── test_uuid ────────────────────────────────────────────────────────────────
add_executable(test_uuid test_uuid.c ../../userspace/cli/bdfs_helpers.c)
target_compile_definitions(test_uuid PRIVATE BDFS_UNIT_TEST)
add_test(NAME uuid COMMAND test_uuid)

# ── test_compression_names ───────────────────────────────────────────────────
add_executable(test_compression test_compression.c ../../userspace/cli/bdfs_helpers.c)
target_compile_definitions(test_compression PRIVATE BDFS_UNIT_TEST)
add_test(NAME compression COMMAND test_compression)

# ── test_job_alloc ───────────────────────────────────────────────────────────
# The test exercises allocation/free/enqueue helpers implemented in
# bdfs_daemon.c. Keep unrelated job handlers, socket and policy modules out
# of this focused unit target; they require kernel/userspace integration
# dependencies and are covered by their own build/integration checks.
add_executable(test_job_alloc test_job_alloc.c
    ../../userspace/daemon/bdfs_daemon.c)
target_compile_definitions(test_job_alloc PRIVATE BDFS_UNIT_TEST BDFS_CMAKE_BUILD)
target_compile_options(test_job_alloc PRIVATE -ffunction-sections -fdata-sections)
target_link_options(test_job_alloc PRIVATE -Wl,--gc-sections)
target_link_libraries(test_job_alloc PRIVATE pthread)
add_test(NAME job_alloc COMMAND test_job_alloc)

# ── test_policy_engine ───────────────────────────────────────────────────────
# Tests rule matching logic (age, size, fnmatch) without a real filesystem.
add_executable(test_policy_engine test_policy_engine.c)
target_compile_definitions(test_policy_engine PRIVATE BDFS_UNIT_TEST)
add_test(NAME policy_engine COMMAND test_policy_engine)

# ── test_socket_dispatch ─────────────────────────────────────────────────────
# Tests JSON request parsing and response formatting.
add_executable(test_socket_dispatch test_socket_dispatch.c)
target_compile_definitions(test_socket_dispatch PRIVATE BDFS_UNIT_TEST)
add_test(NAME socket_dispatch COMMAND test_socket_dispatch)

# ── test_exec_wrappers ───────────────────────────────────────────────────────
# Tests argv construction for mkdwarfs, btrfs-send, btrfs-receive, etc.
add_executable(test_exec_wrappers test_exec_wrappers.c)
target_compile_definitions(test_exec_wrappers PRIVATE BDFS_UNIT_TEST)
add_test(NAME exec_wrappers COMMAND test_exec_wrappers)

# Exercise the real bounded stdout-capture implementation without privileged
# filesystem or kernel operations.
add_executable(test_exec_capture_output test_exec_capture_output.c
    ../../userspace/daemon/bdfs_exec.c)
target_compile_definitions(test_exec_capture_output PRIVATE BDFS_UNIT_TEST)
add_test(NAME exec_capture_output COMMAND test_exec_capture_output)

# ── test_copyup_job ──────────────────────────────────────────────────────────
# Tests copy-up file copy logic and ioctl argument construction.
add_executable(test_copyup_job test_copyup_job.c)
target_compile_definitions(test_copyup_job PRIVATE BDFS_UNIT_TEST)
add_test(NAME copyup_job COMMAND test_copyup_job)
