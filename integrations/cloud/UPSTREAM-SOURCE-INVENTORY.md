# ASCE upstream source inventory

This inventory records candidate roles, not an endorsement, dependency decision or production-readiness claim. Pin commits and revalidate upstream state before integration.

## Interested-Deving-1896 Nextcloud-related repositories

The current repository search for `nextcloud` returned the following names. The first group is directly suggestive of Nextcloud deployment, clients or extensions; the second group requires source inspection to confirm scope.

| Repository | Candidate role | Boundary / review |
|---|---|---|
| [Nextcloud-AutoInstaller](https://github.com/Interested-Deving-1896/Nextcloud-AutoInstaller) | Installation automation | Audit privileged install actions, distro support, secrets and idempotence |
| [All-In-One-NextCloud-Installer](https://github.com/Interested-Deving-1896/All-In-One-NextCloud-Installer) | Deployment automation | Treat as an independent installer; compare with official Nextcloud AIO and do not run automatically |
| [NextCloud-VM](https://github.com/Interested-Deving-1896/NextCloud-VM) | VM appliance candidate | Validate image provenance, update lifecycle and isolation |
| [nextcloud-inotify](https://github.com/Interested-Deving-1896/nextcloud-inotify) | Filesystem event integration | Events are hints; reconcile against authoritative server state |
| [nextcloud-tag-sync](https://github.com/Interested-Deving-1896/nextcloud-tag-sync) | Metadata synchronization | Define conflict, deletion and loop-prevention semantics |
| [nextcloud-cidgravity-app](https://github.com/Interested-Deving-1896/nextcloud-cidgravity-app) | Nextcloud app integration | Inspect app permissions and external-service behavior |
| [flysystem-nextcloud](https://github.com/Interested-Deving-1896/flysystem-nextcloud) | PHP filesystem adapter | Validate supported Flysystem and Nextcloud API versions |
| [laravel-nextcloud-fs](https://github.com/Interested-Deving-1896/laravel-nextcloud-fs) | Laravel filesystem adapter | Keep framework adapter separate from BDFS core |
| [usercontent.apps.nextcloud.com](https://github.com/Interested-Deving-1896/usercontent.apps.nextcloud.com) | Nextcloud app/content candidate | Inspect actual app identity and trust boundary |
| [files_snapshots](https://github.com/Interested-Deving-1896/files_snapshots) | Snapshot/restore candidate | Verify server-side semantics; do not equate with BTRFS snapshots |
| [files_fuse_mount](https://github.com/Interested-Deving-1896/files_fuse_mount) | Mount/filesystem integration | Audit FUSE permissions, caching and write consistency |
| [files_external_ipfs](https://github.com/Interested-Deving-1896/files_external_ipfs) | Nextcloud ↔ IPFS storage bridge | Review public/private content handling, pinning, credentials and deletion |
| [federated-virtual-filesystem](https://github.com/Interested-Deving-1896/federated-virtual-filesystem) | Federation/VFS research | Define authoritative metadata, conflict resolution and offline semantics |
| [appstore](https://github.com/Interested-Deving-1896/appstore) | Nextcloud app catalogue | Catalogue metadata is not proof of app safety |
| [registration](https://github.com/Interested-Deving-1896/registration) | Registration app | Identity and personal-data review required |
| [user_saml](https://github.com/Interested-Deving-1896/user_saml) | SAML identity integration | Preserve IdP/SP trust and signing-key validation |
| [user_oidc](https://github.com/Interested-Deving-1896/user_oidc) | OpenID Connect integration | Validate issuer, audience, redirect and token handling |
| [user_sql](https://github.com/Interested-Deving-1896/user_sql) | User backend | Database access and password-handling review required |
| [ldap_write_support](https://github.com/Interested-Deving-1896/ldap_write_support) | LDAP identity backend | Directory writes require explicit scoped authorization |
| [globalsiteselector](https://github.com/Interested-Deving-1896/globalsiteselector) | Multi-instance/site selection | Do not infer tenancy isolation |
| [circles](https://github.com/Interested-Deving-1896/circles) | Group/circle collaboration | Sharing membership is distinct from storage replication |
| [data_request](https://github.com/Interested-Deving-1896/data_request) | Data export/request workflow | Verify export completeness and privacy requirements |
| [home-suite-home](https://github.com/Interested-Deving-1896/home-suite-home) | Home/collaboration app candidate | Confirm relationship to Nextcloud before integration |
| [monthly_status_email](https://github.com/Interested-Deving-1896/monthly_status_email) | Notification/reporting | Notification adapter only; no storage authority |

## Spacedrive

- [Interested-Deving-1896/spacedrive](https://github.com/Interested-Deving-1896/spacedrive) is the user's fork of Spacedrive, a Rust-based cross-platform file manager built around a virtual distributed filesystem concept.
- Upstream README describes local-first organization across devices and storage locations and currently announces a pause in development beyond release 0.4.3 due to funding constraints.
- Candidate role: local index/catalogue and multi-device filesystem adapter, subject to exact fork delta, source pin, platform matrix, sync consistency, encryption and recovery review.
- Do not represent it as a cloud provider or assume its roadmap is active.

## Cluster Labs

- [cluster-labs/ipfscloud-web](https://github.com/cluster-labs/ipfscloud-web) was discovered in an organization-scoped repository search for cloud.
- Candidate role: user-interface/reference integration only until its API, backend, ownership, service status, license and security model are verified.
- The organization name does not establish that it operates a production cloud or storage service.

## IPFS ecosystem

The user supplied [ipfs](https://github.com/ipfs) and a fork [Interested-Deving-1896/awesome-ipfs](https://github.com/Interested-Deving-1896/awesome-ipfs). Relevant official repositories discovered include:

- [ipfs/kubo](https://github.com/ipfs/kubo): Go implementation/distribution of an IPFS node; candidate local node adapter.
- [ipfs/helia](https://github.com/ipfs/helia): JavaScript implementation/toolkit; candidate embedded/runtime adapter.
- [ipfs/boxo](https://github.com/ipfs/boxo): Go libraries used in IPFS implementations; library dependency candidate.
- [ipfs/specs](https://github.com/ipfs/specs): protocol/specification reference; use to validate protocol behavior.
- [ipfs/ipfs-webui](https://github.com/ipfs/ipfs-webui), [ipfs/ipfs-desktop](https://github.com/ipfs/ipfs-desktop), [ipfs/ipfs-companion](https://github.com/ipfs/ipfs-companion): operator-facing UI/client candidates.
- [ipfs/ipfs-docs](https://github.com/ipfs/ipfs-docs): documentation source.
- [ipfs/awesome-ipfs](https://github.com/ipfs/awesome-ipfs): community discovery catalogue, not a trusted dependency registry.

IPFS is a protocol/ecosystem, not a single storage provider. Persistence depends on pinning/replication and operator arrangements. Content addressing is not encryption or authorization. Public gateways and public DHT/provider records can disclose metadata. Pinning and unpinning are state-changing operations requiring explicit authorization.

## Source admission gates

For every candidate:
1. Record canonical upstream, fork parent, exact commit, license and local fork delta.
2. Identify maintainer activity, security policy, release cadence and known advisories.
3. Identify API/protocol versions and supported architectures/platforms.
4. Separate control plane, data plane, identity, encryption, metadata and storage responsibilities.
5. Define threat model, data classification, residency, backup, restore, deletion and exit behavior.
6. Run static analysis and isolated tests before building an adapter.
7. Keep all live accounts, credentials, uploads, downloads, federation and migrations disabled until separately approved.
