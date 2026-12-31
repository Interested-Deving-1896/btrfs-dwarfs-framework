# ARPE disposable Incus VM qualification contract

## Status: offline contract and validator only

This change defines a fail-closed security envelope for a future BDFS-owned ARPE executor. It does not implement or activate an executor, run Incus, provision a VM, execute untrusted code, or authorize builds. Fixture digests are synthetic, not real image/helper identities.

The existing BDFS/GitLab Enhanced runner profile is a privileged Incus container with nesting, bridged networking and /dev passthrough. It is not an acceptable ARPE source-build executor. The incus-vm contract rejects container mode and requires an actual VM backed by an immutable image fingerprint.

## Required VM envelope

- Incus VM, ephemeral lifecycle; no container fallback.
- Immutable 64-character image fingerprint and independently pinned helper SHA-256.
- Non-root guest UID/GID.
- No guest network, injected secrets, privileged mode, nesting, unconfined mode or host devices.
- Exactly two data mounts: source read-only at /workspace/source, and the sole writable output mount at /workspace/output.
- Explicit CPU, memory, disk and wall-clock bounds.
- Timeout cancellation, VM deletion and independently verifiable cleanup attestation.
- Bind the VM job to exact BDFS job contract, KPort source manifest, recipe, toolchain and target identities.
- Quarantine output until BDFS independently verifies file set, digests, provenance and qualification.

## Enforcement requirements before activation

A JSON contract is not enforcement. Before promotion, a BDFS-owned runner must demonstrate that Incus and the guest enforce every property:

1. Pin the image by Incus fingerprint, verify the resolved instance image, and pin guest helpers by digest.
2. Create a VM, not a container, and verify effective expanded configuration before guest start.
3. Stage source/output in dedicated per-job storage; never mount /, /dev, the Incus socket, credentials or arbitrary host paths.
4. Enforce no-network at the VM device layer and verify the guest cannot reach host or external services.
5. Run the build as the declared non-root UID; inject no runner or forge credentials.
6. Enforce timeout, memory, disk and CPU bounds; cancellation must terminate the VM.
7. Delete VM and temporary storage on success, failure, timeout and cancellation; record an independently checked cleanup receipt.
8. Bind logs and outputs to immutable job ID and all input digests.
9. Independently verify output membership, sizes, hashes, SBOM/license/provenance and target qualification.
10. Keep BDFS namespace materialization as a separate authorized stage with postcondition verification.

## Validation

Run:
- python3 -m unittest tests.test_arpe_incus_vm_qualification -v
- python3 scripts/arpe_incus_vm_qualification.py fixtures/arpe-incus-vm-qualification-v1.json

Tests exercise only the policy validator with synthetic fixtures. They do not prove host/VM enforcement. No live executor, build, namespace mutation, signing, publication, deployment or mirror propagation is performed.
