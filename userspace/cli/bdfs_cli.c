// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * bdfs_cli.c - shared CLI lifecycle, diagnostics, and formatting helpers
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stddef.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

#include "bdfs.h"

int bdfs_cli_open_ctl(struct bdfs_cli *cli)
{
	if (cli->ctl_fd >= 0)
		return 0;

	if (!cli->ctl_device[0])
		strncpy(cli->ctl_device, "/dev/bdfs_ctl",
			sizeof(cli->ctl_device) - 1);

	cli->ctl_fd = open(cli->ctl_device, O_RDWR | O_CLOEXEC);
	if (cli->ctl_fd < 0) {
		bdfs_err("cannot open %s: %s", cli->ctl_device, strerror(errno));
		return -errno;
	}
	return 0;
}

int bdfs_cli_send_recv(struct bdfs_cli *cli, const char *request,
		       char *response, size_t response_size)
{
	struct sockaddr_un addr;
	size_t sent = 0;
	size_t used = 0;
	int fd;

	if (!request || !response || response_size < 2)
		return -EINVAL;

	fd = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
	if (fd < 0)
		return -errno;

	memset(&addr, 0, sizeof(addr));
	addr.sun_family = AF_UNIX;
	if (!cli->socket_path[0])
		strncpy(cli->socket_path, "/run/bdfs/daemon.sock",
			sizeof(cli->socket_path) - 1);
	if (strlen(cli->socket_path) >= sizeof(addr.sun_path)) {
		close(fd);
		return -ENAMETOOLONG;
	}
	strncpy(addr.sun_path, cli->socket_path, sizeof(addr.sun_path) - 1);

	if (connect(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
		int err = errno;
		close(fd);
		return -err;
	}

	while (sent < strlen(request)) {
		ssize_t n = send(fd, request + sent, strlen(request) - sent,
				 MSG_NOSIGNAL);
		if (n < 0) {
			if (errno == EINTR)
				continue;
			int err = errno;
			close(fd);
			return -err;
		}
		sent += (size_t)n;
	}

	while (used < response_size - 1) {
		ssize_t n = recv(fd, response + used,
				 response_size - 1 - used, 0);
		if (n < 0) {
			if (errno == EINTR)
				continue;
			int err = errno;
			close(fd);
			return -err;
		}
		if (n == 0)
			break;
		used += (size_t)n;
	}
	response[used] = 0;
	close(fd);
	return 0;
}

void bdfs_cli_close(struct bdfs_cli *cli)
{
	if (cli->ctl_fd >= 0) {
		close(cli->ctl_fd);
		cli->ctl_fd = -1;
	}
	if (cli->sock_fd >= 0) {
		close(cli->sock_fd);
		cli->sock_fd = -1;
	}
}

static void bdfs_vmessage(FILE *stream, const char *prefix,
			  const char *fmt, va_list ap)
{
	if (prefix)
		fprintf(stream, "%s: ", prefix);
	vfprintf(stream, fmt, ap);
	fputc('\n', stream);
}

void bdfs_err(const char *fmt, ...)
{
	va_list ap;
	va_start(ap, fmt);
	bdfs_vmessage(stderr, "bdfs", fmt, ap);
	va_end(ap);
}

void bdfs_info(const char *fmt, ...)
{
	va_list ap;
	va_start(ap, fmt);
	bdfs_vmessage(stdout, NULL, fmt, ap);
	va_end(ap);
}

void bdfs_uuid_to_str(const uint8_t uuid[16], char out[37])
{
	snprintf(out, 37,
		 "%02x%02x%02x%02x-%02x%02x-%02x%02x-%02x%02x-%02x%02x%02x%02x%02x%02x",
		 uuid[0], uuid[1], uuid[2], uuid[3], uuid[4], uuid[5],
		 uuid[6], uuid[7], uuid[8], uuid[9], uuid[10], uuid[11],
		 uuid[12], uuid[13], uuid[14], uuid[15]);
}

static int hex_value(char c)
{
	if (c >= '0' && c <= '9')
		return c - '0';
	if (c >= 'a' && c <= 'f')
		return c - 'a' + 10;
	if (c >= 'A' && c <= 'F')
		return c - 'A' + 10;
	return -1;
}

int bdfs_str_to_uuid(const char *str, uint8_t uuid[16])
{
	static const int hyphens[] = { 8, 13, 18, 23 };
	size_t h = 0;
	int byte = 0;

	if (!str || strlen(str) != 36)
		return -1;

	for (int i = 0; i < 36;) {
		if (h < sizeof(hyphens) / sizeof(hyphens[0]) &&
		    i == hyphens[h]) {
			if (str[i] != '-')
				return -1;
			h++;
			i++;
			continue;
		}

		int hi = hex_value(str[i]);
		int lo = hex_value(str[i + 1]);
		if (hi < 0 || lo < 0 || byte >= 16)
			return -1;
		uuid[byte++] = (uint8_t)((hi << 4) | lo);
		i += 2;
	}
	return byte == 16 ? 0 : -1;
}

const char *bdfs_compression_name(uint32_t compression)
{
	switch (compression) {
	case BDFS_COMPRESS_NONE:   return "none";
	case BDFS_COMPRESS_LZMA:   return "lzma";
	case BDFS_COMPRESS_ZSTD:   return "zstd";
	case BDFS_COMPRESS_LZ4:    return "lz4";
	case BDFS_COMPRESS_BROTLI: return "brotli";
	default:                  return "unknown";
	}
}

uint32_t bdfs_compression_from_name(const char *name)
{
	if (!name)
		return BDFS_COMPRESS_ZSTD;
	if (strcmp(name, "none") == 0)
		return BDFS_COMPRESS_NONE;
	if (strcmp(name, "lzma") == 0)
		return BDFS_COMPRESS_LZMA;
	if (strcmp(name, "zstd") == 0)
		return BDFS_COMPRESS_ZSTD;
	if (strcmp(name, "lz4") == 0)
		return BDFS_COMPRESS_LZ4;
	if (strcmp(name, "brotli") == 0)
		return BDFS_COMPRESS_BROTLI;
	return BDFS_COMPRESS_ZSTD;
}

void bdfs_print_partition(const struct bdfs_partition *p, bool json)
{
	if (json) {
		printf("{\"uuid\":\"");
		char uuid[37];
		bdfs_uuid_to_str(p->uuid, uuid);
		printf("%s\",\"label\":\"%s\",\"device\":\"%s\",\"mount_point\":\"%s\"}\n",
		       uuid, p->label, p->device_path, p->mount_point);
		return;
	}
	char uuid[37];
	bdfs_uuid_to_str(p->uuid, uuid);
	printf("%-36s  %-20s  %s\n", uuid, p->label, p->device_path);
}

void bdfs_print_image(const struct bdfs_dwarfs_image *img, bool json)
{
	if (json) {
		printf("{\"image_id\":%llu,\"name\":\"%s\",\"size_bytes\":%llu}\n",
		       (unsigned long long)img->image_id, img->name,
		       (unsigned long long)img->size_bytes);
		return;
	}
	printf("%-12llu  %-24s  %10llu bytes  %s\n",
	       (unsigned long long)img->image_id, img->name,
	       (unsigned long long)img->size_bytes,
	       bdfs_compression_name(img->compression));
}

void bdfs_print_subvol(const struct bdfs_btrfs_subvol *sv, bool json)
{
	if (json) {
		printf("{\"subvol_id\":%llu,\"name\":\"%s\",\"path\":\"%s\",\"snapshot\":%s,\"readonly\":%s}\n",
		       (unsigned long long)sv->subvol_id, sv->name, sv->path,
		       sv->is_snapshot ? "true" : "false",
		       sv->is_readonly ? "true" : "false");
		return;
	}
	printf("%-12llu  %-32s  %s%s\n",
	       (unsigned long long)sv->subvol_id, sv->name, sv->path,
	       sv->is_readonly ? " [read-only]" : "");
}
