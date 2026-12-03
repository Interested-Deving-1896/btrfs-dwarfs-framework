// SPDX-License-Identifier: GPL-2.0-or-later
#include <stdio.h>
#include <stdbool.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <unistd.h>
#include <assert.h>
#include <sys/stat.h>

#include "bdfs_peer_auth.h"

static int tests_run;

#define CHECK(desc, expr) do { \
    tests_run++; \
    if (!(expr)) { \
        fprintf(stderr, "FAIL: %s\n", desc); \
        return 1; \
    } \
    printf("PASS: %s\n", desc); \
} while (0)

int main(void)
{
    int sockets[2];
    struct ucred peer;
    socklen_t peer_len = sizeof(peer);

    CHECK("same effective UID is authorized",
          bdfs_peer_uid_authorized(1000, 1000));
    CHECK("different UID is denied",
          !bdfs_peer_uid_authorized(1001, 1000));
    CHECK("root daemon denies unprivileged peer",
          !bdfs_peer_uid_authorized(1000, 0));
    CHECK("unprivileged daemon denies root peer by default",
          !bdfs_peer_uid_authorized(0, 1000));

    CHECK("UNIX socketpair creates", socketpair(AF_UNIX, SOCK_STREAM, 0, sockets) == 0);
    CHECK("SO_PEERCRED returns credentials",
          getsockopt(sockets[0], SOL_SOCKET, SO_PEERCRED, &peer, &peer_len) == 0);
    CHECK("peer credential UID is the connecting process UID",
          peer.uid == geteuid());
    CHECK("kernel peer credential is authorized for same-UID daemon",
          bdfs_peer_uid_authorized(peer.uid, geteuid()));

    close(sockets[0]);
    close(sockets[1]);
    printf("%d peer-auth checks passed\n", tests_run);
    return 0;
}
