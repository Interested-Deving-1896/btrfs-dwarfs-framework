# UltraSwitch / BDFS integration audit

**Audit date:** 2026-12-27  
**Scope:** upstream and downstream UltraSwitch repositories; BDFS integration PR #261; related IES, KIM, Calamares and System Settings migration contracts.  
**Disposition:** staging integration may continue as a clearly labelled development-only bridge. UltraSwitch execution and production migration must remain disabled.

## Executive findings

1. The upstream UltraSwitch repository and the downstream fork currently resolve to the same tree/commit, `3520a2ec0c94f94adc292db404c50a81aa48081b`. The fork has no downstream implementation delta.
2. The inspected Ubuntu 20.04 Python client does not compile. A Python compile check reports an `IndentationError`; further visible defects include undefined `answer1`, a list called as a function, and an invalid assignment expression. The project-language helper also contains malformed Python syntax. These files must be treated as prototype material, not executable migration software.
3. The inspected upstream tree contains no automated test suite or GitHub Actions workflow. Advertised operating-system/device combinations are not evidence of tested compatibility.
4. BDFS PR #261 implements only a local-directory-to-development-workspace staging wrapper. It does not invoke UltraSwitch, discover devices, create a portable migration bundle, transfer data, provision an IES guest, or restore data.
5. The wrapper's shell tests use a fake `bdfs-dev` executable. They validate argument flow and safety gates, not the real BDFS workspace creation implementation or a source-to-guest migration.
6. IES PR #25 defines a proposed registry entry and JSON message schema. It does not implement a service/API, backend adapter, provisioning, import, or restore.
7. KIM PR #15 and KDE Neon PR #40 define documentation/installer boundaries only. System Settings PR #1 adds category metadata/documentation. None is a working UltraSwitch migration UI or API client.

## Repository evidence

