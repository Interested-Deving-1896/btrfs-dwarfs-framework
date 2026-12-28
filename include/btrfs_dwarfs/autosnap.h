/* SPDX-License-Identifier: GPL-2.0-or-later */
#ifndef BDFS_AUTOSNAP_NAME_H
#define BDFS_AUTOSNAP_NAME_H

#include <stdbool.h>
#include <stddef.h>

/*
 * Autosnapshot names are single BTRFS subvolume path components. The prefix
 * alone is not sufficient: accepting '/' or '\\' would let a caller escape
 * the selected top-level BTRFS mount when the name is joined to that path.
 * The suffix alphabet covers the timestamp and package-manager labels emitted
 * by tools/autosnap while rejecting separators, whitespace, and shell syntax.
 */
static inline bool bdfs_autosnap_name_valid(const char *name)
{
    static const char prefix[] = "autosnap-";
    const unsigned char *p;

    if (!name)
        return false;
    for (size_t i = 0; i < sizeof(prefix) - 1; ++i) {
        if (name[i] != prefix[i])
            return false;
    }
    if (name[sizeof(prefix) - 1] == '\0')
        return false;

    for (p = (const unsigned char *)name + sizeof(prefix) - 1; *p; ++p) {
        if ((*p >= 'a' && *p <= 'z') ||
            (*p >= 'A' && *p <= 'Z') ||
            (*p >= '0' && *p <= '9') ||
            *p == '-' || *p == '_' || *p == '.' || *p == ':')
            continue;
        return false;
    }
    return true;
}

#endif
