# Agnostic Incus Engine — BDFS adapter

## Purpose and ownership

BDFS will consume the provider-neutral Agnostic Incus Engine (AIE) contract for Incus discovery, planning, lifecycle, leases, cleanup and evidence. BDFS remains responsible for filesystem workspaces, BTRFS/DwarFS, FUSE, RootFS composition, image import/export and BDFS-specific integration tests.

The intended shared architecture is:

`Incus upstream → AIE core/contracts → FSA adapter + BDFS adapter`

FSA owns CI control-plane orchestration. BDFS owns its host/runtime and filesystem integration. The two adapters must conform to the same lifecycle and safety semantics; neither should fork a separate Incus client implementation.

## Existing BDFS capabilities

BDFS already has several Incus-related components:
- `ci/runner-host-setup.md` documents a self-hosted Incus runner and GitLab Enhanced custom executor.
- `ci/incus-profile-bdfs.yaml` defines a privileged profile for BTRFS loopback/FUSE integration tests.
- `integrations/incus-os/bdfs-incusos.sh` creates BDFS workspaces from IncusOS roots, exports DwarFS images and imports DwarFS archives into Incus.
- The GitLab Enhanced submodule supplies `runtime/incus/runner/{config,prepare,run,cleanup}.sh`.
- FSA's BDFS adapter already detects Incus as an import/status backend.

These are runtime building blocks, not a provider-neutral Incus engine. AIE should wrap their lifecycle boundary without absorbing BDFS filesystem-specific behavior.

## BDFS adapter responsibilities

1. Discover the configured Incus server, API version, project and supported capabilities.
2. Validate a declarative workload request before any side effect.
3. Select an explicitly configured runner class and profile.
4. Create a unique run-scoped instance in a dedicated project with bounded CPU, memory and disk quotas.
5. Mount only declared workspace/cache/artifact paths; never pass the host root or arbitrary host paths by default.
6. Execute BDFS tests through the existing custom executor.
7. Capture structured operation, instance, image fingerprint, profile, job and cleanup evidence.
8. Delete the instance and temporary resources on success, failure, cancellation, timeout and runner restart; reconcile orphan leases.
9. Report cleanup failure distinctly and retain enough non-secret evidence for operator intervention.

## Privilege classes

| Class | Intended workload | Default |
|---|---|---|
| `unprivileged` | Ordinary build, unit and package tests | Enabled where an isolated runner exists |
| `nested-container` | Tests requiring nested container operations | Explicit opt-in |
| `btrfs-fuse-privileged` | BTRFS loopback mounts and FUSE integration tests | Disabled until isolated host qualification |
| `host-maintenance` | Incus installation/init, host modules, storage/network changes | Operator-only; never a CI job capability |

The existing `bdfs-privileged` profile enables `security.privileged`, nesting and `/dev` passthrough. It must remain an explicit high-trust profile. It must not be selected from arbitrary pipeline variables or applied by automatic bootstrap. Host kernel module loading is a host operation and must be handled by the host administrator, not by an untrusted job.

## Request contract

A normalized request should contain:
- `request_id`: stable idempotency key (repository + pipeline/job/run identity).
- `provider`: `incus`.
- `server_id`: configured server identity; never a user-supplied arbitrary URL in an untrusted pipeline.
- `project`: dedicated CI project.
- `instance_type`: `container` or `virtual-machine`.
- `image_fingerprint`: immutable image identity; mutable aliases are discovery hints only.
- `profile_class`: allow-listed privilege class.
- `resources`: validated CPU, memory and disk limits.
- `workspace`: explicit source and mount declarations.
- `lease`: expiry and cleanup policy.
- `labels`: bounded metadata, not an authorization source.

The planner returns either a validated plan or structured rejection reasons. Planning must be side-effect free. Mutations require a separate execution call with an authorized host policy.

## Conformance and test requirements

- Unit tests for request schema, project isolation, profile allow-lists, resource bounds and path validation.
- Mock-provider tests for create/start/stop/delete, operation wait failures, retry idempotency and cleanup after partial creation.
- Lease-reconciliation tests for controller crashes and expired jobs.
- Evidence tests proving tokens, TLS keys and sensitive environment values are redacted.
- Integration tests for the existing custom executor and BDFS workspace/artifact handoff.
- Live tests against a dedicated disposable Incus host/project, never the developer's default remote.

