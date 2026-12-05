# BDFS declared runtime-profile inventory

`scripts/bdfs-runtime-inventory.py` reads the existing distribution,
filesystem-hierarchy and kernel profile directories and validates each
manifest with the canonical `scripts/bdfs-validate-manifests.py` validator.
It joins distribution/filesystem profiles by their exact `profile_id` and
reports missing or conflicting pairs without silently reconciling them.

```sh
python3 scripts/bdfs-runtime-inventory.py --source-revision <immutable-commit>
```

This is a repository-profile inventory, not a live machine inventory. The
report remains partial. It marks Btrfs, DwarFS FUSE, BDFS kernel blend, runtime,
boot and Incus state as unknown/not-probed unless a separate qualified evidence
producer supplies those facts. It does not infer hardware or runtime support
from a manifest, package, source file or installed binary.

No provider APIs, credentials, host probes, mounts, runtime activation,
Incus provisioning, package operations or host mutations are performed.
