# BDFS Agnostic Accounts Management Engine

## Purpose
AAME coordinates provider-neutral account metadata and frontend capability discovery across local devices, KDE application surfaces, Nextcloud web surfaces, cloud services and data-center services. It is a BDFS integration engine—not a replacement identity provider, credential manager, authorization service or provider account database.

## Frontend model
- KDE applications are local/on-device frontends across Desktop, Bigscreen, Mobile and Nano. Each app/surface requires its own compatibility evidence.
- Nextcloud is a local/web/remote web frontend and collaboration ecosystem. Its server and installed apps remain authoritative for the services they provide.
- BDFS AAME supplies common provider descriptors, non-secret account-link metadata, capability inventory and lifecycle planning.
- Local system identity, cloud identity and data-center directories remain distinct provider classes. Matching usernames or email addresses do not prove identity equivalence.

## Ownership
| Concern | Authority |
|---|---|
| System login and local authentication | Existing OS identity/authentication stack |
| Provider login, MFA and OAuth consent | Respective provider |
| Authorization | Existing BDFS authorization/policy authority and provider policy |
| Secrets and session material | Existing OS keyring or provider-managed secret store |
| Account-link metadata and capability inventory | BDFS AAME |
| Cross-repository orchestration | FSA |
| Typed API transport | UAAPI, without independent authorization authority |
| Local application UX | KDE applications |
| Web/remote collaboration UX | Nextcloud |

AAME stores opaque references to protected secret/session stores only. It never ingests passwords, OAuth tokens, refresh tokens, cookies, private keys, MFA material or bearer credentials. Account links are explicit and reversible; there is no automatic merge based on display name, email address or username.

## BDFS integration points
- userspace/cli: future bdfs accounts inspect/plan/validate commands; this slice does not alter the production CLI.
- userspace/daemon: future read-only service boundary after IPC/authentication/authorization audit; no daemon endpoint is added.
- tools: planner, schemas, fixtures and offline tests.
- ci: dedicated contract workflow.
- configs: future administrator-owned provider allowlists and policy references; no active config is written.
- environments: frontend/provider capability profiles only after compatibility is evidenced.
- integrations/btr-fs-git and integrations/btrfs-assistant: optional local BTRFS workflow/UI integrations, not identity authorities or credential stores.

## Nextcloud and KDE strategy
1. Inventory each KDE application by platform/surface and its actual account/authentication integration points.
2. Inventory All-In-One-NextCloud-Installer deployment outputs and supported Nextcloud apps/services; pin immutable source revisions and preserve provenance.
3. Model Nextcloud capabilities only where the corresponding app and protocol are verified (for example files, calendar or contacts).
4. Use provider-supported authentication flows and OS/provider secret stores; never proxy passwords or tokens through AAME.
5. Preserve local-first operation when remote Nextcloud connectivity is absent; report remote capabilities unavailable.
6. Add adapters incrementally with offline contracts and disposable integration tests.

A KDE app is not assumed to support Nextcloud SSO or an API merely because it appears in the KDE application catalogue. Bigscreen, Mobile and Nano require per-app evidence.

## Initial executable slice
scripts/agnostic-accounts-planner.py validates synthetic provider/link/frontend inventories and emits a deterministic read-only plan. It has no network, shell, credential, login, account-link, session, federation or provider-write capability. blocked providers are denied; other providers are inspect-only, never executed. The sample KDE and Nextcloud providers remain unverified.

## Qualification
discovered → reviewed → qualified → enabled is an evidence lifecycle, not automatic trust. Provider trust, frontend compatibility, authentication method, authorization scope, credential-store reference and service capability are qualified independently.

## Validation
Run: python3 -m unittest discover -s tests -p 'test_agnostic_accounts_*.py' -v
and: python3 scripts/agnostic-accounts-planner.py examples/agnostic-accounts/providers.json

Tests do not access live accounts, credentials, identity databases, KDE sessions, Nextcloud servers or remote services.
