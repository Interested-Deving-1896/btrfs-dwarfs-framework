# BDFS repository source and consumer map — first evidence-backed pass

**Audit scope:** tracked repository paths on `main` at `ac7d0ec911b668c19b86445e5c00a4ae336fb8a5`  
**Status:** partial, read-only audit; not an exhaustive reference graph  
**Purpose:** establish ownership candidates and preserve build, package, submodule, test, and deployment contracts before any path migration.

## Guardrails

- This document concerns the **repository source tree**, not the installed target RootFS or BTRFS subvolume/snapshot topology.
- No source paths are moved, renamed, flattened, or rewritten by this audit.
- A directory name alone is not evidence of duplication or ownership.
- Build/install targets that touch the host, kernel modules, systemd, package managers, or privileged paths are not eligible for automatic DTE application.
- Recommendations below are provisional and must be checked against all imports, includes, workflow references, generated files, package manifests, scripts, and external consumers before migration.

## Evidence-backed ownership and consumer matrix

| Path / contract | Observed responsibility and evidence | Initial disposition | Confidence / remaining work |
|---|---|---|---|
| `kernel/` | Out-of-tree kernel module build. `kernel/Makefile` delegates to Kbuild using `KDIR`, `M=$(MDIR)`, and `modules`; install invokes `modules_install` and `depmod`; load/unload targets invoke `insmod` / `rmmod`. | Keep as kernel build boundary; never merge into userspace or generic source hierarchy. | High for build/install boundary. Audit Kbuild source/config/header consumers and workflow artifacts next. |
| `userspace/` | C11 CMake project; builds `bdfs_daemon` and `bdfs`; includes shared headers and installs daemon, CLI, service/config, man pages, and boot integration files. | Keep as C userspace build boundary. | High for declared targets. Need full CMake source/include graph and package staging verification. |
| `include/` | Shared include and UAPI paths are consumed by both kernel Makefile and userspace CMake configuration. | Keep shared interface ownership distinct from implementation trees. | High for direct consumers; enumerate all includes and ABI/version contracts. |
| `configs/` | CMake references `configs/bdfs_daemon.service.in` and `configs/bdfs.conf` as install inputs. | Keep distinct from `config/` until all consumers and ownership are mapped. | High for these two references; `config/` not yet classified. |
| `boot/` | CMake installs `boot/bdfs-image-update` and systemd unit/timer files. This is boot/update integration, not a generic FHS source directory. | Keep separate; treat install/activation as privileged deployment. | High for CMake references; audit boot workflow and runtime callers before any changes. |
| `doc/` | CMake installs `doc/bdfs.1` and `doc/bdfs_daemon.8` man pages. | Keep documentation source separate from generated docs and installed man-page destinations. | High for install references; inventory all documentation links. |
| `integrations/` | `.gitmodules` declares 15 gitlinks, all below this path: Frzr Meta Root, BtrFsGit, Btrfs Assistant, AshOS, GitLab Enhanced, Dev Containers components, OSTree, bootc, and Incus OS. Root Makefile explicitly consumes `integrations/gitlab-enhanced` and `integrations/btr-fs-git`. | Keep submodule boundaries and paths stable. Do not flatten or vendor-copy gitlinks as part of directory cleanup. | High for gitlink declarations and the two Makefile consumers; audit every gitlink consumer, checkout workflow, pin, and external reference. |
| `src/` + root `package.json` + `tsconfig.json` | Root package is `@openos-project/eggs-ai`; TypeScript compiles `src/` to `dist/`; package exports and CLI point into `dist/`; Node engine is >=18. Root Dockerfile copies and builds this package. | Treat as a separately versioned TypeScript application/package lifecycle within the monorepo. | High for package/build contract; audit all runtime imports, generated outputs, publishing and container contexts. |
| `test/` + `vitest.config.ts` | Vitest includes `test/**/*.test.ts`; CONTRIBUTING documents Eggs-AI tests under `test/`. | Keep as TypeScript/Vitest test root. | High for configured test discovery; verify CI invocation and test inventory. |
| `tests/unit/` | CMake unit tests compile C userspace sources and link C test executables; test paths are referenced by the CMake test project. | Keep distinct from TypeScript `test/`; they serve different languages/build systems. | High for CMake declarations; inspect parent CMake/CI wiring and test coverage. |
| `myclaw/` | A separately packaged TypeScript/oclif CLI: `myclaw/package.json` identifies `@sworddut/myclaw` (v0.3.2), a public upstream repository, `bin/run.js`, `dist/` output, Node >=20, and its own build/test/lint scripts; `myclaw/tsconfig.json` compiles `myclaw/src/`; it has its own smoke test and workflows. The root Eggs-AI runtime instead contains its own `src/engine/agent-loop.ts` and `src/engine/myclaw-bridge.ts`; the bridge adapts Eggs-AI tools/providers to a myclaw-compatible interface, and `test/engine.test.ts` tests that bridge. The inspected root runtime files do not import the nested `myclaw/` package. | Keep as a distinct nested package boundary and preserve its upstream provenance. Treat the root agent loop/bridge as a separate local integration implementation; do not claim the nested CLI package is a runtime dependency without direct import or process evidence. | High for separate package/build and local bridge; nested package execution linkage not established. |
| `config/` | Contains six root-level policy/config inputs (`defaults.yaml`, `local.yaml.example`, hardware template, AI badge JSON, workflow priority tiers and quota costs). Separately, `abstraction/config/loader.go` is a Go layered configuration loader whose documented resolution order reads `config/defaults.yaml`, `config/local.yaml`, optional `config/cloud.yaml`, then `GITLAB_ENHANCED_*` environment variables. | Keep distinct from `configs/`; classify as application/tooling configuration with a GitLab-Enhanced-oriented Go loader contract. Verify runtime working-directory assumptions and which files are consumed by each executable before moving anything. | High for the loader's declared paths and existing config inventory; runtime caller graph remains open. |
| `lkm/` | Embedded Python package with CLI, kernel manager, provider abstractions and package-manager backends (APT, APK, DNF, Nix, pacman, Portage, XBPS, Zypper). | Keep as a Python kernel lifecycle/discovery adapter boundary; map its relationship to the standalone LKM repository and kernel lifecycle contracts before consolidation. | High for language/package structure; external ownership and callers remain open. |
| `lfs/` | Go BDFS storage-lifecycle adapter for an LFS object store; documented operations call `bfg local_commit`, `bdfs demote`, and `bdfs snapshot prune`. It is explicitly adjacent to—not a replacement for—the LFS server. | Keep separate from LFS server implementations and from generic filesystem-tree operations; treat subprocess operations as lifecycle/deployment actions. | High for documented contract; inspect exact caller/config wiring and safety behavior. |
| `bandwidth/` + `ipfs/dwarfs-pin/` | Go bandwidth service handles proxy/compression, LFS dedup and artifact retention; `dwarfs-pin` streams DwarFS archives to Kubo via CAR/DAG import, pins the returned CID and stores path-to-CID metadata. Documented callers include `bandwidth/bdfs.go` and `lfs/adapters/bdfs/bdfs.go`. | Keep as distinct bandwidth/artifact-retention and IPFS pinning subsystems; preserve the shared pinner interface and caller contracts. | High for documented integration points; full Go module/build/test wiring remains open. |
| `abstraction/config/` + `cmd/gitlab-enhanced/` | Go configuration package and CLI command sources use GitLab-Enhanced module import paths; `cmd/gitlab-enhanced` commands import config, bandwidth, IPFS pinning and LFS adapters. | Treat as one connected GitLab-Enhanced integration surface, not as generic BDFS core code; verify repository/module provenance and submodule/source ownership before moving. | High for observed imports; module/build root still needs confirmation. |
| `packaging/` | Contains Eggs-AI desktop and systemd service metadata; CONTRIBUTING documents the service install path under `/etc/systemd/system/`. | Keep package/service metadata separate from BDFS kernel/userspace package install sources; service activation is privileged. | High for documented consumer; validate install script and package build integration. |
| `environments/` | Contains Go supervisor workspace snapshot/shutdown-hook code and a workspace Dockerfile that copies optional GitLab-Enhanced Incus profile files into `/usr/share/gitlab-enhanced/profiles/`. | Keep environment orchestration distinct from target RootFS profiles; map Docker build contexts and supervisor callers before migration. | High for observed file-level role; full runtime graph open. |
| `vendor/` | Contains vendored project trees including book-engine, infra-dashboard and unified-agnostic-api. | Preserve vendored boundaries, licenses and provenance; do not treat as ordinary first-party source or rewrite without upstream/provenance review. | High for tree inventory; per-vendor update policy remains open. |
| `proto/` + `bin/` | Root Dockerfile copies `proto/` and `bin/` into the runtime image; root TypeScript package has a CLI entrypoint. | Preserve these container/runtime paths until the image and package consumers are fully mapped. | High for Dockerfile copy contract. |
| `services/`, `fsa-api/`, `ci/`, `.github/workflows/`, `scripts/`, `tools/`, `cmd/`, `schemas/`, `profiles/`, `examples/`, `include/`, `vendor/` | Present in the tracked tree; path-specific ownership and all consumers are not yet exhaustively mapped in this pass. | Preserve; classify only after direct evidence is collected. | Open audit work; no inference from names alone. |

