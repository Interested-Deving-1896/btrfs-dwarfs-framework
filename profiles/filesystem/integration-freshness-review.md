# BDFS integration freshness and compatibility review

**Audit date:** 2026-11-29  
**Parent repository:** `Interested-Deving-1896/btrfs-dwarfs-framework`  
**Parent snapshot:** `main` after PR #184, commit `b0cd0bf588bc05dfaafae7ca44bc1db4d9086814`  
**Purpose:** record the relationship between the 15 parent-repository gitlink pins and the configured projects' current default branches, distinguish configured mirrors/forks from canonical upstreams, and capture safety blockers before any pin update.

## Executive result

All 15 parent gitlinks were compared against the configured project's current default branch. **13 pins are behind; 2 are identical.** The ahead count is a Git ancestry comparison only. It is not a release, security, API/ABI, license, build, or BDFS-compatibility approval.

No submodule pin was changed. No submodule update, integration build, deployment, or live host operation was performed.

## GitHub-hosted integrations

These ten were compared against the current default branch of the configured GitHub upstream repository. Exact pinned SHAs are from the parent tree inventory documented in PR #183; heads and ahead counts were captured on 2026-11-29.

| Parent submodule | Configured upstream | Parent pin | Upstream `main` head | Ahead |
|---|---|---|---|---:|
| `integrations/devcontainers-spec` | `devcontainers/spec` | `c95ffeed1d059abfe9ffbe79762dc2fa4e7c2421` | `c95ffeed1d059abfe9ffbe79762dc2fa4e7c2421` | 0 |
| `integrations/devcontainers-features` | `devcontainers/features` | `8bd6ad7cbd5095dea611ef4bb901bb05d494917e` | `7f9695a36abd1aee2df3d2d70f4b50496a259db7` | 52 |
| `integrations/devcontainers-cli` | `devcontainers/cli` | `65f98a518a1f62355a08e6f38e9d6bfb9a0d8ac9` | `0d38c68a2132655de219062ec7859fbef94ff255` | 62 |
| `integrations/devcontainers-templates` | `devcontainers/templates` | `b364506648ae0ca14b8fe1a2ca3508f995acb101` | `21724ab04e0d7c580070c693f707105e33fc246c` | 15 |
| `integrations/devcontainers-images` | `devcontainers/images` | `31b61b521d55926d62c748b659f24ae71774c0e3` | `ee2bb7abb3ec6772d0289eca8dcaaa6762a23f8c` | 71 |
| `integrations/devcontainers-action` | `devcontainers/action` | `c40c27d8968de19aa7799e0b5d11d1b19621784b` | `9dfe5133d3b03e78807c84f0702fe536c1b67f1e` | 2 |
| `integrations/devcontainers-ci` | `devcontainers/ci` | `ec57048782339b3ffd4cd60975884e5a8a4795c9` | `00115d9fb3fc4a15dc9b460cce0af467b77dbe21` | 49 |
| `integrations/ostree-upstream` | `ostreedev/ostree` | `1d2b902b5513287355ad3322cb4027b67bb71b88` | `3d72f1d42bc5adef01b63d37f7bb29cc7a292599` | 213 |
| `integrations/bootc-upstream` | `bootc-dev/bootc` | `e0975251e7605771767482336a1840cd32f87ee1` | `f6f639e20594e3e4642dc760992fd58e1c78ecaf` | 466 |
| `integrations/incus-os-upstream` | `lxc/incus-os` | `386dfed0f333f9a6f500a9fe5d27679bca09825d` | `9b650146373bb869b6a7afbd9ab7c1c9ab29b2c9` | 1,155 |

## GitLab-hosted integrations

These five were compared against the current `main` branch of the GitLab project URL configured in the parent's `.gitmodules`. These are **configured-project comparisons**, not proof that the project head is the canonical upstream head.

