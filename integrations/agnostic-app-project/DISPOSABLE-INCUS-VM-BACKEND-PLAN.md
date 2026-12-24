# Disposable Incus VM execution backend — implementation plan

## Status and safety boundary

This document defines the next implementation tranche for the Agnostic Application Project Engine. The current isolation-policy validator is plan-only: it validates declarations, does not contact Incus, does not create a VM, and does not attest host enforcement. No upstream project source may be built until the runtime backend and its evidence verifier pass the acceptance gates below.

The existing privileged BTRFS/FUSE container profile is permanently ineligible for untrusted application builds. Do not weaken, repurpose, or infer VM isolation from that profile.

## Recommended deployment model

Use a **dedicated, hardened Incus build host** (or a dedicated pool of such hosts) with a separate VM guest kernel for every build attempt. The host is infrastructure, not an ordinary CI job runner. The GitHub Actions runner, BDFS controller, and Incus daemon remain in the trusted control plane; untrusted source and build commands run only inside the VM guest.

The preferred trust split is:

1. **Trusted controller:** validates the manifest and source pin, resolves a pre-approved immutable guest image and toolchain, calculates the policy digest, and asks a narrow host-side broker to start one job.
2. **Host broker:** accepts only a structured, schema-validated job request. It creates a uniquely named VM from a pinned image, applies an allow-listed profile, verifies the effective instance configuration, enforces resource/network limits, attaches only immutable input and empty output media, starts the VM, collects evidence, and destroys it.
3. **Untrusted guest:** runs as a dedicated non-root account. It receives no Incus socket, CI token, host path, host device, signing key, package-publishing credential, or control-plane secret. It cannot call back into the host broker.
4. **Artifact verifier:** accepts output only after the VM is stopped/destroyed and the host broker has independently checked the output volume, file paths/types, size limits, hashes, and job binding. Artifacts remain quarantined.
5. **Attestation service:** signs a provenance statement only from trusted host-side evidence. The guest must never be able to create or sign its own trusted attestation.

Do not give a general CI runner unrestricted access to the Incus socket. Prefer a small broker API with a fixed operation set and per-job authorization. If the Incus socket must be used by a host service, keep it on the host and outside the guest.

## Host prerequisites and admission probe

Before enabling the backend, a host admission probe must collect and validate:

- Incus client/server versions and API compatibility;
- availability of VM instances and the selected VM driver/hypervisor;
- a pinned, verified VM image fingerprint and architecture;
- a dedicated storage pool with capacity and quotas;
- a dedicated isolated network with no route/NAT/uplink to production or the public internet;
- host kernel, hypervisor, firmware/microcode and security-update identity;
- effective Incus project, profile, instance and device configuration;
- absence of inherited privileged/nesting settings, host /dev passthrough, host filesystem mounts, runtime sockets, proxy credentials and CI secrets;
- resource quota and hard timeout enforcement;
- an independently tested destroy/cleanup path and stale-instance sweeper;
- audit logging and clock synchronization sufficient to bind events to a job ID.

A host that cannot prove any required item is **not admitted**. The backend must fail closed to plan-only mode. A successful CLI command or a policy JSON file alone is not host-enforcement evidence.

## VM construction requirements

- Create a fresh VM per job from a pinned image fingerprint; never reuse a mutable guest between untrusted builds.
- Use a dedicated Incus project and minimal profile. Do not inherit the BDFS privileged integration profile.
- Require a separate guest kernel. Containers, system containers, nested containers and host-kernel namespaces are not substitutes.
- Apply CPU, memory, disk, process, and wall-clock limits at the host/hypervisor boundary.
- Use a network with no uplink and verify effective routes and firewall policy from the host. Guest-side firewall configuration alone is insufficient.
- Supply source and dependencies as immutable, digest-verified input media or an equivalent read-only transfer mechanism. Acquire dependencies before entering the no-egress build phase.
- Supply a separate blank output volume. Never expose a writable host directory to the guest.
- Keep cloud-init/user-data free of secrets. Disable or tightly constrain guest agent channels; do not expose host control APIs through them.
- Run the adapter under a dedicated non-root UID with a minimal environment and no sudo/capabilities.
- Enforce adapter allow-listing in the trusted controller. Manifest values remain data and must never become shell fragments.
- Destroy the VM and its writable disks after output extraction; preserve only sanitized logs, evidence and quarantined output under retention policy.

