// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * bdfs_transport.c - CLI device and daemon-socket transport.
 */
#include <errno.h>
#include <fcntl.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

#include "bdfs.h"

#define BDFS_DEFAULT_CTL_DEVICE "/dev/bdfs_ctl"
#define BDFS_DEFAULT_SOCKET_PATH "/run/bdfs/daemon.sock"

void bdfs_cli_init(struct bdfs_cli *cli)
{
	if (!cli)
		return;
	memset(cli, 0, sizeof(*cli));
	cli->ctl_fd = -1;
	cli->sock_fd = -1;
	strncpy(cli->ctl_device, BDFS_DEFAULT_CTL_DEVICE,
		sizeof(cli->ctl_device) - 1);
	strncpy(cli->socket_path, BDFS_DEFAULT_SOCKET_PATH,
		sizeof(cli->socket_path) - 1);
}

void bdfs_cli_close(struct bdfs_cli *cli)
{
	if (!cli)
		return;
	if (cli->sock_fd >= 0) {
		close(cli->sock_fd);
		cli->sock_fd = -1;
	}
	if (cli->ctl_fd >= 0) {
		close(cli->ctl_fd);
		cli->ctl_fd = -1;
	}
}

void bdfs_cli_cleanup(struct bdfs_cli *cli)
{
	bdfs_cli_close(cli);
}

int bdfs_cli_open_ctl(struct bdfs_cli *cli)
{
	if (!cli)
		return -EINVAL;
	if (cli->ctl_fd >= 0)
		return 0;

	const char *path = cli->ctl_device[0]
			   ? cli->ctl_device : BDFS_DEFAULT_CTL_DEVICE;
	cli->ctl_fd = open(path, O_RDWR | O_CLOEXEC);
	if (cli->ctl_fd < 0)
		return -errno;
	return 0;
}

static void close_socket(struct bdfs_cli *cli)
{
	if (cli && cli->sock_fd >= 0) {
		close(cli->sock_fd);
		cli->sock_fd = -1;
	}
}

int bdfs_cli_send_recv(struct bdfs_cli *cli, const char *request,
		       char *response, size_t response_size)
{
	if (!cli || !request || !response || response_size < 2)
		return -EINVAL;
	response[0] = '\0';

	const char *path = cli->socket_path[0]
			   ? cli->socket_path : BDFS_DEFAULT_SOCKET_PATH;
	if (strlen(path) >= sizeof(((struct sockaddr_un *)0)->sun_path))
		return -ENAMETOOLONG;

	int fd = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
	if (fd < 0)
		return -errno;
	cli->sock_fd = fd;

	struct sockaddr_un addr;
	memset(&addr, 0, sizeof(addr));
	addr.sun_family = AF_UNIX;
	memcpy(addr.sun_path, path, strlen(path) + 1);
	if (connect(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
		int err = errno;
		close_socket(cli);
		return -err;
	}

	size_t request_len = strlen(request);
	size_t sent = 0;
	while (sent < request_len) {
		ssize_t n = send(fd, request + sent, request_len - sent,
				 MSG_NOSIGNAL);
		if (n < 0) {
			if (errno == EINTR)
				continue;
			int err = errno;
			close_socket(cli);
			return -err;
		}
		if (n == 0) {
			close_socket(cli);
			return -EPIPE;
		}
		sent += (size_t)n;
	}

	size_t used = 0;
	while (used + 1 < response_size) {
		ssize_t n = recv(fd, response + used,
				 response_size - used - 1, 0);
		if (n < 0) {
			if (errno == EINTR)
				continue;
			int err = errno;
			close_socket(cli);
			return -err;
		}
		if (n == 0)
			break;
		used += (size_t)n;
		response[used] = '\0';
		if (memchr(response, '\n', used))
			break;
	}
	if (used == 0) {
		close_socket(cli);
		return -ECONNRESET;
	}
	if (!memchr(response, '\n', used) && used + 1 == response_size) {
		close_socket(cli);
		return -ENOBUFS;
	}

	close_socket(cli);
	return 0;
}