| Parent submodule | Configured GitLab project | Parent pin | Project `main` head | Ahead |
|---|---|---|---|---:|
| `integrations/ashos` | `openos-project/linux-kernel_filesystem_deving/ashos` | `e408cedc5bec4fd3a5f52fb9ddf3296030415d14` | `f58b94b334d20290807184982c18050fa5b51be7` | 6 |
| `integrations/btr-fs-git` | `openos-project/linux-kernel_filesystem_deving/btr-fs-git` | `3f7f04efb175fbbe214f3b33a0ecca5af953fd9e` | same | 0 |
| `integrations/btrfs-assistant` | `openos-project/linux-kernel_filesystem_deving/btrfs-assistant` | `1740a8c7212ed26ac34dce4331d6eace6aeafa4a` | `6ebdb864b392e9761a69d5c10d524b019e577bbe` | 1 |
| `integrations/frzr-meta-root` | `openos-project/linux-kernel_filesystem_deving/frzr-meta-root` | `bf029f42606b53c7479515a78b707767b49bd01e` | `7e5d767a33ee8533454195db5cdfda9861748743` | 1 |
| `integrations/gitlab-enhanced` | `openos-project/git-management_deving/gitlab-enhanced` | `b61a6a0af21554fd138401e2ab21538248eaf0da` | `ca8b6c774341a51848566225f023edf80d8495ce` | 249 |

### Provenance distinctions

GitLab project metadata identifies:
- `ashos` as a mirror of `github.com/ashos/ashos`;
- `btr-fs-git` as imported from `github.com/koo5/BtrFsGit`;
- `btrfs-assistant` as a fork of `btrfs-assistant/btrfs-assistant`;
- `frzr-meta-root` as a project whose metadata does not identify a recognized license (this is not proof that no license file exists);
- `gitlab-enhanced` as the GitLab Enhanced monorepo.

Consequently, the GitLab `main` comparison is only a local configured-project freshness signal. Before treating a GitLab pin as behind canonical upstream, verify the fork/mirror relationship, fetch policy, and authoritative remote for that integration.

### Canonical upstream cross-checks

The configured-project comparisons above are not enough on their own. Additional origin checks established:

- **AshOS:** GitHub `ashos/ashos` current default-branch tip is exactly `e408cedc5bec4fd3a5f52fb9ddf3296030415d14`, which is also the BDFS parent pin. The six commits on the configured GitLab project are downstream additions, including the BDFS hook and GitLab CI/devcontainer work. Therefore the AshOS pin is current relative to the canonical GitHub upstream; the six-commit GitLab delta is a local integration divergence, not upstream lag.
- **Btrfs Assistant:** the canonical `btrfs-assistant/btrfs-assistant` GitLab project has `main` at `e60019d7ed7e2a278f9df8efa60ef6ba4c4f30b1`. Comparing the configured OpenOS fork's `main` (`6ebdb864b392e9761a69d5c10d524b019e577bbe`) to canonical `main` reports 63 upstream commits ahead. The configured fork's one-commit delta from the BDFS pin therefore does not mean the integration is current relative to upstream.
- **BTrFsGit:** GitHub `koo5/BtrFsGit` currently has `main` at `4135fa6a1006029b368a4911356d4b9157971037`. The BDFS pin `3f7f04efb175fbbe214f3b33a0ecca5af953fd9e` is the current OpenOS GitLab import project's `main`, but that SHA and its parent are not found in the GitHub upstream repository. There is no direct ancestry comparison between these histories; content-level provenance and delta review are required before a synchronization decision.
- **Frzr Meta Root:** the available project metadata did not establish a separate canonical upstream. Treat the configured GitLab project as the current authority only provisionally until its origin policy is documented.
- **GitLab Enhanced:** no separate canonical upstream was established in this review; the configured GitLab project is the integration source declared by `.gitmodules`.

The BTrFsGit pinned commit's GitLab metadata reports its latest pipeline as **failed** (pipeline `2479897013`). A subsequent job-list query returned no jobs, and the pipeline response reported no YAML error. The cause is unresolved; this is not evidence that a build/test job failed. CI diagnosis remains open.


