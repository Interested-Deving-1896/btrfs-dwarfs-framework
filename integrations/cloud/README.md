# Agnostic Sovereign Cloud Engine (ASCE)

The Agnostic Sovereign Cloud Engine (ASCE) defines a provider-neutral BDFS contract for composing, qualifying and operating user-controlled cloud, self-hosted collaboration, federated file services, local-first storage and content-addressed storage.

"Sovereign" describes control over deployment, identity, encryption keys, data placement, replication policy, provider selection, retention and exit/export. It is not a claim that a deployment is automatically private, decentralized, durable, legally sovereign or interoperable.

## Responsibility boundaries

- **BDFS ASCE** owns target capability composition, policy evaluation, storage topology declarations, data-placement intent, local evidence and safe plan generation.
- **FSA** owns source admission, authorization, orchestration and cross-provider evidence correlation.
- **KPort** may package and deliver qualified components; it does not qualify a provider or grant access to user data.
- **Provider and protocol adapters** own their native APIs, authentication, quotas, consistency semantics, federation rules and failure behavior.
- **Nextcloud** is a collaboration/files platform and application ecosystem; it is not itself a universal object-store or IPFS gateway.
- **IPFS/Kubo/Helia/Boxo** provide content-addressed networking and implementation building blocks. IPFS content addressing does not itself guarantee persistence, confidentiality, access control, deletion or availability.
- **Spacedrive** is a local-first distributed file-management/VDFS candidate, not a managed cloud provider. Its upstream README currently states development beyond release 0.4.3 is paused; qualify exact source/release status before depending on it.
- **Cluster Labs** is treated as a candidate ecosystem only. The discovered `cluster-labs/ipfscloud-web` repository is a web project; no cloud service API or production storage guarantees are inferred from the organization name.

## Candidate source inventory

See [UPSTREAM-SOURCE-INVENTORY.md](UPSTREAM-SOURCE-INVENTORY.md). Candidate repositories are not automatically trusted, admitted, installed or enabled. Pin exact commits, review licenses and provenance, inspect security posture and test each adapter against a defined target before qualification.

The Interested-Deving-1896 Nextcloud-related repository search currently identifies these projects:

- `Nextcloud-AutoInstaller`, `All-In-One-NextCloud-Installer`, `NextCloud-VM`
- `nextcloud-inotify`, `nextcloud-tag-sync`, `nextcloud-cidgravity-app`
- `flysystem-nextcloud`, `laravel-nextcloud-fs`
- `usercontent.apps.nextcloud.com`, `files_snapshots`, `files_fuse_mount`, `files_external_ipfs`, `federated-virtual-filesystem`
- Nextcloud platform/app components: `appstore`, `registration`, `user_saml`, `user_oidc`, `user_sql`, `ldap_write_support`, `globalsiteselector`, `circles`, `data_request`, `home-suite-home`, `monthly_status_email`

This is a discovery snapshot, not a guarantee that every result is a direct Nextcloud integration. Each repository needs individual review before being assigned an adapter role.

## Capability model

Adapters declare capabilities such as:

- `files`, `folders`, `metadata`, `versioning`, `snapshots`, `sharing`
- `federation`, `sync`, `events`, `identity`, `authorization`
- `object_storage`, `content_addressing`, `pinning`, `replication`
- `local_index`, `offline_access`, `import_export`, `integrity_verification`

Capabilities are not interchangeable. For example, IPFS pinning is not equivalent to a Nextcloud retention policy; a content identifier is not an access-control token; federation is not backup; replication is not an independently verified backup.

## Security and data safety

- Default to plan-only; no provider account creation, OAuth consent, credential exchange, data upload/download, deletion, sharing, ACL changes, federation, pin/unpin, replication, migration or deployment occurs during planning.
- Use external secret references only. Never place OAuth tokens, passwords, private keys, recovery codes, encryption keys or signed URLs in manifests, logs, CI output or evidence artifacts.
- Require explicit authorization scoped to provider, account/tenant, operation, data scope, destination, retention and time window before any state-changing action.
- Never silently weaken end-to-end encryption, sharing permissions, retention, residency or deletion semantics.
- Preserve provider-native identity, encryption and access-control boundaries. Do not assume that a Nextcloud app password, OAuth token, IPFS key or Spacedrive device identity can be reused across providers.
- Treat public IPFS publication as potentially globally discoverable and durable. Do not publish private content or metadata without explicit, informed authorization and an approved encryption/access strategy.
- Deletion from a local index, provider, replica or IPFS pin set does not prove global erasure.
- Require integrity checks, provenance, recovery testing and independently controlled backups for production qualification.

## Qualification lifecycle

`declared → source-pinned → built → installed → endpoint-verified → protocol-validated → security-reviewed → interoperability-tested → recovery-tested → operator-authorized → qualified`

Qualification is scoped to adapter × capability × protocol/API version × provider deployment/version × target OS/release × architecture × storage backend × identity/security model. A repository being present, a container starting, or an endpoint responding does not make an adapter production-qualified.

## Current implementation status

The initial ASCE planner validates a target manifest and emits a deterministic, read-only plan. It deliberately does not connect to providers or perform data-plane/control-plane operations. Production adapters, live OAuth flows, data migration and deployment require separate implementation, sandbox evidence and explicit authorization.
