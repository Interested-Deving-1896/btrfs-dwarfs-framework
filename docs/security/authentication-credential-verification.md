# BDFS Authentication, Credential, and Verification Boundaries

## Status

This document defines the BDFS security boundary and a fail-closed migration
baseline. It does not claim that every daemon, CLI, installer, workflow, or
integration has already been migrated or independently security-certified.
The current token rotation workflow and script are deliberately disabled until
an approved broker and full consumer cutover verification exist.

## Ownership across FSA, UAAPI, and BDFS

- **FSA** owns source-control automation credentials: provider-specific
  credential metadata, least-privilege capability discovery, consumer
  inventories, renewal planning, forge adapters, and auditable secret-manager
  handoff. FSA must never place raw credentials in issue bodies, workflow
  inputs, artifacts, command-line arguments, generated reports, or source files.
- **UAAPI** owns provider-neutral authentication and authorization contracts:
  verified identity assertions, passkey/WebAuthn ceremonies, token-verifier
  adapters, endpoint policy, deny-by-default authorization, session and MFA
  evidence. A policy decision is not proof that the presented credential was
  cryptographically verified.
- **BDFS** owns local operating-system and storage authority: daemon/CLI
  peer authentication, user and group authorization, privileged operation
  boundaries, filesystem ownership, measured/verified artifacts, and host
  integration. BDFS consumes verified identity and capability evidence; it
  does not become a second PAT registry or credential issuer.

A Git provider token does not authorize local root operations. A passkey
authentication result does not grant filesystem or repository permissions by
itself. A successful CI check does not prove a deployed binary or filesystem
image is trusted.

## Credential classes and preferred mechanisms

1. For same-repository GitHub Actions operations, use a job-scoped
   GITHUB_TOKEN with an explicit minimal permissions map.
2. For cross-repository or organization automation, prefer a GitHub App
   installation token with narrowly selected repositories and permissions.
   Prefer OIDC federation for external services that support workload identity.
3. For GitLab, prefer short-lived job/project/group identity mechanisms where
   supported. Keep PATs and access tokens provider-specific; do not normalize
   materially different token types into one assumed permission model.
4. Personal access tokens are an exception, not the default. When a PAT is
   unavoidable, prefer fine-grained, resource-limited tokens, the minimum
   permissions, an explicit expiration, a named owner, documented consumers,
   and a renewal/revocation plan. Avoid classic PATs unless a documented
   provider limitation makes one necessary.
5. Human interactive authentication and machine-to-machine authentication
   must remain separate. Do not reuse a personal account's broad credentials
   as a service identity.

## Secret material rules

- Never accept a token, password, private key, recovery code, session cookie,
  or API secret as a workflow_dispatch input.
- Never echo credentials, include them in exception text, serialize them into
  JSON/YAML, place them in process arguments, attach them to issues, or store
  them in logs, caches, artifacts, manifests, source files, or BDFS blended
  namespaces.
- Resolve references through an approved secret manager at runtime. Pass the
  least possible material to the narrowest process and lifetime; clear
  references promptly and avoid shell tracing around secret-bearing commands.
- Masking is defense in depth, not a secret transport or proof that every
  transformed value will be redacted.
- Public-key credential material may be stored as appropriate. Private keys
  and refresh/access tokens require protected storage, access controls,
  rotation/revocation, and audit evidence.

## Authentication and authorization requirements

- Authenticate the caller at the boundary that receives the request. Do not
  trust user-supplied identity headers, request-body claims, repository names,
  environment variables, or an unverified JWT payload.
- For JWT/OIDC, validate signature against trusted issuer keys, an explicit
  algorithm allow-list, exact issuer and audience, key ID/key type, expiry,
  not-before and issued-at timestamps, nonce where applicable, and required
  subject/tenant binding. Reject none, algorithm substitution, token-chosen
  key URLs, unknown issuers, ambiguous audiences, stale keys, and malformed
  claims. Opaque tokens require provider-supported authenticated introspection;
  they must not be treated as JWTs.
- For passkeys, require trusted session binding, one-time short-lived
  challenges, exact RP ID/origin, user presence and user verification,
  tenant-scoped credential records, replay prevention, and atomic challenge
  consumption/counter updates. Recovery and credential removal must be
  separately authorized and audited.
- Authorization is deny-by-default and evaluates exact subject, action,
  resource, tenant, scopes, roles, MFA, and approval requirements. Explicit
  deny takes precedence. Unknown or stale evidence is not an allow.
- BDFS local privileged operations must additionally enforce OS permissions
  and narrowly scoped helper interfaces. A verified remote identity cannot
  bypass local authorization, root ownership, mount policy, or safety gates.

## Verification and evidence

For each security-sensitive operation, record non-secret evidence for:
identity source and issuer, credential reference (never its value), principal
and tenant, exact action/resource, permissions/scopes, MFA/approval state,
policy version, decision, timestamp, verifier version, and result. Do not log
raw bearer tokens, JWTs, cookies, session identifiers, private keys, or
unredacted provider responses.

A capability is supported only when a current authoritative check and a
negative/denial test both exist. Missing, stale, ambiguous, partial, or
provider-unavailable evidence is unknown or blocked, never healthy.

## Rotation and incident response

Credential renewal is a staged transaction, not a single secret overwrite:

1. Inventory every consumer and verify a separate bootstrap identity.
2. Prepare the replacement in the approved secret manager; validate identity,
   exact permissions, expiry, and target resources without printing the value.
3. Canary a single non-critical consumer and verify its expected positive and
   negative operations.
4. Cut over consumers in bounded groups, preserving an auditable old-to-new
   reference mapping.
5. Retain rollback capability until all consumers pass exact-scope verification.
6. Revoke the old credential only after cutover, then verify revocation and
   absence of residual consumers.
7. For suspected exposure, stop propagation, revoke via the provider's
   supported incident path, assess audit logs and dependent systems, and
   rotate affected credentials independently.

Never use the credential being rotated as the sole authority to rotate itself.

## Current implementation boundaries

- The unsafe BDFS token-input workflow and direct rotation script are blocked.
- No live tokens, PATs, Actions secrets, GitLab variables, account sessions, or
  private keys were read or modified.
- No token was created, rotated, propagated, or revoked.
- BDFS still needs a repository-wide consumer inventory and a security review
  of every daemon, CLI, setup, mount, update, mirror, and release entry point.
- UAAPI passkey and explicit authorization work remains preview until durable
  stores, production routes, token verification adapters, session lifecycle,
  account recovery, and deployment controls are wired and independently tested.