A VM is not a perfect security boundary. Use patched host/hypervisor software, minimize exposed virtual devices, and treat host compromise as a security incident. High-risk workloads may require dedicated physical hosts or stronger hardware-backed isolation.

## Evidence and attestation contract

Emit a host-generated evidence record with at least:

- schema/version, unique job ID, repository and immutable source commit;
- manifest digest, adapter identifier/version, dependency lock digest;
- Incus server/client versions, host identity, VM driver, architecture;
- VM image fingerprint, effective profile/config digest, guest kernel identity;
- policy digest and measured resource/network configuration;
- input-media digests and output-volume identity;
- timestamps for create/start/stop/destroy and cleanup result;
- host-side verification results for no host mounts/devices/sockets/credentials and no egress route;
- output file inventory, file-type/path/size checks and SHA-256 digests;
- log bundle digest and any policy deviations;
- verifier version and final disposition.

Evidence must distinguish **declared**, **observed**, and **verified** values. A guest-reported value is not host verification. Missing, contradictory, or unverifiable evidence blocks attestation. Bind the final statement to the source commit, manifest, toolchain, VM image, policy, and artifact digests. Signing keys stay outside the guest and are available only to the trusted attestation service after verification.

## Failure handling

- Any failed preflight, configuration mismatch, network leak, unexpected device/mount/socket, resource-limit failure, timeout, broker error, or cleanup failure marks the job failed and artifacts untrusted.
- Attempt destruction through the host broker; if destruction cannot be confirmed, quarantine the host and block new jobs pending operator remediation.
- Never silently retry on the privileged container runner.
- Never reuse output from a failed or partially cleaned-up VM.
- Preserve bounded diagnostic evidence without retaining secrets or executing untrusted log content.
- Require a stale-instance sweeper and periodic cleanup drills.

## Delivery phases

### Phase 0 — infrastructure readiness (no untrusted build execution)
Provision a dedicated Incus VM-capable host, storage pool, isolated network, pinned guest image, broker identity and audit sink. Document ownership, patching, incident response and recovery. No credentials or host setup assumptions are to be invented in repository code.

### Phase 1 — host capability probe and broker
Implement a read-only probe and a narrow broker interface. Add fixture-driven tests for missing VM support, wrong image fingerprint, inherited privileged profile, host device/mount/socket leakage, egress-enabled network, quota gaps, and cleanup failure. Keep execution disabled by default.

### Phase 2 — disposable-VM lifecycle
Implement create/configure/verify/start/stop/export/destroy behind an explicit local integration-test gate. Use synthetic, harmless test payloads only. Verify from the host that the guest has no egress and no access to host control surfaces. Exercise crash, timeout and forced-cleanup cases.

### Phase 3 — artifact quarantine and evidence verifier
Implement host-side output extraction, path traversal/symlink/device rejection, size and file-type limits, digest calculation, evidence schema validation and negative tests. Do not sign attestations yet.

### Phase 4 — signed provenance and BDFS adapter
Only after independent review, connect the verified evidence to the BDFS build adapter and signing service. Execute a harmless fixture first, then a separately approved real project build. Keep outputs quarantined pending KPort verification.

### Phase 5 — KPort and FSA integration
KPort verifies the trusted attestation and independently tests package build/install/remove in a disposable root before package publication is considered. FSA remains proposal-only until source registration, dispatch and promotion gates are separately reviewed and explicitly approved.

## Acceptance gates

The backend is not production-eligible until all are true:

1. Host capability probe passes on the actual target host.
2. Effective VM configuration is inspected from the host, not inferred from requested config.
3. Adversarial tests demonstrate no host device, filesystem, socket, credential or control-plane exposure.
4. Host-side tests prove deny-egress behavior.
5. Resource and timeout limits are enforced outside the guest.
6. VM destruction is confirmed after success, failure, timeout and controller interruption.
7. Artifact extraction rejects unsafe paths, links, special files and oversized outputs.
8. Evidence verifier rejects missing, guest-only, stale, mismatched or tampered evidence.
9. A harmless end-to-end fixture passes and is independently reviewed.
10. A separate approval authorizes the first real upstream build.

Until all gates pass, the only valid result is a plan/admission report with execution disabled. This repository change does not provision infrastructure or claim that any host has passed these gates.
