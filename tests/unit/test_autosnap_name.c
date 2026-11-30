/* SPDX-License-Identifier: GPL-2.0-or-later */
#include <assert.h>
#include <stdio.h>
#include "btrfs_dwarfs/autosnap.h"

int main(void)
{
    assert(bdfs_autosnap_name_valid("autosnap-pre-2026-11-29T12:34:56-apt"));
    assert(bdfs_autosnap_name_valid("autosnap-post-2026-11-29T12:34:56-dpkg"));
    assert(!bdfs_autosnap_name_valid(NULL));
    assert(!bdfs_autosnap_name_valid(""));
    assert(!bdfs_autosnap_name_valid("snapshot-2026"));
    assert(!bdfs_autosnap_name_valid("autosnap-"));
    assert(!bdfs_autosnap_name_valid("autosnap-foo/../../etc"));
    assert(!bdfs_autosnap_name_valid("autosnap-foo\\..\\etc"));
    assert(!bdfs_autosnap_name_valid("autosnap-foo bar"));
    assert(!bdfs_autosnap_name_valid("autosnap-foo;rm"));
    puts("autosnap name validation tests passed");
    return 0;
}
