# BDFS Agnostic Accounts Management Engine

This integration registers the BDFS-owned AAME contract and its first offline implementation.

## Current contents

- Provider descriptor and non-secret account-link schemas live under schemas/.
- Synthetic provider and frontend inventory lives under examples/agnostic-accounts/.
- The deterministic read-only planner lives at scripts/agnostic-accounts-planner.py.
- Contract tests live at tests/test_agnostic_accounts_planner.py.
- Architecture and security boundaries are documented in DOCS/agnostic-accounts-management-engine.md.

## Ownership

BDFS owns provider-neutral account-link metadata and capability inventory. The local OS and each provider remain authoritative for identity, authentication, authorization, credentials and sessions. KDE applications are local frontend candidates; Nextcloud is a web frontend/provider ecosystem. Neither is trusted or enabled by registration alone.

## Current status

Offline contract/planner only. No live account discovery, login, OAuth, credential retrieval, session handling, provider API, sync, federation, account mutation or daemon/CLI wiring is enabled. Future bdfs accounts commands and daemon interfaces require a separate IPC/authentication/authorization audit and disposable integration tests.
