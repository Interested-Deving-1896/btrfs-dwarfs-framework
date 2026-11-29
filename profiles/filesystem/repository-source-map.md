# BDFS repository source and consumer map — first evidence-backed pass

**Audit scope:** tracked repository paths on `main` at `f0965fc88ca3993fae7656f2eaa9bf4dc363c857`  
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
| `myclaw/` | A separate nested package/configuration area is present in the tracked tree; not enough evidence in this pass to define its ownership or relation to root Eggs-AI. | Preserve independently pending nested package and consumer inspection. | Low; inspect package manifest, lockfile, build config, workflows, and imports. |
| `config/` | Tracked alongside `configs/`; no sufficient consumer evidence gathered yet to establish whether it is runtime config, tooling config, or legacy. | No consolidation recommendation. | Low; search exact path references, loaders, workflows, docs, and package data. |
| `ci/`, `.github/workflows/`, `scripts/`, `tools/`, `services/`, `packaging/`, `lkm/`, `lfs/`, `cmd/`, `fsa-api/`, `environments/`, `abstraction/`, `bandwidth/`, `ipfs/`, `vendor/`, `bin/`, `proto/`, `schemas/`, `profiles/`, `examples/` | Present in the tracked tree, but this pass has not completed path-by-path consumer and ownership analysis for these areas. | Preserve; classify only after direct evidence is collected. | Open audit work. No inference from names alone. |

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
