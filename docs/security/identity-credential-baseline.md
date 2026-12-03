# BDFS identity, credentials and verification baseline

Status: cross-engine security contract and implementation plan. This is not a certification of current integrations.

## Security architecture

BDFS hosts filesystem, storage, cloud, network, kernel, package and runtime integrations. Each engine must declare its trust boundary and must not inherit ambient authority merely because it runs inside BDFS. The BDFS core owns policy evaluation, capability grants, audit evidence and safe execution boundaries; provider adapters own protocol-specific authentication. FSA may orchestrate repository/workflow changes and correlate evidence, while UAAPI may expose explicitly authorized API operations. Neither becomes an implicit root of trust for BDFS.

## Identity and authorization

- Distinguish human operator, OS user, service identity, workload identity, device identity and provider account.
- Authenticate identity before authorization; authorize each operation against capability, resource, environment, tenant and risk.
- Default-deny privileged operations. Read-only inspection and planning are distinct from apply.
- Bind approvals to a specific plan digest, target, identity, expiry and one-time operation nonce.
- Do not infer trust from repository ownership, a successful API response, a running process, a device being present or an integration being installed.
- Enforce least privilege at both BDFS policy and provider credential layers; the narrower boundary wins.
- Require explicit authorization for filesystem mount/write, cloud mutation, route/DNS/firewall changes, package installation, kernel deployment, identity changes and destructive cleanup.

## Credential classes and storage

- Provider tokens, PATs, API keys, OAuth refresh tokens, SSH keys, signing keys, device credentials and recovery codes are distinct types with distinct lifecycle rules.
- Prefer workload identity or short-lived scoped tokens; use PATs only for compatibility cases with recorded owner, purpose, scope and expiry.
- Secret material belongs in a dedicated OS-backed secret store or hardware-backed key service when available. Never place secrets in BTRFS snapshots, DwarFS images, exported workspaces, build logs, command arguments, environment dumps, support bundles or Git.
- Secret references may be stored in declarative manifests; secret values may not.
- Secret access must be scoped to a single engine operation and released immediately afterward. Do not let one engine enumerate another engine's credentials.
- Encryption at rest does not replace access control, memory protection, rotation, revocation or backup-key recovery.
- Redact secrets before logs, evidence normalization, AI context, diagnostics and FSA synchronization.

## Verification and provenance

- Verify downloaded artifacts using pinned digests and authenticated signatures where available; distinguish checksum integrity from publisher authenticity.
- Verify source provenance, immutable revision, license and dependency/SBOM evidence before packaging.
- Verify provider identity, effective credential scope, audience, expiry and resource ownership before actions.
- Verify postconditions independently after every authorized mutation; capture rollback evidence and fail closed if verification is inconclusive.
- Device attestation, measured boot, package signatures and provider authentication are separate signals; none alone proves the entire system is trustworthy.
- Preserve an append-only, redacted audit trail with actor, engine, operation, target, plan digest, policy decision, approval, evidence references and result.

## Engine contract

Every engine must declare:
1. identity types accepted and trust anchors;
2. credential types and secret-provider interface;
3. required capabilities and resource scopes;
4. outbound destinations and protocols;
5. read/plan/apply/verify/rollback support;
6. data classification, retention and redaction behavior;
7. dependency and artifact verification strategy;
8. failure and recovery semantics.

An engine that cannot satisfy a required control must advertise the limitation and remain unavailable for that operation. No engine may bypass BDFS policy by calling a provider SDK or shell command directly.

## Filesystem-specific controls

- Secret paths must be excluded from snapshot/export by policy, not merely hidden from directory listings.
- Snapshot, clone, reflink, DwarFS export, archive, backup and restore paths must preserve secret labels and deny accidental secret replication.
- Mount helpers must use safe mount options, explicit targets, ownership checks and rollback; no auto-mount of untrusted remote content.
- Build and package outputs must not embed credentials, host-specific private paths or transient authentication state.
- Recovery and key rotation must be tested against disposable BDFS workspaces before production use.

## Shared FSA / UAAPI relationship

- FSA is the repository/workflow control-plane adapter and evidence orchestrator; it receives only the repository/provider scopes required by an approved task.
- UAAPI is an API surface, not an identity provider or secret vault. Exposed routes require their own authentication and capability authorization.
- BDFS is the runtime policy and storage boundary. It consumes short-lived, narrowly scoped credentials and verifies engine operations locally.
- Cross-project credentials are never shared by copying token values. Use separate identities, audience-bound short-lived credentials and explicit delegation records.

## Implementation sequence

1. Inventory BDFS engines, integrations, secrets, privileged commands and outbound network destinations.
2. Define shared identity, capability, credential-reference, approval, evidence and verification schemas.
3. Implement secret-provider and redaction interfaces in BDFS core, with mock providers and negative tests.
4. Add per-engine least-privilege declarations and enforce policy before execution.
5. Add artifact/source verification, SBOM/provenance checks and independent postcondition verification.
6. Add snapshot/export secret-exclusion tests and disposable-workspace recovery tests.
7. Integrate FSA and UAAPI through scoped, audience-bound identities only after their own enforcement gates pass.

## Non-goals

This contract does not authorize live credential collection, PAT creation, secret rotation, provider account changes, kernel installation, network changes or destructive filesystem operations. Those require separately scoped operator approval and a verified rollback path.