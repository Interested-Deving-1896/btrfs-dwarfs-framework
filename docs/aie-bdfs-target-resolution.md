# BDFS offline AIE target resolution

This contract slice connects BDFS environment ownership to the shared IES/AIE
OS-neutral target descriptor. The implementation is
`scripts/bdfs-aie-target-resolve.py`; its tests are
`tests/python/test_bdfs_aie_target_resolve.py`.

## Input contract

The request is a version-1 IES/AIE target descriptor. The catalog is a
version-1 object with an `environments` array. Each environment record must
carry:

- a unique `environment_id` and immutable SHA-256 `digest`;
- explicit `verified: true` and `available: true` states;
- exact OS/version, architecture, ABI, libc and BDFS userspace identity;
- declared execution modes and capabilities; and
- an image with an immutable SHA-256 fingerprint and format.

No compatibility is inferred from a distro name, repository, runner label,
host properties or mutable image alias. The resolver compares the requested
identity exactly and checks required capabilities as a subset of the
environment's declared capabilities.

## Decisions

- `resolved`: exactly one verified compatible environment exists. The
  result returns the unchanged target descriptor plus the environment digest
  and immutable image fingerprint.
- `unavailable`: no compatible verified environment exists. No descriptor
  is emitted for downstream admission.
- `ambiguous`: more than one environment matches. BDFS refuses to choose
  arbitrarily; catalog policy must disambiguate explicitly.
- `rejected`: malformed request/catalog data fails validation.

Every result has `side_effects: false`. The tool reads JSON only. It does not
probe or mutate the host, mount BTRFS/DwarFS/FUSE, import/export an image,
contact Incus, provision a guest, or clean up resources.

## Handoff and limits

FSA supplies immutable source/job identity. BDFS resolves a compatible
environment and emits its digest/image identity. IES/AIE must independently
validate the target descriptor and apply its fail-closed disposable admission
policy. This resolver does not enable live execution and does not replace
IES/AIE admission. The existing IES schema remains authoritative for the
target descriptor; this BDFS result envelope adds BDFS-owned environment
provenance without changing that schema.

The catalog must be produced by a separately verified BDFS environment/image
inventory. This PR intentionally does not manufacture catalog entries or
claim any OS environment or image is currently available. Missing evidence
means `unavailable`.
