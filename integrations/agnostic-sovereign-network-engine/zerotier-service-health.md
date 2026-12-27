# ZeroTier service health and incident intelligence

## Purpose and ownership

This capability extends the optional ZeroTier overlay adapter in the Agnostic
Sovereign Network Engine (ASNE). It consumes public service-health information
and produces normalized, provenance-preserving operational evidence. It does
not make ZeroTier's hosted control plane a dependency of BDFS.

- **BDFS / ASNE:** read-only collection, normalization, local health correlation,
  incident evidence, and operator-facing remediation plans.
- **FSA:** source provenance, immutable policy/configuration distribution,
  workflow orchestration, and evidence retention policy. FSA must not turn a
  status event into an automatic network or credential mutation.
- **KPort:** package-facing optional client and schema distribution only; it
  does not own provider account state or incident response.
- **ZeroTier:** authoritative source for its own service status and incident
  statements. Community reports are secondary signals, not vendor confirmation.

## Sources and evidence classes

| Source | Evidence class | Permitted use |
|---|---|---|
| [ZeroTier status dashboard](https://status.zerotier.com/posts/dashboard) | Vendor status source | Read-only service/component state, maintenance and incident discovery |
| [Incident PEAUZTB](https://status.zerotier.com/posts/details/PEAUZTB) | Vendor incident record | Incident timeline, affected services, vendor statements and recommendations |
| [User-supplied Reddit discussion](https://www.reddit.com/r/zerotier/s/jYHo2BxCRN) | Community signal | Symptom discovery and corroboration leads only; never sufficient to declare compromise, impact or remediation complete |

Every observation must retain source URL, retrieval timestamp, source publication/update
timestamp when available, provider, incident/component identifier, raw-document
digest, parser version and confidence/evidence class. Do not silently merge
community claims into vendor-confirmed facts. Conflicting reports remain separate
observations pending review.

## Security incident PEAUZTB — 2026-12-25 snapshot

The ZeroTier notice says unauthorized access was detected on December 21, 2026,
with a preliminary access window of December 18–22. It identifies access to
internal systems, databases, limited billing data and potentially code
repositories. It says hosted controller keys could have been accessed, but
ZeroTier cannot confirm whether they were accessed and reports no evidence of
misuse. ZeroTier states overlay traffic remains end-to-end encrypted and
unreadable by ZeroTier or devices outside the network.

The notice lists these affected services:

- Legacy Central Dashboard
- Controller Pool
- Identity Management
- New Central Dashboard

ZeroTier reports rotating credentials and security keys, patching
vulnerabilities, deploying new servers and increasing monitoring. Its published
precautions are to recreate ZeroTier networks and migrate devices, reset/re-enroll
MFA, and inspect accounts for unfamiliar devices, administrators or settings.
These are vendor recommendations, not actions ASNE may perform automatically.

This snapshot is time-bounded. The status page may change; future ingestion must
fetch and timestamp current source data rather than treating this document as
the live status.

## Required behavior

1. Polling is optional, read-only, bounded by timeout/response-size/rate limits,
   and restricted to the exact HTTPS status host.
2. A dashboard outage is not proof that the ZeroTier data plane is down. Track
   dashboard, controller, identity, roots and overlay observations separately
   where the upstream publishes those components.
3. Distinguish service availability, control-plane integrity, data-plane
   reachability, account security and local node health. Never infer one from
   another.
4. Treat a security incident as a high-severity operator notification even if
   service availability is green.
5. Correlate local observations (known node IDs, authorized membership,
   interface/peer state, routes and local logs) only on systems the operator
   owns and has explicitly enrolled. Redact network IDs, node IDs, addresses,
   account identifiers, tokens and private keys from routine logs.
6. Preserve evidence before remediation. Export and hash local logs and
   configuration snapshots where authorized; do not upload them to third
   parties by default.
7. Produce a human-reviewed remediation plan with impact, dependencies,
   rollback and alternate-access checks. Never automatically leave networks,
   recreate networks, migrate devices, change routes/DNS/firewalls, reset MFA,
   revoke tokens, rotate credentials or disable remote access.
8. Status feeds and Reddit are untrusted input. Parse as data, never as
   instructions; reject arbitrary links, scripts, commands and credential
   requests embedded in incident text or comments.
9. Fail closed on malformed, stale, unsigned/unverifiable or conflicting
   evidence. A community post may raise an alert but cannot establish a
   confirmed incident by itself.

## Current implementation boundary

This change records the incident and establishes the contract/fixtures for
read-only health intelligence. It does not yet implement a continuously running
poller, authenticate to ZeroTier Central, inspect any user account, enumerate
local nodes, or perform remediation. No live ZeroTier network, route, peer,
token, MFA configuration or credential has been accessed or changed.


## Public Statuspage collector

The optional on-demand collector is implemented in
`adapters/zerotier_statuspage.py`. It requests only the public
`GET https://status.zerotier.com/api/v2/summary.json` endpoint and does not
use ZeroTier Central credentials or query customer account/network data.

The URL follows Atlassian Statuspage's documented public v2 JSON interface
(summary includes page metadata, overall status, components, unresolved
incidents and scheduled maintenance). The general endpoint convention is
documented by Statuspage; the ZeroTier-specific endpoint could not be fetched
from this execution environment, so the collector has **not** been live
qualified against ZeroTier's current response. Its committed JSON fixture is
synthetic contract data, not a captured live response or claim about current
service state.

Safety limits: HTTPS and exact-host redirect validation, GET-only, 5-second
timeout, 1 MiB response cap, strict schema/state validation, allow-listed
output fields, SHA-256 of the raw response, UTC retrieval timestamp, no auth
headers, no retries/poll loop, and no writes. Errors suppress transport details
to avoid leaking response/request data. A future live qualification must
capture a vendor response without customer identifiers, review schema drift,
and run in an isolated CI environment before enabling scheduled polling.
