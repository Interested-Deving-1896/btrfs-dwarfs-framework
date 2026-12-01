# BDFS integration registry contract

This directory defines a BDFS-owned, read-only inventory contract for integrations and upstream checkouts.

## Files

- `integration-manifest.schema.json` — JSON Schema 2020-12 contract.
- `integrations.json` — initial inventory of Git submodule checkouts present at base commit `8b7a168ae813ebf9e76a183446baae29c740d91d`.

## Ownership and authority

BDFS owns this registry, its adapter paths, and the decision to accept or update a pin. FSA Origins and UAAPI may provide source-discovery and transport metadata, but they do not write this registry or advance a Git submodule pointer.

The canonical upstream URL and exact 40-character revision are separate from the local checkout path and gitlink SHA. The initial inventory records the gitlink SHA as the candidate source revision because the submodule checkout is pinned to that commit; this is not proof that the URL is the authoritative upstream or that the commit's ancestry is trusted.

## Status semantics

The initial records are deliberately `inventory-only`, with license `unverified`, provenance `incomplete`, compatibility `unknown`, and validation `not-run`. Do not interpret their presence as approval, support, or a security attestation. Do not infer missing license/platform/architecture metadata.

BDFS adapters are distinct from upstream checkouts. For example, `integrations/incus-os-upstream` is an upstream source checkout while `integrations/incus-os` is the BDFS-owned adapter. Likewise, `integrations/ostree-upstream` and `integrations/ostree`, and `integrations/bootc-upstream` and `integrations/bootc`, have separate roles.

## Update policy

1. Discover source candidates from FSA Origins or other evidence without writing.
2. Verify canonical ownership, source URL, license, ancestry, exact commit and adapter ownership.
3. Propose a registry change and gitlink update in a reviewable pull request.
4. Validate the manifest and compare every checkout path and gitlink SHA against the repository tree.
5. Accept a new pin only after exact-head CI and human review pass.

Never force-reset a fork or update a submodule pin in place. Never run FSA Origins synchronization or template propagation as a side effect of registry validation.

## API boundary

A future BDFS-owned UAAPI consumer adapter may expose read-only list, inspect, validate, provenance, compatibility and status operations. FSA-API remains FSA's control plane. No endpoint in this initial contract authorizes imports, publication, activation, workspace mutation, host operations, secrets access, or source synchronization.


## BDFS-owned read-only API extension

The companion `integrations/fsa-api/` tree defines a BDFS-owned route manifest and adapters for the FSA Multi-API Engine. Its adapter root is `integrations/fsa-api`; route script paths are relative to that root. The endpoints expose inventory listing, record inspection, pin validation, provenance, compatibility and aggregate status. All operations are read-only. The extension is not enabled by the FSA template by default and must be explicitly opted in by a reviewed BDFS consumer configuration.
