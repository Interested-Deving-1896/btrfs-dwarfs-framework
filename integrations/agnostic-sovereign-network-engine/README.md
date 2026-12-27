# Agnostic Sovereign Network Engine (ASNE)

ASNE is an optional, provider-neutral BDFS integration for composing cloud infrastructure, overlay connectivity, edge delivery, decentralized content networks, distributed storage and network-security controls.

It is an **integration control plane and adapter framework**, not a replacement for the host network stack, a single VPN, or a claim that every listed project is interoperable. BDFS remains usable without ASNE and without external network access.

## Design principles

- **Provider-neutral core:** capability interfaces and normalized evidence belong to ASNE; Linode, Cloudflare, ZeroTier, Meshtastic, IPFS and other providers remain replaceable adapters.
- **Least privilege:** inventory and planning precede mutations. Provider credentials are injected at runtime through an approved secret provider and never persisted in source, logs, examples or filesystem snapshots.
- **Offline-first:** no network activity, enrollment, mounting, peer discovery or provisioning occurs merely because the integration is installed.
- **Explicit routing:** egress, DNS, routes, proxies, peers, radio settings and trust domains are independently declared and auditable.
- **Reversible operations:** every future mutating adapter must provide plan, preflight, apply, verify and rollback contracts, with bounded timeouts and idempotency.
- **Evidence, not assumptions:** a listed repository is a discovery input, not proof of compatibility, provenance, security, licensing or production readiness.

## Capability domains

| Domain | Initial project families | Intended boundary |
|---|---|---|
| Cloud control | `linodefs`, `linode-cli`, `edge-lke-gateway` | Provider adapter; read-only inventory first; infrastructure changes require explicit approval |
| Overlay connectivity | ZeroTier, Cloudflare WARP, Meshtastic | Independent opt-in transports; no implicit route takeover or mesh enrollment |
| Edge delivery | `Git-Worker-Mirror`, `ClaudeEarnSelf-runtime`, `edge-lke-gateway` | Cache, gateway and edge-runtime adapters kept separate from core routing |
| Defensive network security | `Cloudflare-Block` | Monitor/plan first; explicit thresholds, operator approval and rollback before enforcement |
| Decentralized content | `awesome-ipfs`, `radio-ipfs-ens`, `Akita-Meshtastic-IPFS-Plugin` | Content addressing and discovery; validate CID, signatures and provenance |
| Distributed storage and distribution | `linodefs`, `ipfscloud-web`, `alt-core`, `packhub`, `go-multiverse` | Optional storage/package adapters; no implicit trust or auto-mount |
| Intelligence and cryptographic services | `elizaos-plugin-edwin`, `orbis-go`, `chainlink`, `chain`, `TokenVault`, `AstrogenAI`, `HawkeyeAI`, `openlab-openos` | Isolated optional service adapters; never treated as routing, identity or trust roots by default |

The DBP repository is retained as a research reference for decentralized baseband processing, not as production networking code.

## Explicit exclusion

`Cloudflare-Bybass-CDP-Chromium` describes browser challenge/fingerprint evasion. It is recorded in the inventory for provenance and scope clarity but is **excluded from ASNE runtime, browser automation and network policy**. ASNE will support legitimate connectivity, authorized diagnostics and defensive controls—not bypassing third-party access controls.

## Planned adapter contract

A production adapter must expose, at minimum:

1. `describe`: static capability and version metadata without network access.
2. `inspect`: bounded, read-only inventory with normalized evidence and redaction.
3. `plan`: deterministic proposed changes, prerequisites, cost/risk and affected routes/resources.
4. `preflight`: authorization, credential scope, policy, reachability and rollback checks.
5. `apply`: explicit, idempotent mutation only after approval.
6. `verify`: independent postcondition checks.
7. `rollback`: bounded compensation with an auditable result.

Adapters must declare supported operations, required permissions, network destinations, data handling, failure modes, rate limits and whether they can operate offline. The engine must reject undeclared egress and fail closed when policy or evidence is incomplete.

## Safety and operational boundaries

- No default cloud provisioning, cluster deployment, DNS edits, firewall/WAF enforcement, WARP enrollment, ZeroTier joining, Meshtastic radio configuration, IPFS pinning, content publication, token movement or package installation.
- No secrets in configuration committed to Git. Do not print access tokens, private keys, peer credentials, customer data or raw provider responses.
- Do not route all host traffic through an overlay automatically. Route changes require an explicit scope, health checks and a tested recovery path.
- Mesh/radio adapters must respect local spectrum rules, device capabilities, bandwidth limits and store-and-forward constraints.
- IPFS content is not inherently trustworthy or confidential. Verify content identifiers, signatures, provenance and retention policy before consumption.
- Cloudflare WARP and ZeroTier are optional connectivity providers, not the engine's control plane or a requirement for BDFS.
- AI, oracle, blockchain and token projects are isolated service integrations; they do not gain authority to change network state.
- A source fork is not assumed to be synchronized with upstream. Pin reviewed commits and preserve original licenses before packaging.

## Source inventory and qualification

See [`source.lock.json`](source.lock.json). It records the user-supplied repositories, their intended roles and admission status. The inventory deliberately leaves revisions unpinned until each repository's canonical upstream, fork delta, license, dependencies and security posture have been reviewed.

The ZeroTier and Meshtastic URLs supplied identify organization roots rather than exact repository names; their concrete client, protocol and firmware repositories must be selected during source admission.

Current qualification is **inventory-only**. No adapter build, live network, provider account, radio, cloud resource or production deployment has been tested or changed. Do not interpret this initial integration scaffold as production-ready networking functionality.

## BDFS integration

ASNE is optional and isolated under `integrations/agnostic-sovereign-network-engine/`. It does not modify BDFS core networking, firewall, DNS, routing or mount behavior. Future implementation slices should add one adapter at a time behind contract tests and disposable test environments.

## ZeroTier service health and incident intelligence

ASNE's ZeroTier adapter has a separate, read-only service-health and incident-intelligence contract. It distinguishes vendor status from community reports, records incident provenance, and requires human review for remediation. The optional public Statuspage collector is on-demand only and remains unqualified against a live ZeroTier API response. See [ZeroTier service health](zerotier-service-health.md), the PEAUZTB incident fixture and the synthetic Statuspage contract fixture. No account or network changes are automated.
