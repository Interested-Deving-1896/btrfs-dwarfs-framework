/* SPDX-License-Identifier: GPL-2.0-or-later */
/*
 * bdfs_protocol.h - Shared userspace daemon/CLI protocol constants.
 *
 * These flags are serialized by the CLI and interpreted by the daemon;
 * they are not kernel ioctl flags.
 */
#ifndef BDFS_USERSPACE_PROTOCOL_H
#define BDFS_USERSPACE_PROTOCOL_H

#define BDFS_PRUNE_DEMOTE_FIRST (1U << 0) /* demote to DwarFS before delete */
#define BDFS_PRUNE_DRY_RUN      (1U << 1) /* log but do not delete */

#endif /* BDFS_USERSPACE_PROTOCOL_H */