## Verified cross-boundary contracts

### Root Makefile and kernel deployment

The root Makefile delegates kernel compilation to `kernel/` and C userspace compilation to `userspace/`. Its install chain includes kernel installation, userspace installation, post-install operations, and optional integration installation. Kernel install invokes Kbuild's `modules_install`; post-install may invoke `depmod`, `mandb`, and `systemctl daemon-reload`. These are deployment operations, not safe repository-tree reconciliation.

### CMake install destinations

The userspace CMake configuration declares install destinations including `sbin`, `bin`, `lib/systemd/system`, `etc/bdfs`, and `share/man`. It also installs selected files sourced from `boot/`, `configs/`, and `doc/`. These source-to-package relationships must be retained in any future source-tree change. Package staging and live installation must remain separate.

### TypeScript package and container

The root TypeScript package compiles only `src/**/*` to `dist/`; `myclaw` is excluded from this root TypeScript compilation. The root Dockerfile installs production dependencies, copies `src/` into a builder stage, and copies `dist/`, `bin/`, and `proto/` into the runtime image. Therefore `src/`, `bin/`, and `proto/` have package/container consumers beyond their directory names.

### Test roots are not duplicates

The root Vitest config selects `test/**/*.test.ts`. Separately, `tests/unit/CMakeLists.txt` declares C unit-test executables and includes C sources from `userspace/`. These are independent test systems and must not be consolidated merely because their directory names are similar.

