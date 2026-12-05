# BDFS parallel runtime and runtime chainload planner

This is the first offline implementation slice for BDFS #229 and #230. It
extends the existing BDFS tree inventory and reconciliation tooling rather
than creating another filesystem inventory. FSA remains the fleet control
plane; BDFS remains authoritative for runtime, workspace, storage, kernel,
boot and artifact facts.

## Runtime profiles

- `full-linux` requires Linux OS/kernel plus explicit `btrfs`,
  `dwarfs_fuse` and `bdfs_kernel_blend` capabilities.
- `userspace-fuse` requires `dwarfs_fuse` and cannot claim
  `bdfs_kernel_blend`. It does not imply Btrfs snapshots or subvolumes.
- `artifact-only` requires an artifact runtime and a SHA-256 digest. It
  makes no install, mount, boot or execute claim.

## Planner

Input is JSON matching
`schemas/bdfs/runtime-parallel-chainload-plan.schema.json`.

```sh
python3 scripts/bdfs-runtime-plan.py --input runtime-plan.json
```

Parallel runtimes must not share a writable-state identity unless both carry
the same explicit shared-state group and contract reference. Chainload edges
are userspace/runtime transitions only; they pin source/target revisions and
target artifact digest, require matching architecture/ABI/kernel family and
kernel ABI, and reject cycles or excessive hop depth.

Output always states `plan_only: true`, `activation_enabled: false`,
`host_mutation_enabled: false`, and
`incus_provisioning_enabled: false`. Kernel/bootloader/EFI/firmware changes,
mounts, runtime activation, Incus provisioning and cleanup are not performed.

## Tests

```sh
python3 -m unittest discover -s tests/python -p 'test_bdfs_runtime_plan.py'
```

Tests use synthetic descriptors and do not assert live hardware or runtime
support.