| Item | Observed state |
|---|---|
| Upstream | `seanpm2001/UltraSwitch`, GPL-3.0 |
| Downstream | `Interested-Deving-1896/UltraSwitch` |
| Upstream/fork tree | Both `3520a2ec0c94f94adc292db404c50a81aa48081b`; identical |
| Inspected client | `UltraSwitch/Client/Linux/Debian/Ubuntu/20.04/UltraSwitch_Ubuntu2004Client.py` |
| BDFS integration | [PR #261](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/pull/261), open/draft/unmerged |
| IES contract | [PR #25](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/pull/25), open/draft/unmerged |
| KIM documentation | [PR #15](https://github.com/Interested-Deving-1896/kapsule-incus-manager/pull/15), open/draft/unmerged |
| KIM KCM | [PR #16](https://github.com/Interested-Deving-1896/kapsule-incus-manager/pull/16), separate optional guest-management work |
| Calamares boundary | [KDE Neon PR #40](https://github.com/Interested-Deving-1896/kde-neon-editions/pull/40), open/draft/unmerged |
| System Settings category | [System Settings PR #1](https://github.com/Interested-Deving-1896/systemsettings/pull/1), open/draft/unmerged |

No UltraSwitch upstream or fork source was modified during this audit. The GPL-3.0 source has not been copied into the MIT-licensed BDFS repository. Any future code reuse or distribution must receive a deliberate license-compatibility review and preserve upstream attribution.

## BDFS PR #261 review

The wrapper has useful safeguards: explicit source and workspace name, dry-run default, explicit `--apply`, canonicalized source path, rejection of filesystem root, constrained workspace names, and no network/device/credential operations. Its tests verify dry-run does not invoke the helper and invalid inputs do not invoke the helper.

**Audit fix:** the original symlink check used `[[ -L "$source" ]]`. In Bash, a directory symlink with a trailing slash (including multiple trailing slashes) is followed for this test and can evade the check. The wrapper now strips trailing slashes before checking the source path, while preserving `/` for the separate filesystem-root rejection. Tests now cover the symlink path with no suffix, one trailing slash, and multiple trailing slashes, plus filesystem root. This is a defense-in-depth correction; the wrapper still canonicalizes the selected source before passing it to `bdfs-dev`.

The original wrapper also defaulted to a `bdfs-dev` command name that the repository does not install: the actual helper is `scripts/bdfs-dev.sh`. Unless users manually configured `BDFS_DEV_CMD`, the wrapper could not find its own bundled helper. The wrapper now resolves that repository helper by default and retains `BDFS_DEV_CMD` as an explicit override. A regression test runs a dry-run with the override unset, proving that the bundled helper is discoverable without executing a privileged create operation. The actual helper defaults to a BTRFS backend and stores state under `/var/lib/bdfs/dev`; therefore a real `--apply` test must be deliberately isolated and must not be run against a live host or user data.

The test harness otherwise mocks `bdfs-dev`. Before describing staging as end-to-end, add an isolated test against the real BDFS helper in a disposable workspace and verify source preservation, workspace contents/metadata, failure cleanup and repeat/idempotent behavior. Do not run that test against a user's live data or a privileged host environment.

## Cross-repository contract assessment

### Ownership

- **BDFS:** read-only discovery, explicit inventory, consistent snapshots, backup bundle creation, integrity verification, retention and recovery.
- **UltraSwitch:** optional adapter only after its protocol, code, license and security posture are reviewed. It must not become a second source of truth for inventory or guest lifecycle.
- **IES:** capability/compatibility reporting, guest lifecycle and backend-specific import/export adapters.
- **KIM:** common desktop/web/CLI experience and orchestration of the versioned service contract.
- **Calamares and System Settings:** thin clients; no direct Incus access or duplicate migration engine.

### Contract gaps before implementation

IES schema v1 is a useful transport-neutral starting point, but it is not yet a complete executable protocol. Before clients bind to it, specify and test: schema validation in CI; authenticated local IPC and authorization; immutable plan binding (including a plan digest or server-side immutable plan record); approval expiry/replay handling; idempotency and cancellation semantics; structured per-item outcomes; durable operation/report identifiers; error taxonomy; capability detail by backend, guest OS/version, architecture, image/firmware and storage; and version negotiation/deprecation behavior.

The approval message's plan ID/action set is a good start, but a client must not be able to widen approved actions or reuse stale approval against a changed plan. Fail closed on unknown schema versions, unknown capabilities and failed integrity checks.

## CI and review snapshot

- BDFS PR #261 is open/draft at head `d3ebad3d533fa05b0ec1d9bb6e6fdaa3ff1a7af0`. Its current-head CI, PR Automation and Labeler runs are queued; Validate Config is pending. No result is inferred from earlier runs.
- IES PR #25 is open/draft at head `e71cbac857a832205f6060953da419ded1ad0d2f`. This audit added Draft 2020-12 schema conformance tests for all six message kinds and negative cases, plus a dedicated GitHub Actions workflow. The current-head Validate Config, Test IES Python Runtime, PR Automation, Desktop Migration Contract and Vouch Check PR runs are queued; results are not yet known.
- KIM PR #15 remains open/draft and GitHub reports it as non-mergeable; its documentation is not an executable migration client.
- KIM PR #16's previously observed targeted KCM contract-test run passed, while its recorded broad Validate Config run failed in workflow-schema validation, validator unit tests and YAML lint. The optional KCM has not been verified in a KDE Frameworks 6 build environment.
- No independent reviews were present on the inspected BDFS #261, IES #25, KIM #15 or KIM #16 PRs.

## Required release gates

Do not mark UltraSwitch migration as available until all of the following exist and pass:

1. A supported, documented, versioned migration bundle format with ownership, ACL/xattr, symlink/hard-link, sparse-file and metadata semantics.
2. Encryption at rest and in transit, authenticated endpoints, key handling outside bundles, secret exclusion and signed integrity manifests.
3. Source/destination capability matrix with explicit OS, version, architecture, container/VM and image-format support.
4. Read-only discovery and reviewable per-item portability classification; no blind executable/system-state copying.
5. Snapshot consistency, capacity/conflict preview, explicit consent bound to an immutable plan, cancellation and resumability.
6. A mock IES backend and then one non-destructive Linux user-data export/import vertical slice with restore verification, failure injection and rollback/recovery tests.
7. KIM desktop/web/CLI parity and optional Calamares/System Settings clients against the same validated API.
8. Independent security/code review, license review, and isolated disposable-VM end-to-end tests.

Until those gates pass, keep all migration controls unavailable/disabled and describe the feature as **staging and contract work only**. Do not infer successful device migration from green wrapper tests or a successful CI run.
