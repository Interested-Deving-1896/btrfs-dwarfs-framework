// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * test_exec_capture_output.c - Tests bounded daemon subprocess stdout capture.
 */
#include <errno.h>
#include <stdio.h>
#include <string.h>

#include "bdfs_daemon.h"

static int failures;

#define CHECK(name, condition) do { \
    if (condition) { \
        printf("PASS: %s\n", name); \
    } else { \
        fprintf(stderr, "FAIL: %s\n", name); \
        failures++; \
    } \
} while (0)

int main(void)
{
    char output[32];
    const char *ok_argv[] = { "/usr/bin/printf", "capture-ok", NULL };
    const char *overflow_argv[] = { "/usr/bin/printf", "0123456789", NULL };
    const char *failure_argv[] = {
        "/bin/sh", "-c", "printf partial; exit 7", NULL
    };
    const char *sleep_argv[] = { "/usr/bin/sleep", "5", NULL };
    int ret;

    memset(output, 0, sizeof(output));
    ret = bdfs_exec_capture_output(ok_argv, 3, output, sizeof(output));
    CHECK("captures stdout and returns success",
          ret == 0 && strcmp(output, "capture-ok") == 0);

    memset(output, 0, sizeof(output));
    ret = bdfs_exec_capture_output(overflow_argv, 3, output, 5);
    CHECK("reports bounded-buffer overflow",
          ret == -ENOBUFS && strcmp(output, "0123") == 0);

    memset(output, 0, sizeof(output));
    ret = bdfs_exec_capture_output(failure_argv, 3, output, sizeof(output));
    CHECK("preserves partial stdout and reports child failure",
          ret == -EIO && strcmp(output, "partial") == 0);

    memset(output, 0, sizeof(output));
    ret = bdfs_exec_capture_output(sleep_argv, 1, output, sizeof(output));
    CHECK("terminates a child after the configured timeout",
          ret == -ETIMEDOUT);

    CHECK("rejects an undersized output buffer",
          bdfs_exec_capture_output(ok_argv, 3, output, 1) == -EINVAL);
    CHECK("rejects a null argument vector",
          bdfs_exec_capture_output(NULL, 3, output, sizeof(output)) == -EINVAL);
    CHECK("rejects a non-positive timeout",
          bdfs_exec_capture_output(ok_argv, 0, output, sizeof(output)) == -EINVAL);

    printf("\n%d test(s) failed\n", failures);
    return failures ? 1 : 0;
}