## Known documentation drift

The root README's embedded directory diagram describes paths that do not match the current tracked top-level tree (including historical `build/` and `workflows/` references). CONTRIBUTING describes the Eggs-AI layout, while root Makefile/CMake files describe the C/kernel product build. Documentation should be reconciled after consumer mapping; neither diagram is authoritative evidence for moving code.

## Next audit steps

1. Enumerate every tracked file and classify language/runtime, build/test/deploy lifecycle, generated/vendor/submodule status, and candidate owner.
2. Search all references to each candidate path across source imports/includes, CMake/Make, Go modules, package manifests, workflow YAML, scripts, docs, container files, and gitlinks.
3. Build a consumer graph with exact file/line evidence and identify public CLI, package, install, and submodule contracts.
4. Resolve the open `config/` vs `configs/` and `test/` vs `tests/` questions using consumer evidence, not naming.
5. Only then publish a proposed keep/consolidate/split/deprecate matrix and migration sequence with compatibility shims.
6. Separately design disposable-root staged application and rollback. It must reject host/live roots and remain test-only until safety tests and independent review pass.

## Explicit non-claims

This first pass is **not** a complete Phase 0 reference graph, does not certify package installation, does not admit Debian/Devuan/Ubuntu release profiles, does not verify kernel build profiles, and does not authorize or implement source moves or live system mutation.


## Additional evidence collected on `main` at `33f8741`

