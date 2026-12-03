/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef BDFS_PEER_AUTH_H
#define BDFS_PEER_AUTH_H

#include <stdbool.h>
#include <sys/types.h>

/*
 * Default local trust boundary: only processes running as the daemon's
 * effective UID may use its privileged UNIX-domain control socket.
 *
 * The daemon normally runs as root, so this is root-only. A deliberately
 * unprivileged development daemon remains usable by its own UID. Group-based
 * delegated access requires an explicit authorization policy and is not
 * implied by socket filesystem permissions.
 */
static inline bool bdfs_peer_uid_authorized(uid_t peer_uid, uid_t daemon_euid)
{
    return peer_uid == daemon_euid;
}

#endif /* BDFS_PEER_AUTH_H */