## Source extraction and provenance

The planned AIE source inventory includes:
- [gh-actions-manager](https://github.com/Interested-Deving-1896/gh-actions-manager): Go Incus client, mTLS, project selection, ephemeral runner VM lifecycle and rollback.
- [setup-incus](https://github.com/Interested-Deving-1896/setup-incus): host installation/bootstrap and readiness checks.
- [incus-gha](https://github.com/Interested-Deving-1896/incus-gha): GitHub Actions recipes and build helpers.
- [incus-launch-vm-action](https://github.com/Interested-Deving-1896/incus-launch-vm-action): remote launch inputs, profile/project/target selection, snapshot/IP outputs and post-job cleanup.
- [my-gentoo-incus-scripts](https://github.com/Interested-Deving-1896/my-gentoo-incus-scripts): Gentoo image update/build and stable/testing workload selection.
- [incus-gentoo-github-pullrequest-tester](https://github.com/Interested-Deving-1896/incus-gentoo-github-pullrequest-tester): PR-triggered Gentoo test orchestration.
- [gentoo-incus](https://github.com/Interested-Deving-1896/gentoo-incus): Gentoo-specific Incus image/instance logic.

Before code is moved or vendored, record each repository's license, attribution obligations, dependency versions, immutable source commit, and tests. Keep source-specific adapters and maintainers' boundaries intact.

## Safety invariants

- No implicit installation, daemon initialization, project/profile creation, host network/storage mutation or instance creation.
- No remote endpoint or TLS trust bypass supplied by untrusted pipeline input.
- Dedicated project, run-scoped names, quotas, lease expiry and idempotent cleanup are mandatory for disposable workloads.
- Privileged execution and host device passthrough remain disabled unless a dedicated isolated host and policy explicitly authorize them.
- No fallback to a default/local production Incus remote when the configured disposable provider is unavailable.
- A cleanup failure is an explicit failed result with evidence, not a successful test run.
- All credentials are secret inputs and must be redacted from logs, instance metadata and artifacts.

## Qualification status

This is an adapter contract and integration plan. It does not install or initialize Incus, apply the privileged profile, connect to a host, or create/delete instances. Live lifecycle qualification requires an explicitly designated disposable Incus host and scoped credentials.

## References

- [Incus documentation](https://linuxcontainers.org/incus/docs/main/)
- [BDFS Incus runner setup](ci/runner-host-setup.md)
- [BDFS privileged profile](ci/incus-profile-bdfs.yaml)
- [BDFS IncusOS integration](integrations/incus-os/bdfs-incusos.sh)
- [FSA AIE contract](https://github.com/Interested-Deving-1896/fork-sync-all/blob/main/DOCS/agnostic-incus-engine.md)

## Shared contract implementation status (2026-12-05)

The common target and lifecycle conformance work is being developed in IES so FSA and BDFS adapters do not drift or create separate state machines.

- [IES PR #19](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/pull/19) defines the versioned OS-agnostic target descriptor, schema/validator and side-effect-free capability planner.
- [IES PR #20](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/pull/20) adds the deterministic in-memory lifecycle conformance fake.
- [IES PR #21](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/pull/21) adds restart/checkpoint behavior and secret redaction.
- [IES PR #22](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/pull/22) validates checkpoint invariants.
- [IES PR #23](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/pull/23) covers cancellation while cleanup is already failed.
- [IES PR #17](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/pull/17) and its provider/consumer work define a separate read-only runtime discovery/inspection contract. It is not the AIE image/test lifecycle API.

These are draft, unmerged changes. The AIE lifecycle implementation currently exercised is an in-memory fake, not a live Incus provider. This BDFS PR remains the adapter architecture slice; it does not yet implement the BDFS resolver/namespace source, Incus image import/export, execution adapter or cleanup backend.

BDFS must continue to report unavailable when the requested environment/userspace or verified Incus image artifact is not actually present. The existing privileged BTRFS/FUSE profile remains disabled by default and must not be selected by arbitrary pipeline metadata. The eventual BDFS adapter must use the shared IES target and lifecycle contracts, preserve BDFS workspace/filesystem/artifact ownership, and prove cleanup/readback against a designated disposable Incus host/project before operational enablement.


## Execution-provider topology clarification (2026-12-06)

BDFS is an **AIE execution/environment provider**, not merely a client that consumes an external Incus daemon. GitHub Actions runners are the complementary CI execution provider; Incus is the runtime substrate used when either provider selects an Incus-backed environment. IES/AIE supplies the shared contract and lifecycle semantics.

- **BDFS provider:** resolves and supplies OS-agnostic environments, userspaces, blended namespaces, verified build/test inputs, images and artifacts. BDFS owns environment compatibility, workspace/filesystem semantics, artifact provenance and result/artifact handoff.
- **FSA runner provider:** supplies ephemeral GitHub Actions execution capacity. FSA owns workflow/job admission, runner profile policy, queue/quota integration, placement and orchestration.
- **Incus adapter:** performs only the Incus lifecycle operations authorized by the selected provider's policy and AIE contract.
- **`gh-actions-manager`:** candidate Go implementation to assimilate into FSA's existing Runner Manager and queue/load-balancing foundations. Its current service receives queued GitHub `workflow_job` webhooks, verifies HMAC, requests a repository runner-registration token and creates an ephemeral Incus VM using a remote mTLS client and configured project. It is a starting point requiring hardening, not a production-qualified service.
- **`setup-incus`:** optional isolated-host bootstrap action. It currently removes LXD/Docker packages, deletes `docker0`, flushes nftables, installs Incus, edits systemd units and initializes Incus. It must not be run as a normal job step or implicitly against shared/production hosts.

Both repositories contain Apache-2.0 licensing (`setup-incus/LICENSE`; `gh-actions-manager/COPYING`). Preserve license notices and immutable source provenance. The `gh-actions-manager` example config contains an `archtecture` typo while the Go struct expects `architecture`; strict config/schema validation must catch this.

### Provider boundary requirements

1. BDFS environment resolution and artifact verification remain BDFS-owned. An AIE target must bind immutable source revision, environment/profile identity, blended-namespace digest, image fingerprint, architecture and artifact provenance.
2. FSA owns GitHub webhook admission, job identity, runner registration-token acquisition, runner pool placement and CI orchestration. Do not duplicate FSA's existing queue, quota governor, runner status or load balancer.
3. AIE owns shared target/job/lease/lifecycle/evidence/cleanup contracts. It does not erase provider-specific security domains or turn a runner into a BDFS environment.
4. Use unique job-scoped identities, bounded resources, dedicated Incus projects, approved images/profiles/networks/storage, lease expiry, cancellation, restart recovery and cleanup reconciliation.
5. Treat workflow labels and pipeline variables as untrusted requests, never authorization. Enforce repository/workflow/label/profile allowlists and resource limits before provisioning.
6. Keep GitHub registration tokens, Incus client keys and webhook secrets out of durable user-data, instance metadata, logs, manifests and artifacts.
7. Keep privileged BTRFS/FUSE, host device passthrough, host mounts and host maintenance disabled by default. Host bootstrap is a separate operator-authorized operation.
8. No default Incus remote fallback. If the configured disposable provider or verified BDFS environment is unavailable, fail closed with a precise unavailable/unsupported result.
9. Preserve cleanup-failed state and evidence until server readback confirms the resource is gone.

The current `setup-incus` action has host-wide networking/package side effects and needs an explicit isolated-host safety gate before consumption. The current `gh-actions-manager` supports amd64/arm64 runner binary mapping and provisions an Incus VM path; broader capability claims require implementation and conformance evidence.

### Qualification status

The topology and adapter contracts can be implemented and tested offline. Neither source project is yet qualified as a production AIE provider by this documentation. Live provisioning, runner routing and privileged BTRFS/FUSE execution remain gated on a designated disposable Incus host/project, scoped credentials, quotas and cleanup authority. The read-only IES `instances.inspect` API remains separate from AIE workload lifecycle.