- The pre-extension recursive Git tree contained 678 entries and was not truncated. This count includes directories and gitlinks, not just files; the baseline has since advanced through the two source-map documentation merges.
- `myclaw/` is a separate Node/TypeScript oclif package with its own CLI, build, tests and workflows. The root Eggs-AI agent implementation is in `src/engine/agent-loop.ts` plus `src/engine/myclaw-bridge.ts`; tests exercise the bridge. The inspected root runtime uses a local myclaw-compatible adapter and does not establish a runtime import/process dependency on the nested `myclaw/` package.
- `config/` and `configs/` have distinct evidence-backed roles. `config/` contains policy and application configuration inputs; `abstraction/config/loader.go` documents layered `config/defaults.yaml`, local/cloud overlays and environment overrides. `configs/` contains BDFS service/timer/configuration files and is referenced by CMake install inputs. These directories must not be merged based on naming; confirm each loader's module root and runtime caller before migration.
- `lfs/adapters/bdfs/` is a storage lifecycle adapter for an LFS object store, not an LFS server. Its documented hooks call BFG and BDFS snapshot/demote operations. `ipfs/dwarfs-pin/` is a separate CAR-streaming Kubo pinning package; its README names the bandwidth and LFS adapter callers.
- `bandwidth/` and `ipfs/dwarfs-pin/` are connected by imports and documented caller relationships. Artifact eviction, LFS deduplication and archive pinning are distinct lifecycle concerns; none should be moved into generic FHE/DTE tree application.
- `lkm/` is an embedded Python package with multiple package-manager backends. It is a kernel lifecycle/discovery concern, not the same source boundary as `kernel/` (the Kbuild module) or `lfs/` (Git LFS storage lifecycle).
- `packaging/` holds Eggs-AI desktop/systemd metadata; `environments/` includes a Go supervisor and workspace Dockerfile; root Dockerfile copies `bin/` and `proto/` into the runtime image. Those are separate package/container contracts.
- `vendor/` contains several vendored projects (including book-engine, infra-dashboard and unified-agnostic-api); preserve provenance and licensing boundaries.

## Additional submodule and integration evidence

- `.gitmodules` declares 15 gitlinks, all beneath `integrations/`. The set includes Frzr Meta Root, BTrFsGit, Btrfs Assistant, AshOS, GitLab-Enhanced, seven Dev Containers repositories, OSTree, bootc and Incus OS. Record each checked-out gitlink SHA and inspect each upstream build/API contract before updating pins.
- The root Makefile's `submodule-init` target initializes only GitLab-Enhanced and BTrFsGit. Its install path builds `bdfs-pin-helper` and the GitLab-Enhanced CLI from the GitLab-Enhanced submodule, installs Incus runner scripts/profiles and default config from that submodule, and installs `bfg` from BTrFsGit.
- `userspace/CMakeLists.txt` exposes `BUILD_GITLAB_ENHANCED` (default OFF). When enabled, CMake may initialize the GitLab-Enhanced submodule, builds the CLI and pin helper from its root Go module, and stages its binaries, runner scripts/profiles and config. The Go module is in the submodule; `tools/bdfs-pin-helper/main.go` in the parent repository is documented as reference-only.
- `ci/runner-host-setup.md` separately documents privileged Incus runner setup and installation of executor scripts from the GitLab-Enhanced submodule. This is operational host setup documentation, not a safe automated FHE/DTE operation.

## Remaining Phase 0 gaps

This is still a partial map, not an exhaustive consumer graph. The canonical Go module/build root for GitLab Enhanced and its Go 1.25.0 toolchain contract are now established. Remaining work includes exhaustive callers and source-of-truth decisions for the parent Go overlays; complete `cmd/`, `fsa-api/`, `services/`, `ci/`, `scripts/`, `tools/`, `vendor/`, `schemas/`, `profiles/`, `examples/` and workflow references; all gitlink consumers and transitive pins; root and nested package lockfiles/publish contexts; CLI/API public contracts; and external references to paths. Do not move or consolidate source paths until these gaps are closed and the proposed migration has compatibility tests.


## Integration gitlink pin inventory

The following exact gitlink object IDs were read from the recursive Git tree for `main` at commit `ee282efd80040cd3e6165673178e1403432ff56d` (tree `9e6cff9fb9314e8190790bac6647841d43c1c282`). These are the commits pinned by this BDFS tree snapshot, not assertions that they are current upstream heads or compatible with one another.

