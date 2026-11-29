# BDFS FHE/DTE profiles

Profiles are declarative contracts, not instructions to modify the host.

- `filesystem/` describes an installed target RootFS hierarchy.
- `distribution/` describes distro release, architecture, package manager, image and package-staging conventions.
- `kernel/` will contain pinned upstream/downstream source and build profiles. A kernel profile is not declared supported until its source revision, architecture, toolchain and Kbuild fixture are pinned and tested.

The initial fixture is Debian 12 amd64 minimal. Devuan and Ubuntu profiles are next; each must state its own init-system and usr-merge policy rather than inheriting Debian assumptions. Additional desktop/server/container/immutable variants are separate profile IDs.

The Linux Kernel FHE schema is defined independently under schemas/bdfs/, but this initial fixture set intentionally does not claim a supported kernel build profile. A concrete kernel profile must pin an immutable source revision, architecture, Kconfig/config-fragment digest, toolchain, Kbuild output directory and module/artifact destinations before validation is enabled. Kernel builds are delegated to LKF; kernel lifecycle orchestration remains with LKM.\n\nThese profiles do not describe the BDFS Git source tree or BTRFS subvolume topology. Those have separate DTE root kinds and storage-specific contracts.

## Profile admission matrix

A profile file passing JSON Schema validation means its declaration is structurally valid; it does not by itself prove that a distro image, package set, RootFS or kernel can be built or booted.

| Target | Profile state | Admission evidence still required |
|---|---|---|
| Debian 12 amd64 minimal | Initial schema fixture | RootFS build and package-staging integration tests |
| Debian 13 | Planned | Release-specific package, init-system and usr-merge verification |
| Devuan supported releases | Planned | Per-release init-system, package and usr-merge verification |
| Ubuntu 22.04 / 24.04 / 26.04 | Planned | Per-release package, init-system and usr-merge verification |
| Desktop, server/cloud, Incus and immutable variants | Planned separately | Variant-specific package, image and runtime acceptance tests |

Do not infer one release's init-system or usr-merge policy from another distribution. Each concrete profile must record the verified release/codename, architecture, deployment type, package manager, init system, usr-merge state and RootFS profile ID. Kernel build support remains a separate admission track and requires a pinned source revision, architecture, toolchain, Kconfig digest and successful Kbuild artifact validation.
