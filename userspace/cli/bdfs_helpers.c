// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * bdfs_helpers.c - Shared UUID and compression-name helpers for the CLI.
 */

#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdlib.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>
#include <string.h>

#include "bdfs.h"

void bdfs_uuid_to_str(const uint8_t uuid[16], char out[37])
{
    if (!uuid || !out)
        return;

    (void)snprintf(out, 37,
                   "%02x%02x%02x%02x-%02x%02x-%02x%02x-"
                   "%02x%02x-%02x%02x%02x%02x%02x%02x",
                   uuid[0], uuid[1], uuid[2], uuid[3],
                   uuid[4], uuid[5], uuid[6], uuid[7],
                   uuid[8], uuid[9], uuid[10], uuid[11],
                   uuid[12], uuid[13], uuid[14], uuid[15]);
}

int bdfs_str_to_uuid(const char *str, uint8_t uuid[16])
{
    static const size_t dash_positions[] = {8, 13, 18, 23};
    uint8_t parsed[16] = {0};
    size_t source = 0;
    size_t target = 0;

    if (!str || !uuid || strlen(str) != 36)
        return -1;

    for (size_t i = 0; i < sizeof(dash_positions) / sizeof(dash_positions[0]); i++) {
        if (str[dash_positions[i]] != '-')
            return -1;
    }

    while (source < 36) {
        unsigned int value = 0;
        int high;
        int low;

        if (str[source] == '-') {
            source++;
            continue;
        }
        if (source + 1 >= 36 || target >= sizeof(parsed))
            return -1;

        high = isdigit((unsigned char)str[source])
                   ? str[source] - '0'
                   : (tolower((unsigned char)str[source]) >= 'a' &&
                      tolower((unsigned char)str[source]) <= 'f')
                         ? tolower((unsigned char)str[source]) - 'a' + 10
                         : -1;
        low = isdigit((unsigned char)str[source + 1])
                  ? str[source + 1] - '0'
                  : (tolower((unsigned char)str[source + 1]) >= 'a' &&
                     tolower((unsigned char)str[source + 1]) <= 'f')
                        ? tolower((unsigned char)str[source + 1]) - 'a' + 10
                        : -1;
        if (high < 0 || low < 0)
            return -1;

        value = (unsigned int)(high * 16 + low);
        parsed[target++] = (uint8_t)value;
        source += 2;
    }

    if (target != sizeof(parsed))
        return -1;

    memcpy(uuid, parsed, sizeof(parsed));
    return 0;
}

const char *bdfs_compression_name(uint32_t compression)
{
    switch (compression) {
    case BDFS_COMPRESS_NONE:   return "none";
    case BDFS_COMPRESS_LZMA:   return "lzma";
    case BDFS_COMPRESS_ZSTD:   return "zstd";
    case BDFS_COMPRESS_LZ4:    return "lz4";
    case BDFS_COMPRESS_BROTLI: return "brotli";
    default:                  return "zstd";
    }
}

uint32_t bdfs_compression_from_name(const char *name)
{
    if (!name)
        return BDFS_COMPRESS_ZSTD;
    if (strcmp(name, "lzma") == 0)
        return BDFS_COMPRESS_LZMA;
    if (strcmp(name, "lz4") == 0)
        return BDFS_COMPRESS_LZ4;
    if (strcmp(name, "brotli") == 0)
        return BDFS_COMPRESS_BROTLI;
    if (strcmp(name, "none") == 0)
        return BDFS_COMPRESS_NONE;
    return BDFS_COMPRESS_ZSTD;
}

int bdfs_cli_open_ctl(struct bdfs_cli *cli)
{
    const char *device;

    if (!cli)
        return -EINVAL;
    if (cli->ctl_fd >= 0)
        return 0;

    device = cli->ctl_device[0] ? cli->ctl_device : getenv("BDFS_CTL_DEVICE");
    if (!device || !device[0])
        device = "/dev/bdfs_ctl";
    (void)snprintf(cli->ctl_device, sizeof(cli->ctl_device), "%s", device);

    cli->ctl_fd = open(cli->ctl_device, O_RDWR | O_CLOEXEC);
    if (cli->ctl_fd < 0) {
        bdfs_err("cannot open %s: %s", cli->ctl_device, strerror(errno));
        return -errno;
    }
    return 0;
}

void bdfs_cli_close(struct bdfs_cli *cli)
{
    if (!cli)
        return;
    if (cli->ctl_fd >= 0) {
        close(cli->ctl_fd);
        cli->ctl_fd = -1;
    }
    if (cli->sock_fd >= 0) {
        close(cli->sock_fd);
        cli->sock_fd = -1;
    }
}