## Compatibility and safety findings

### AshOS — pin update blocked by a snapshot-retention defect

The six-commit GitLab delta adds a BDFS demote-on-delete hook (`src/bdfs_hook.py`), CI changes, and devcontainer/security-scan setup. Static inspection found a potentially destructive failure path:

- `demote_snapshot()` returns false when BDFS is unavailable or archive creation fails (including timeout and non-zero exit).
- `patched_delete_node()` only prints a warning for false, then unconditionally calls the original snapshot deletion routine.
- Thus a failed archive can still be followed by deletion of the source snapshot. This contradicts the hook's stated guarantee that a BDFS failure cannot lose a snapshot.

A report was opened: [AshOS issue #1 — do not delete snapshots when BDFS demotion fails](https://gitlab.com/openos-project/linux-kernel_filesystem_deving/ashos/-/work_items/1).

The parent BDFS gitlink remains at `e408cedc5bec4fd3a5f52fb9ddf3296030415d14`, before this hook was added. This code is not currently included through the parent gitlink. Do not advance the pin until the failure path is changed to fail closed, the archive is verified, and negative/partial-failure tests pass.

### Btrfs Assistant and Frzr Meta Root

Each configured GitLab project is one commit ahead of the parent pin. The observed deltas are limited to repository-development support files:
- Btrfs Assistant: `.devcontainer/devcontainer.json`, `.gitignore`, and `.gitlab-ci.yml`.
- Frzr Meta Root: `.gitignore` and `.gitlab-ci.yml`.

This does not establish upstream parity, runtime compatibility, or that the current project branch is the desired canonical source. No pin changes recommended until their upstream lineage and CI/build expectations are confirmed.

### BTrFsGit

The configured GitLab project `main` is identical to the parent pin. Project metadata reports an import from `github.com/koo5/BtrFsGit` and AGPL-3.0. Verify whether GitHub remains the canonical upstream and whether the import is configured to track it before treating this as fully synchronized.

### GitLab Enhanced

The configured GitLab project's `main` is 249 commits ahead of the parent pin. The comparison includes 118 changed paths, including a new Incus-backed GARM runner-pool manager, Go modules, FSA API/CLI and scripts, numerous GitHub Actions workflows, book-engine files, dependency/origin documentation, and CI changes. This is a substantial integration delta, not a routine pointer refresh.

The parent BDFS Makefile and `userspace/CMakeLists.txt` consume this submodule for the GitLab Enhanced CLI, pin helper, Incus runner scripts/profiles, and configuration. The current BDFS pin therefore needs a consumer-specific compatibility review against the changed Go module/build contracts and the exact subset BDFS stages/installs. Do not blindly advance the submodule to the current `main`.

### GitLab Enhanced — pinned Go module graph needs a build reproduction

The parent BDFS consumers are explicit:
- Root `Makefile:77` includes `install-gitlab-enhanced` unconditionally in `make install`.
- `Makefile:114-124` builds `./tools/bdfs-pin-helper/` from inside the GitLab Enhanced submodule.
- `Makefile:128-138` builds `./cmd/gitlab-enhanced/` from that same submodule.
- `userspace/CMakeLists.txt:14` defaults `BUILD_GITLAB_ENHANCED` to OFF, while the top-level Makefile's install dependency still invokes the integration independently of that CMake option.
- The pinned submodule commit's `tools/bdfs-pin-helper/main.go` imports `gitlab.com/openos-project/git-management_deving/gitlab-enhanced/ipfs/dwarfs-pin`. The nested `ipfs/dwarfs-pin/go.mod` exists at the pinned commit, but the pinned root `go.mod` does not declare that nested module as a requirement or provide a local replace.
- The current GitLab Enhanced `main` root `go.mod` adds the explicit `require .../ipfs/dwarfs-pin v0.0.0` and `replace .../ipfs/dwarfs-pin => ./ipfs/dwarfs-pin` entries. The helper source and the Incus runner script/profile files inspected at the pinned and current heads were otherwise identical in the sampled paths.

This is a **probable module-resolution/build blocker at the BDFS-pinned revision**, based on the nested-module boundary and missing root requirement. A real `go build ./tools/bdfs-pin-helper/` reproduction against the pinned checkout has not yet been run, so do not state it as a confirmed build failure. Add a disposable CI build job against the exact gitlink SHA (and separately against any candidate update) before changing the pin. Also reconcile the install semantics: `make install` currently builds/installs the integration even though the CMake option defaults OFF; this is a real distinction between the top-level Makefile and direct CMake install paths and should be made explicit in user-facing build documentation.

## Pin-update gate

A pin may be advanced only after all of the following are recorded for that integration:

1. Canonical upstream and configured mirror/fork authority are established.
2. Candidate commit is selected by release/tag/branch policy, not just newest `main`.
3. License/provenance and security advisories are reviewed.
4. Parent consumers, imported APIs, CLI flags, Go/Python/CMake/build contracts and installed assets are compared.
5. Integration-specific tests/builds pass at the candidate commit in a disposable environment.
6. Parent BDFS CI validates the proposed gitlink change and rollback path.
7. The update is submitted as an isolated, reviewable PR.

## Scope and non-claims

This review records the parent pin inventory and branch ancestry comparisons. It is not a complete license/security audit, not a full transitive-submodule inventory, and not proof that all integration builds work. GitLab comparisons use the configured projects' `main` branches and must not be mistaken for canonical upstream comparisons where forks/imports are involved.

No gitlink was changed. No integration build or install was run. No host RootFS, BTRFS subvolume/snapshot, kernel module, bootloader, EFI/NVRAM, or live deployment state was accessed or modified.

## Nested and transitive submodule inventory

A recursive tree inspection was performed at each of the 15 parent gitlink pins (not merely by reading `.gitmodules`):

- The nine GitHub-hosted parent submodules other than OSTree contain no nested mode-160000 gitlinks.
- OSTree contains two nested gitlinks:
  - `libglnx` → `b415d046880d585e5161bf230590543adeea4fe6`, configured URL `https://github.com/GNOME/libglnx`. The upstream `master` head is `1dac8600aee2f52411478f5e77a0ccfef1850ba0`, 98 commits ahead.
  - `bsdiff` → `b817e9491cf7b8699c8462ef9e2657ca4ccd7667`, configured URL `https://github.com/mendsley/bsdiff`. This pin matches the current upstream `master` head.
- Four GitLab-hosted parent submodules other than GitLab Enhanced contain no nested mode-160000 gitlinks.
- GitLab Enhanced contains two nested gitlinks, `tools/linux2ipfs` and `utils/adblock-rust`; its `.gitmodules` declares 31 paths, but only those two have corresponding gitlink entries. The other 29 declarations are not present in the recursive tree at their declared paths (see GitLab Enhanced issue #1).

The GitLab Enhanced nested-child checks found:
- `utils/adblock-rust` pin `7bbf8c1b3ddecd9dd23f672a71cc3ae82e3db590` exists in `brave/adblock-rust`, has no nested gitlinks, and is 179 commits behind upstream `master` `c4fb340e097c2e261dd6db61bd0b646ad8076b66`.
- `tools/linux2ipfs` pin `a533b21d1167e3aae4c3cc0a0ab45abe95b76227` could not be resolved through the configured GitHub URL `Jorropo/linux2ipfs`; the repository's current `main` head is `e99b1919ce179957c00eec7221ec7eef47776f08`. Its nested tree therefore could not be inspected. Treat this as an unresolved fetchability/provenance blocker until the configured remote or pin is reconciled.

No additional nested gitlinks were found beneath the inspectable children (`libglnx`, `bsdiff`, and `adblock-rust`). This closes the recursive Git-tree inventory for the reachable first- and second-level gitlinks; it does not close package dependency graphs, build-time downloads, runtime fetches, or the unresolved `linux2ipfs` object.