| Submodule path | Pinned commit |
|---|---|
| `integrations/ashos` | `e408cedc5bec4fd3a5f52fb9ddf3296030415d14` |
| `integrations/bootc-upstream` | `e0975251e7605771767482336a1840cd32f87ee1` |
| `integrations/btr-fs-git` | `3f7f04efb175fbbe214f3b33a0ecca5af953fd9e` |
| `integrations/btrfs-assistant` | `1740a8c7212ed26ac34dce4331d6eace6aeafa4a` |
| `integrations/devcontainers-action` | `c40c27d8968de19aa7799e0b5d11d1b19621784b` |
| `integrations/devcontainers-ci` | `ec57048782339b3ffd4cd60975884e5a8a4795c9` |
| `integrations/devcontainers-cli` | `65f98a518a1f62355a08e6f38e9d6bfb9a0d8ac9` |
| `integrations/devcontainers-features` | `8bd6ad7cbd5095dea611ef4bb901bb05d494917e` |
| `integrations/devcontainers-images` | `31b61b521d55926d62c748b659f24ae71774c0e3` |
| `integrations/devcontainers-spec` | `c95ffeed1d059abfe9ffbe79762dc2fa4e7c2421` |
| `integrations/devcontainers-templates` | `b364506648ae0ca14b8fe1a2ca3508f995acb101` |
| `integrations/frzr-meta-root` | `bf029f42606b53c7479515a78b707767b49bd01e` |
| `integrations/gitlab-enhanced` | `b61a6a0af21554fd138401e2ab21538248eaf0da` |
| `integrations/incus-os-upstream` | `386dfed0f333f9a6f500a9fe5d27679bca09825d` |
| `integrations/ostree-upstream` | `1d2b902b5513287355ad3322cb4027b67bb71b88` |

This closes the inventory of parent-repository gitlink object IDs for this snapshot. It does not close upstream freshness, license/security review, compatibility testing, transitive submodule enumeration, or consumer mapping for every integration. Those require inspecting each referenced repository at its pinned commit and comparing it with the appropriate upstream release/branch policy. Do not update pins as part of the inventory exercise.


## GitHub-hosted upstream freshness comparison

Compared each GitHub-hosted submodule's pinned gitlink from the audited BDFS tree with that upstream repository's current default branch (`main`) using GitHub's commit comparison endpoint. Snapshot date: 2026-11-29. `ahead` means upstream `main` contains commits after the BDFS pin while the pin is an ancestor; it does not mean the new commits are safe or compatible to adopt.

| Submodule | Pinned commit | Upstream default branch head | Upstream commits ahead | Comparison |
|---|---|---|---:|---|
| `devcontainers/spec` | `c95ffeed1d059abfe9ffbe79762dc2fa4e7c2421` | `c95ffeed1d059abfe9ffbe79762dc2fa4e7c2421` | 0 | identical |
| `devcontainers/features` | `8bd6ad7cbd5095dea611ef4bb901bb05d494917e` | `7f9695a36abd1aee2df3d2d70f4b50496a259db7` | 52 | upstream ahead |
| `devcontainers/cli` | `65f98a518a1f62355a08e6f38e9d6bfb9a0d8ac9` | `0d38c68a2132655de219062ec7859fbef94ff255` | 62 | upstream ahead |
| `devcontainers/templates` | `b364506648ae0ca14b8fe1a2ca3508f995acb101` | `21724ab04e0d7c580070c693f707105e33fc246c` | 15 | upstream ahead |
| `devcontainers/images` | `31b61b521d55926d62c748b659f24ae71774c0e3` | `ee2bb7abb3ec6772d0289eca8dcaaa6762a23f8c` | 71 | upstream ahead |
| `devcontainers/action` | `c40c27d8968de19aa7799e0b5d11d1b19621784b` | `9dfe5133d3b03e78807c84f0702fe536c1b67f1e` | 2 | upstream ahead |
| `devcontainers/ci` | `ec57048782339b3ffd4cd60975884e5a8a4795c9` | `00115d9fb3fc4a15dc9b460cce0af467b77dbe21` | 49 | upstream ahead |
| `ostreedev/ostree` | `1d2b902b5513287355ad3322cb4027b67bb71b88` | `3d72f1d42bc5adef01b63d37f7bb29cc7a292599` | 213 | upstream ahead |
| `bootc-dev/bootc` | `e0975251e7605771767482336a1840cd32f87ee1` | `f6f639e20594e3e4642dc760992fd58e1c78ecaf` | 466 | upstream ahead |
| `lxc/incus-os` | `386dfed0f333f9a6f500a9fe5d27679bca09825d` | `9b650146373bb869b6a7afbd9ab7c1c9ab29b2c9` | 1,155 | upstream ahead |