int bdfs_cli_send_recv(struct bdfs_cli *cli, const char *request,
                       char *response, size_t response_size)
{
    struct sockaddr_un address;
    const char *socket_path;
    size_t sent = 0;
    size_t used = 0;
    size_t request_size;
    ssize_t count;

    if (!cli || !request || !response || response_size < 2)
        return -EINVAL;

    socket_path = cli->socket_path[0] ? cli->socket_path : "/run/bdfs/daemon.sock";
    if (strlen(socket_path) >= sizeof(address.sun_path))
        return -ENAMETOOLONG;

    cli->sock_fd = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (cli->sock_fd < 0)
        return -errno;

    memset(&address, 0, sizeof(address));
    address.sun_family = AF_UNIX;
    (void)snprintf(address.sun_path, sizeof(address.sun_path), "%s", socket_path);
    if (connect(cli->sock_fd, (struct sockaddr *)&address, sizeof(address)) < 0) {
        int saved_errno = errno;
        bdfs_err("cannot connect to daemon socket %s: %s",
                 socket_path, strerror(saved_errno));
        close(cli->sock_fd);
        cli->sock_fd = -1;
        return -saved_errno;
    }

    request_size = strlen(request);
    while (sent < request_size) {
        count = send(cli->sock_fd, request + sent, request_size - sent, MSG_NOSIGNAL);
        if (count < 0) {
            int saved_errno = errno;
            close(cli->sock_fd);
            cli->sock_fd = -1;
            return -saved_errno;
        }
        if (count == 0) {
            close(cli->sock_fd);
            cli->sock_fd = -1;
            return -EPIPE;
        }
        sent += (size_t)count;
    }

    while (used < response_size - 1) {
        count = recv(cli->sock_fd, response + used, response_size - 1 - used, 0);
        if (count < 0) {
            int saved_errno = errno;
            close(cli->sock_fd);
            cli->sock_fd = -1;
            return -saved_errno;
        }
        if (count == 0)
            break;
        used += (size_t)count;
        if (memchr(response, '\n', used))
            break;
    }
    response[used] = '\0';
    if (used == 0)
        return -EIO;
    if (used == response_size - 1 && response[used - 1] != '\n')
        return -ENOBUFS;
    return 0;
}

void bdfs_err(const char *format, ...)
{
    va_list args;
    va_start(args, format);
    fputs("bdfs: ", stderr);
    vfprintf(stderr, format, args);
    fputc('\n', stderr);
    va_end(args);
}

void bdfs_info(const char *format, ...)
{
    va_list args;
    va_start(args, format);
    fputs("bdfs: ", stdout);
    vfprintf(stdout, format, args);
    fputc('\n', stdout);
    va_end(args);
}

void bdfs_print_partition(const struct bdfs_partition *part, bool json)
{
    if (!part)
        return;
    if (json) {
        printf("\"label\":\"%s\",\"type\":%u,\"device\":\"%s\",\"mountpoint\":\"%s\"",
               part->label, part->type, part->device_path, part->mount_point);
    } else {
        printf("  Label:      %s\n  Type:       %u\n  Device:     %s\n  Mountpoint: %s\n",
               part->label, part->type, part->device_path, part->mount_point);
    }
}

void bdfs_print_image(const struct bdfs_dwarfs_image *image, bool json)
{
    if (!image)
        return;
    if (json) {
        printf("\"image_id\":%llu,\"name\":\"%s\",\"size_bytes\":%llu",
               (unsigned long long)image->image_id, image->name,
               (unsigned long long)image->size_bytes);
    } else {
        printf("  Image %llu: %s (%llu bytes, %s)%s\n",
               (unsigned long long)image->image_id, image->name,
               (unsigned long long)image->size_bytes,
               bdfs_compression_name(image->compression),
               image->mounted ? " [mounted]" : "");
    }
}

void bdfs_print_subvol(const struct bdfs_btrfs_subvol *subvol, bool json)
{
    if (!subvol)
        return;
    if (json) {
        printf("\"subvol_id\":%llu,\"name\":\"%s\",\"path\":\"%s\"",
               (unsigned long long)subvol->subvol_id, subvol->name, subvol->path);
    } else {
        printf("  Subvolume %llu: %s%s\n    Path: %s\n",
               (unsigned long long)subvol->subvol_id, subvol->name,
               subvol->is_snapshot ? " [snapshot]" : "", subvol->path);
    }
}
