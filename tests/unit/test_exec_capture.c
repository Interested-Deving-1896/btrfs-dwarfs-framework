/* SPDX-License-Identifier: GPL-2.0-or-later */
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include "bdfs_daemon.h"

static int expect_timeout(const char *label, const char *const argv[])
{
    char output[128];
    int rc = bdfs_exec_capture_output(argv, 1, output, sizeof(output));
    if (rc != -ETIMEDOUT) {
        fprintf(stderr, "FAIL: %s returned %d (output: %s)\\n", label, rc, output);
        return 1;
    }
    printf("PASS: %s\\n", label);
    return 0;
}

int main(void)
{
    char output[128];
    const char *const success_argv[] = { "sh", "-c", "printf capture-ok", NULL };
    const char *const child_timeout_argv[] = { "sh", "-c", "sleep 5", NULL };
    const char *const inherited_pipe_argv[] = {
        "sh", "-c", "sleep 5 & exit 0", NULL
    };

    int rc = bdfs_exec_capture_output(success_argv, 3, output, sizeof(output));
    if (rc != 0 || strcmp(output, "capture-ok") != 0) {
        fprintf(stderr, "FAIL: successful capture rc=%d output='%s'\\n", rc, output);
        return 1;
    }
    puts("PASS: successful stdout capture");

    if (expect_timeout("direct child timeout", child_timeout_argv) != 0)
        return 1;
    if (expect_timeout("descendant-held pipe timeout", inherited_pipe_argv) != 0)
        return 1;
    return 0;
}