Result: one of ten GitHub-hosted pins matches upstream `main`; nine are behind their upstream default branches by the counts shown. This comparison does not evaluate tags, release branches, security advisories, API/ABI changes, transitive dependencies or BDFS compatibility. The five GitLab-hosted integrations are compared below. Therefore **no submodule pins were updated**. Each candidate requires an integration-specific compatibility/build/test review and an intentional pin-update PR.

## GitLab-hosted upstream freshness comparison

Compared each GitLab-hosted integration gitlink with its configured GitLab project's current default branch (`main`) using GitLab's merge-base comparison. Snapshot date: 2026-11-29. `ahead` is the number of commits reachable from the project's `main` beyond the BDFS pin; it is not a compatibility or security assessment.

| Submodule | Pinned commit | GitLab `main` head | Commits ahead | Comparison |
|---|---|---|---:|---|
| `ashos` | `e408cedc5bec4fd3a5f52fb9ddf3296030415d14` | `f58b94b334d20290807184982c18050fa5b51be7` | 6 | upstream ahead |
| `btr-fs-git` | `3f7f04efb175fbbe214f3b33a0ecca5af953fd9e` | `3f7f04efb175fbbe214f3b33a0ecca5af953fd9e` | 0 | identical |
| `btrfs-assistant` | `1740a8c7212ed26ac34dce4331d6eace6aeafa4a` | `6ebdb864b392e9761a69d5c10d524b019e577bbe` | 1 | upstream ahead |
| `frzr-meta-root` | `bf029f42606b53c7479515a78b707767b49bd01e` | `7e5d767a33ee8533454195db5cdfda9861748743` | 1 | upstream ahead |
| `gitlab-enhanced` | `b61a6a0af21554fd138401e2ab21538248eaf0da` | `ca8b6c774341a51848566225f023edf80d8495ce` | 249 | upstream ahead |

Across all 15 parent gitlinks, two match their configured project's current default branch (Dev Containers Spec and BTrFsGit); thirteen are behind by the recorded ancestry counts. The `ashos` commits include a BDFS demote-on-delete hook, whose failure policy and deletion semantics require review before adoption. The GitLab Enhanced project has a separate open issue for 31 `.gitmodules` declarations versus two actual mode-160000 gitlinks and nested pin resolution. No pin update is implied or approved by freshness alone.


## Go module ownership and parent-level source overlays

A current recursive Git tree at `5a7ceaec530146261d0363c6fedd0a6b30b7df61` contains 18 tracked Go source files but **no parent-repository `go.mod` or `go.work`**. The parent root Makefile's Go integration targets run `go build` with the working directory set to `integrations/gitlab-enhanced`; the CMake option `BUILD_GITLAB_ENHANCED` does the same. At the pinned GitLab Enhanced gitlink (`b61a6a0af21554fd138401e2ab21538248eaf0da`), that submodule contains the canonical Go module declaration:

- module: `gitlab.com/openos-project/git-management_deving/gitlab-enhanced`
- Go directive: `1.25.0`
- canonical build root: `integrations/gitlab-enhanced/` (the gitlink), not the BDFS parent repository root.

The parent Makefile and CMake build contract now enforce Go >=1.25.0 when the GitLab Enhanced integration is requested, matching the pinned module's `go 1.25.0` directive. The Makefile exposes `check-go` and requires it before both Go integration build targets. CMake fails configuration when Go is missing, cannot execute, cannot be parsed, or is older than 1.25.0; the default `BUILD_GITLAB_ENHANCED=OFF` path is unchanged. PR #199 added CI regression tests using fake Go 1.24.0 and 1.25.0 executables, including an early CMake rejection test that fails before submodule initialization. This corrects the former >=1.21 documentation and silent-skip behavior without changing the gitlink pin.

The parent tree also contains Go paths that import the GitLab Enhanced module path but are not independently buildable from the BDFS parent as it has no Go module root:

