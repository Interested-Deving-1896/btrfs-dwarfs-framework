# BDFS tri-kernel LKM policy

The LKM tri-kernel policy is opt-in and fail-closed. Copy
[tri-kernel-profile.example.json](../config/tri-kernel-profile.example.json)
to `/etc/bdfs/tri-kernel-profile.json` only after all three projects publish
verified packages. Set `status` to `active` only when each role has an
immutable 40-character source commit, a verified package SHA-256 digest, and
the exact installed package names.

The role order is fixed:

1. `liqxanmod` — primary
2. `liquorix` — first fallback
3. `xanmod` — second fallback

When active, LKM refuses direct removal of kernels supplied by any of these
providers and excludes them from `remove_old`. If the configured profile is
malformed, destructive removal is blocked rather than guessing. The profile
does not itself select a boot entry, install packages, or modify GRUB,
systemd-boot, EFI/NVRAM, Secure Boot, or firmware.

The current LKM provider registry has Liquorix and XanMod providers but does not
yet have a Liqxanmod provider. An active profile is rejected until all three
provider IDs are registered and available; the primary is never silently mapped
to the unrelated LKF build provider. The current Liqxanmod repository builds a
hybrid kernel from XanMod source plus Liquorix/Zen patches. Its current Debian installer installs packages and
updates initramfs/GRUB, while its CI currently uploads a `bzImage` artifact;
there is not yet a verified, side-by-side distributable package contract for
the three-way profile. Therefore the example remains `draft`, and the active
retention guard does not activate by default.

Run the standard-library unit tests with:

```sh
python -m unittest discover -s lkm/tests -v
```

A bootloader adapter and disposable-VM boot-failure tests remain separate
implementation gates. kexec is not a failed-boot recovery mechanism.
