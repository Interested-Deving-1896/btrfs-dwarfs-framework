# BDFS integration registry (initial pinned inventory)

This directory defines the BDFS-owned integration inventory contract. It records
local submodule identity and adapter ownership without copying FSA control-plane
routes or runtime implementation into BDFS.

## Authority split

- FSA Origins manifest: canonical upstream URL and source provenance.
- BDFS registry: BDFS-local integration path, adapter mapping, artifact role,
  compatibility evidence, license evidence and lifecycle.
- Git tree: immutable gitlink SHA currently pinned at each submodule path.
- BDFS adapter/routes: remain BDFS-owned and are not implemented by this contract PR.

The initial registry references the proposed FSA source manifest at immutable
commit `4d793ae75247f3222091c3c74e9c52e66fdc595b` and manifest blob
`f8d7bff084d9ae09ae102ca29c0d5f13e3bfa0fe` (FSA draft PR #1814). This is a
cross-PR dependency; it is not accepted until the FSA contract is reviewed and
merged. The reference is immutable and is not a live branch URL.

## Initial inventory status

All 15 current `integrations/` gitlinks are listed. Every entry is
`needs_review`. Adapter paths, SPDX license identifiers, supported platforms
and architectures are intentionally null/empty until evidence is reviewed.
The initial `upstream_source` role describes the observed submodule source
relationship only; it does not claim a working adapter or runnable artifact.

## Validation

Run:

```sh
python3 scripts/bdfs-validate-integration-registry.py --verify-gitlinks
python3 -m unittest tests/python/test_bdfs_integration_registry.py -v
```

The validator is offline and read-only. `--verify-gitlinks` compares every
registry entry with the checked-out Git tree using `git ls-tree`; it does not
initialize, fetch, or update submodules.

## Exclusions

No API route/adapter, import/publish/update/activation operation, submodule
pointer update, template propagation, mirror action, credentials, host mutation,
artifact publication, or deployment is included. Read-only API integration and
consumer propagation require later separate reviewed contracts and #1011
authorization.