| Parent path | Evidence / disposition |
|---|---|
| `abstraction/config/`, `bandwidth/`, `cmd/gitlab-enhanced/`, `ipfs/dwarfs-pin/`, `lfs/adapters/bdfs/` | Go source paths with imports under `gitlab.com/openos-project/git-management_deving/gitlab-enhanced/...`; no parent `go.mod` or `go.work`. Treat as integration-source overlays/reference copies until each path is reconciled with the canonical submodule and a build consumer is proven. |
| `ipfs/dwarfs-pin/pin.go` | Its Git blob ID matches the same file at the pinned GitLab Enhanced commit; this is an exact duplicate, not a separate module. |
| `cmd/gitlab-enhanced/cmd_lfs.go`, `cmd/gitlab-enhanced/cmd_bandwidth.go`, `abstraction/config/loader.go` | Corresponding paths exist in the pinned GitLab Enhanced module but have different Git blob IDs. They are divergent copies and must not be assumed to be synchronized or canonical. |
| `bandwidth/bdfs.go`, `lfs/adapters/bdfs/bdfs.go` | These parent paths are absent from the pinned GitLab Enhanced commit. They appear to be proposed BDFS adapter additions, but no parent Go module/build target currently compiles them. |
| `tools/bdfs-pin-helper/main.go` | Source comment explicitly says the canonical build lives in the GitLab Enhanced submodule and the parent copy is reference-only. |
| `integrations/tui/ai_client.go` | Source comment says to drop the file into an external eggs-gui TUI package; no BDFS Go module consumer is established. |
| `environments/supervisor/pkg/supervisor/` | Contains Go supervisor lifecycle files but no enclosing Go module manifest in the BDFS parent tree; runtime/build ownership remains unproven. |

This establishes an important separation: the BDFS parent is not a Go module simply because it tracks Go files. The actual GitLab Enhanced build is owned by the pinned submodule, while parent-level Go additions require an explicit source-of-truth decision, module/build integration, tests, and versioned dependency contract before they can be considered production code. Do not copy these files into the submodule or change gitlinks as part of this audit.

## Follow-up build and workflow findings

