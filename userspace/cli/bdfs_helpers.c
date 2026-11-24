// SPDX-License-Identifier: GPL-2.0-or-later
/*
 * bdfs_helpers.c - Shared UUID and compression-name helpers for the CLI.
 */

#include <ctype.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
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
