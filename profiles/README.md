# BDFS FHE/DTE profiles

Profiles are declarative contracts, not instructions to modify the host.

- `filesystem/` describes an installed target RootFS hierarchy.
- `distribution/` describes distro release, architecture, package manager, image and package-staging conventions.
- `kernel/` will contain pinned upstream/downstream source and build profiles. A kernel profile is not declared supported until its source revision, architecture, toolchain and Kbuild fixture are pinned and tested.

The initial fixture is Debian 12 amd64 minimal. Devuan and Ubuntu profiles are next; each must state its own init-system and usr-merge policy rather than inheriting Debian assumptions. Additional desktop/server/container/immutable variants are separate profile IDs.

The Linux Kernel FHE schema is defined independently under schemas/bdfs/, but this initial fixture set intentionally does not claim a supported kernel build profile. A concrete kernel profile must pin an immutable source revision, architecture, Kconfig/config-fragment digest, toolchain, Kbuild output directory and module/artifact destinations before validation is enabled. Kernel builds are delegated to LKF; kernel lifecycle orchestration remains with LKM.\n\nThese profiles do not describe the BDFS Git source tree or BTRFS subvolume topology. Those have separate DTE root kinds and storage-specific contracts.