- The active `hw-detect-ci.yml` file was a KPort-specific workflow template whose expected `CPU_ARCH` output is not produced by the BDFS hardware-detection scripts. It was moved to `docs/workflow-templates/hw-detect-ci.yml.md` and removed from the active workflow directory; it must be adapted and tested against the BDFS script contract before activation.
- The active workflow set now retains current mainline CI, FHE-DTE, profile, and boot-image test coverage. The actionlint gate provisions pinned Go 1.25.0 before installing pinned actionlint.
- The ShellCheck warning baseline was remediated without lowering severity or adding blanket suppressions (PR #196). The CLI/daemon/UAPI source repair and Go toolchain contract are consolidated in PR #201 and are undergoing fresh mainline CI validation.


## Additional source/consumer boundaries verified on main at `7d46c41f43e19b406e06a3f941fe5c118a174500`

The recursive Git tree contains 692 entries (not truncated). This count includes tree entries and gitlinks, not just files. The following additional boundaries were checked directly against tracked files; they do not authorize source moves.

| Path / contract | Observed responsibility and consumers | Initial disposition / remaining work |
|---|---|---|
| `fsa-api/cli/fsa.sh` | Bash HTTP client for the FSA API. It dispatches workflow, repository, notification, quota, chain, skill, support-bundle and toggle requests to a running API server. It parses a compatibility `--direct` flag but does not implement direct GitHub transport; that behavior is separately tracked by issue #197. | Keep distinct from the Eggs-AI TypeScript CLI and the BDFS C `bdfs` CLI. Track direct transport independently; do not infer it works because the flag is accepted. |
| `fsa-api/server/fsa-start.sh` + `fsa-api/uaa/` | The server entrypoint sets `UAA_ROOT` and unconditionally sources `uaa/lib/log.sh`, `uaa/lib/shared.sh`, and `uaa/lib/routes.sh`; its route setup also expects UAA route configuration. At this audited commit, the recursive tracked tree contains only `fsa-api/uaa/.gitignore`, and `.gitmodules` declares no UAA gitlink. | This is an unresolved runtime dependency, not a complete server package in a clean checkout. Issue #202 records the exact missing-file evidence and requires an authoritative UAA source/revision or explicit provisioning contract before integration. Do not invent a dependency or claim the server starts. |
| `fsa-api/config/fsa-consumer.yml` + `fsa-api/scripts/scaffold-consumer.sh` | Defines an optional branded consumer API layer and scaffolds consumer route/config/adapter directories. This is separate from the FSA server's missing UAA base runtime. | Keep as an optional consumer extension/scaffolder; verify generated consumer route behavior only after the UAA dependency is resolved. |
| `scripts/` | A heterogeneous automation collection, not one BDFS subsystem. Evidence includes FSA control-plane helpers under `scripts/includes/` (managed-mode detection and authenticated GitHub API retry helpers), BDFS development workspace entrypoints (`bdfs-dev*.sh`), FHE/DTE validators/inventory/planner, Incus profile validation, and KPort cross-compilation/hardware helpers under `scripts/kport/`. | Keep the shared top-level path for now, but classify scripts by owning product and caller. KPort helpers explicitly identify KPort as source; FSA scripts should be mapped to their FSA consumers; BDFS scripts that mount, snapshot or deploy need separate safety contracts. Do not bulk-move or infer ownership from filenames. |
| `tools/autosnap/` | Standalone package-manager snapshot hook with a shell entrypoint, Python core, shared shell library, and BDFS/BTRFS backends. The wrapper prefers the Python core when available and otherwise sources the shell fallback. The BDFS backend calls the `bdfs` CLI/daemon and snapshot-prune lifecycle. | Keep as an operational tool boundary; its package-manager hooks and rollback/prune commands are not generic DTE operations. Package install and live snapshot behavior require separate tests and authorization. |
| `tools/homed/` | Contains a host identity-check script and systemd path/service/timer units. The units trigger the script when systemd-homed identity files change and periodically; the script can re-sign identity material and invoke `homectl`. | Keep separate from generic RootFS tree generation. This is privileged identity maintenance and must not be auto-applied or executed by FHE/DTE. |
| `tools/setup/bdfs-genfstab.sh` | Inspects a mounted BTRFS layout and generates fstab entries; defaults to inspecting `/`, with stdout/dry-run and explicit output/append modes. | Keep as a target-storage/setup utility, not a repository source-tree tool. Output-to-host-file and append modes require explicit target review. |
| `tools/workspace-health-check` | Checks a workspace path and queries `bdfs snapshot status` after workspace pause; used as a health gate by the workspace manager. | Keep as a workspace lifecycle health adapter, separate from the DTE read-only inventory command. |
| `ci/` | Holds the Incus privileged profile, runner configuration and host-setup instructions. The host guide requires privileged Incus containers, `/dev` passthrough, loop devices, BTRFS and FUSE for integration tests. | Keep as CI/runner infrastructure, not installed userspace source. Applying the profile or provisioning the runner is privileged and outside repository-tree planning. |
| `services/sync-in/` | Installer and launcher for the third-party Sync-in server. The scripts resolve/install a release binary and start it inside a development container, with user-local data and token configuration. | Treat as a devcontainer service integration, not as a BDFS daemon or FSA API service. Pinning, download integrity and runtime service lifecycle need their own review. |
| `vendor/` | Includes book-engine adapters/themes, infra-dashboard fragments and unified-agnostic-api vendor content. | Preserve upstream provenance, license and update boundaries. Do not treat vendored paths as first-party BDFS source or as a generic directory to rewrite. |
| `package.json`, `Dockerfile`, `bin/`, `proto/`, `src/`, `test/` | The root Node package is `@openos-project/eggs-ai`, publishes to the configured GitLab npm registry, compiles `src/` to `dist/`, and exposes the `eggs-ai` CLI plus an MCP entrypoint. The Dockerfile builds only the root TypeScript source and copies `dist/`, `bin/`, and `proto/` into the runtime image. Vitest selects `test/**/*.test.ts`. | Preserve as a separately versioned Eggs-AI package/container lifecycle. It is not the BDFS C userspace CLI or kernel package. Verify publishing and container contexts separately from BDFS FHE/DTE. |

### Explicit audit consequence

The top-level tree mixes several independently owned products and operational surfaces: BDFS kernel/userspace and storage tools, Eggs-AI, FSA API client/server scaffolding, KPort helper scripts, CI runner infrastructure, and vendored projects. The correct next step is a consumer graph keyed by actual build/install/runtime callers, not a global folder rename.

Issue #202 is open for the missing UAA runtime dependency. Issue #160 remains open for the full FHE/DTE source-consumer graph, including remaining callers, public interfaces, package/publish contexts and external path references. No source path was moved, no submodule pin changed, no server was started, and no host or BTRFS state was touched.
