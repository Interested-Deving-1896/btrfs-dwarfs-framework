# ASNE source admission notes — first pass

This is a discovery record, not a license grant or production approval. Revisions
remain unpinned until exact commits, dependency trees and complete license
notices are reviewed.

## Linode sources

| Supplied repository | GitHub relationship | Observed upstream | Observed license | Decision |
|---|---|---|---|---|
| `Interested-Deving-1896/linode-cli` | Fork; default branch `dev` | `linode/linode-cli` | BSD-3-Clause | Keep as a discovery fork; compare fork delta against upstream before reuse |
| `Interested-Deving-1896/linodefs` | Fork; default branch `master` | `displague/linodefs` | MIT | Research/reference only: its README explicitly says it does not work yet |

The first Linode adapter in ASNE is independently implemented as a small,
standard-library, read-only API client. It does not import either fork, run the
CLI, mount FUSE, or inherit their code. The observed license metadata is
recorded for triage only; it is not a substitute for reviewing every file and
dependency before packaging.

## Exact upstream candidates selected from the supplied organization roots

| Domain | Candidate | Default branch | GitHub license metadata | Admission |
|---|---|---|---|---|
| ZeroTier overlay client/core | [zerotier/ZeroTierOne](https://github.com/zerotier/ZeroTierOne) | `dev` | NOASSERTION | Source candidate; inspect embedded license files and third-party notices before use |
| Meshtastic Python client | [meshtastic/python](https://github.com/meshtastic/python) | `master` | GPL-3.0 | Candidate for optional client adapter; copyleft compatibility review required |
| Meshtastic device firmware | [meshtastic/firmware](https://github.com/meshtastic/firmware) | `develop` | GPL-3.0 | Firmware reference; not a BDFS runtime dependency |

These are distinct integration surfaces. ZeroTierOne is the overlay implementation;
Meshtastic Python is a client/API surface; Meshtastic firmware is device firmware.
ASNE must not conflate firmware flashing with host networking or client control.

## Remaining admission gates

- Fetch and pin exact reviewed commit SHAs (not moving branch names).
- Compare each user-owned fork with its upstream and document local-only changes.
- Review root and nested licenses, vendored code, dependencies, build scripts and
  release provenance.
- Produce SBOMs and vulnerability/license reports for any code selected for
  packaging.
- Keep ZeroTier and Meshtastic disabled until their adapter permissions,
  enrollment semantics, routing behavior and hardware boundaries are tested.
- No live accounts, radio hardware, peers, routes or provider resources were
  accessed or changed during this discovery pass.


## ZeroTier service-health evidence

Service-health monitoring is a separate operational evidence surface from
admitting the ZeroTier client source. The [ASNE ZeroTier service-health
contract](zerotier-service-health.md) records the public dashboard, incident
PEAUZTB and a user-supplied Reddit discussion with distinct evidence classes.
The incident record is a dated snapshot, not a current availability assertion.
Community discussion is unverified and cannot establish vendor facts or
authorize remediation.

The PEAUZTB notice is a security-relevant source-admission input: keep the
ZeroTier adapter disabled by default pending source/license/security review,
and require a human-reviewed threat assessment before any future hosted
controller integration. Do not infer that end-to-end encrypted overlay traffic
makes controller membership, account metadata or control-plane configuration
safe. No ZeroTier account or network was accessed as part of this review.
