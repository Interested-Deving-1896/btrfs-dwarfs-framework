// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * bdfs_helpers.c - Pure CLI conversion helpers shared by commands and tests.
 */
#include <errno.h>
#include <inttypes.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#include "bdfs.h"
#include "../../include/btrfs_dwarfs/types.h"

void bdfs_uuid_to_str(const uint8_t uuid[16], char out[37])
{
    if (!uuid || !out) return;
    snprintf(out, 37,
             "%02x%02x%02x%02x-%02x%02x-%02x%02x-%02x%02x-%02x%02x%02x%02x%02x%02x",
             uuid[0], uuid[1], uuid[2], uuid[3], uuid[4], uuid[5], uuid[6], uuid[7],
             uuid[8], uuid[9], uuid[10], uuid[11], uuid[12], uuid[13], uuid[14], uuid[15]);
}

static int hex_value(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

int bdfs_str_to_uuid(const char *str, uint8_t uuid[16])
{
    static const size_t dash_positions[] = { 8, 13, 18, 23 };
    size_t input = 0, output = 0;
    if (!str || !uuid || strlen(str) != 36) return -EINVAL;
    for (size_t i = 0; i < sizeof(dash_positions) / sizeof(dash_positions[0]); i++)
        if (str[dash_positions[i]] != '-') return -EINVAL;
    while (input < 36) {
        int high, low;
        if (str[input] == '-') { input++; continue; }
        if (input + 1 >= 36 || output >= 16) return -EINVAL;
        high = hex_value(str[input]);
        low = hex_value(str[input + 1]);
        if (high < 0 || low < 0) return -EINVAL;
        uuid[output++] = (uint8_t)((high << 4) | low);
        input += 2;
    }
    return output == 16 ? 0 : -EINVAL;
}

const char *bdfs_compression_name(uint32_t compression)
{
    switch (compression) {
    case BDFS_COMPRESS_NONE: return "none";
    case BDFS_COMPRESS_LZMA: return "lzma";
    case BDFS_COMPRESS_ZSTD: return "zstd";
    case BDFS_COMPRESS_LZ4: return "lz4";
    case BDFS_COMPRESS_BROTLI: return "brotli";
    default: return "unknown";
    }
}

uint32_t bdfs_compression_from_name(const char *name)
{
    if (!name) return BDFS_COMPRESS_ZSTD;
    if (strcmp(name, "lzma") == 0) return BDFS_COMPRESS_LZMA;
    if (strcmp(name, "lz4") == 0) return BDFS_COMPRESS_LZ4;
    if (strcmp(name, "brotli") == 0) return BDFS_COMPRESS_BROTLI;
    if (strcmp(name, "none") == 0) return BDFS_COMPRESS_NONE;
    return BDFS_COMPRESS_ZSTD;
}


static void print_json_string(const char *value)
{
	const unsigned char *p = (const unsigned char *)(value ? value : "");
	putchar('"');
	for (; *p; p++) {
		switch (*p) {
		case '"': fputs("\\\"", stdout); break;
		case '\\': fputs("\\\\", stdout); break;
		case '\b': fputs("\\b", stdout); break;
		case '\f': fputs("\\f", stdout); break;
		case '\n': fputs("\\n", stdout); break;
		case '\r': fputs("\\r", stdout); break;
		case '\t': fputs("\\t", stdout); break;
		default:
			if (*p < 0x20)
				printf("\\u%04x", *p);
			else
				putchar(*p);
		}
	}
	putchar('"');
}

void bdfs_err(const char *fmt, ...)
{
	va_list ap;
	fputs("bdfs: error: ", stderr);
	va_start(ap, fmt);
	vfprintf(stderr, fmt, ap);
	va_end(ap);
	fputc('\n', stderr);
}

void bdfs_info(const char *fmt, ...)
{
	va_list ap;
	fputs("bdfs: ", stderr);
	va_start(ap, fmt);
	vfprintf(stderr, fmt, ap);
	va_end(ap);
	fputc('\n', stderr);
}

void bdfs_print_partition(const struct bdfs_partition *p, bool json)
{
	char uuid[37];
	if (!p)
		return;
	bdfs_uuid_to_str(p->uuid, uuid);
	if (json) {
		fputs("{\"uuid\":", stdout); print_json_string(uuid);
		fputs(",\"label\":", stdout); print_json_string(p->label);
		fputs(",\"device\":", stdout); print_json_string(p->device_path);
		fputs(",\"mount_point\":", stdout); print_json_string(p->mount_point);
		printf(",\"type\":%u,\"flags\":%u,\"btrfs_subvol_count\":%llu,"
		       "\"btrfs_snapshot_count\":%llu,\"dwarfs_image_count\":%llu}",
		       p->type, p->flags,
		       (unsigned long long)p->btrfs_subvol_count,
		       (unsigned long long)p->btrfs_snapshot_count,
		       (unsigned long long)p->dwarfs_image_count);
	} else {
		printf("  UUID: %s\n  Label: %s\n  Device: %s\n  Mount: %s\n"
		       "  Type: %u  Flags: 0x%x\n"
		       "  BTRFS subvolumes: %llu  snapshots: %llu  DwarFS images: %llu\n",
		       uuid, p->label, p->device_path, p->mount_point,
		       p->type, p->flags,
		       (unsigned long long)p->btrfs_subvol_count,
		       (unsigned long long)p->btrfs_snapshot_count,
		       (unsigned long long)p->dwarfs_image_count);
	}
}

void bdfs_print_image(const struct bdfs_dwarfs_image *img, bool json)
{
	char uuid[37];
	if (!img)
		return;
	bdfs_uuid_to_str(img->uuid, uuid);
	if (json) {
		printf("{\"image_id\":%llu,\"uuid\":",
		       (unsigned long long)img->image_id);
		print_json_string(uuid);
		fputs(",\"name\":", stdout); print_json_string(img->name);
		fputs(",\"backing_path\":", stdout); print_json_string(img->backing_path);
		printf(",\"size_bytes\":%llu,\"uncompressed_bytes\":%llu,"
		       "\"compression\":",
		       (unsigned long long)img->size_bytes,
		       (unsigned long long)img->uncompressed_bytes);
		print_json_string(bdfs_compression_name(img->compression));
		printf(",\"mounted\":%s,\"mount_point\":",
		       img->mounted ? "true" : "false");
		print_json_string(img->mount_point);
		putchar('}');
	} else {
		printf("    UUID: %s\n    Size: %llu bytes (uncompressed %llu)\n"
		       "    Compression: %s\n    Backing: %s\n    Mounted: %s%s%s\n",
		       uuid, (unsigned long long)img->size_bytes,
		       (unsigned long long)img->uncompressed_bytes,
		       bdfs_compression_name(img->compression), img->backing_path,
		       img->mounted ? "yes" : "no",
		       img->mounted ? " at " : "",
		       img->mounted ? img->mount_point : "");
	}
}

void bdfs_print_subvol(const struct bdfs_btrfs_subvol *sv, bool json)
{
	char uuid[37];
	if (!sv)
		return;
	bdfs_uuid_to_str(sv->uuid, uuid);
	if (json) {
		printf("{\"subvol_id\":%llu,\"uuid\":",
		       (unsigned long long)sv->subvol_id);
		print_json_string(uuid);
		fputs(",\"name\":", stdout); print_json_string(sv->name);
		fputs(",\"path\":", stdout); print_json_string(sv->path);
		printf(",\"is_snapshot\":%s,\"is_readonly\":%s}",
		       sv->is_snapshot ? "true" : "false",
		       sv->is_readonly ? "true" : "false");
	} else {
		printf("    Subvolume ID: %llu\n    UUID: %s\n    Path: %s\n"
		       "    Snapshot: %s  Read-only: %s\n",
		       (unsigned long long)sv->subvol_id, uuid, sv->path,
		       sv->is_snapshot ? "yes" : "no",
		       sv->is_readonly ? "yes" : "no");
	}
}

