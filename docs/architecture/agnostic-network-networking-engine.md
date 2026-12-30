# Agnostic Network & Networking Engine (ANNE)

**Status:** proposed foundation / offline contract stage  
**Engine ID:** `bdfs.anne`  
**Default posture:** read-only discovery; providers disabled until explicitly configured  
**Scope:** host and guest network inventory, provider adapters, diagnostics, network-service lifecycle contracts, alternative transports, radio hardware, and opt-in wireless sensing.

## Purpose

ANNE provides BDFS with one provider-neutral architecture for understanding and, only under explicit authorization, managing networking across Linux hosts, Incus guests, containers, embedded devices, and supported radio platforms. It separates conventional network administration from alternative transport stacks, hardware/firmware providers, and wireless sensing.

The initial implementation in this change is deliberately limited to versioned JSON contracts, source mapping, documentation, and synthetic offline tests. It does not scan interfaces, connect to daemons, alter network state, load drivers, flash firmware, start services, or collect CSI.

## Architectural domains

| Domain | Responsibilities | Candidate source foundations |
|---|---|---|
| Inventory & diagnostics | Interfaces, links, addresses, routes, DNS configuration, link state, reachability evidence, topology snapshots | BDFS existing host inventory; Linux netlink / rtnetlink and standard user-space tooling (future adapters) |
| Wi-Fi connection management | Scan/connect/disconnect, saved-network references, radio state, access-point selection | ewc; mtk-wifi-manager |
| Access point & hotspot | AP lifecycle, DHCP/DNS forwarding, client inventory, bridge and VPN-routing plans | linux-wifi-hotspot; HotSpotOS |
| Network provisioning & operations | Access technology/service provisioning, device management, IPv4/IPv6, operator workflows | os-provisioning / NMS Prime |
| Alternative and resilient transport | Multi-hop, cryptographic addressing, low-bandwidth/high-latency transport, carrier abstraction | Reticulum |
| Radio / hardware / firmware | Wi-Fi PHY/MAC, SDR, embedded Wi-Fi/BLE/LoRa, board profiles and firmware provenance | openwifi; Lo-Fi_Software; vocore-evk; spectrecomm_firmware-full |
| Wireless sensing | CSI acquisition adapters, dataset provenance, model execution, evaluation and consent controls | Awesome-WiFi-CSI-Sensing; Wimuse; DensePose_from_WiFi; wifi-densepose variants; RuView; whofi1 |
| Edge/application integrations | Doorbell and embedded endpoint examples; not core network control-plane providers | Video-Doorbell-Raspberry-Pi; RG35XX_CUSTOM |

A source repository is a candidate integration reference, not evidence that its code is production-ready, licensed for redistribution, compatible with BDFS, or safe to run. No source code is vendored by this change.

## Source inventory and disposition

| Repository | Observed role / evidence | Initial disposition |
|---|---|---|
| [Awesome-WiFi-CSI-Sensing](https://github.com/Interested-Deving-1896/Awesome-WiFi-CSI-Sensing) | Curated bibliography, benchmarks, datasets and implementation links for CSI sensing | Research index; no runtime adapter |
| [Reticulum](https://github.com/Interested-Deving-1896/Reticulum) | User-space cryptographic, multi-hop network stack; can use IP as a carrier but is not itself an IP-only stack | Separate transport provider; evaluate its upstream license and threat model |
| [ewc](https://github.com/Interested-Deving-1896/ewc) | Go terminal client for Linux Wi-Fi connection management through D-Bus | Optional NetworkManager/D-Bus client adapter; credentials must never enter manifests/logs |
| [Wimuse](https://github.com/Interested-Deving-1896/Wimuse) | Research model for joint Wi-Fi gesture recognition, user identification and indoor localization | Research-only sensing/model adapter; datasets and model dependencies need review |
| [Lo-Fi_Software](https://github.com/Interested-Deving-1896/Lo-Fi_Software) | ESP32-S3 device with Wi-Fi, BLE and LoRa radio capabilities | Embedded hardware/provider profile; regional radio constraints apply |
| [DensePose_from_WiFi](https://github.com/Interested-Deving-1896/DensePose_from_WiFi) | CSI-to-dense-pose research implementation | Research-only; explicit consent, privacy and evaluation gates |
| [vocore-evk](https://github.com/Interested-Deving-1896/vocore-evk) | VoCore evaluation-kit hardware design; README labels design alpha/untested | Hardware reference only; no qualification claim |
| [Video-Doorbell-Raspberry-Pi](https://github.com/Interested-Deving-1896/Video-Doorbell-Raspberry-Pi) | Raspberry Pi doorbell using GPIO, camera/audio and Jitsi Meet | Edge application example; not a network provider |
| [os-provisioning](https://github.com/Interested-Deving-1896/os-provisioning) | NMS Prime community network provisioning/management, including DOCSIS, FTTH, DSL, Wi-Fi, IPv4/IPv6 and device management | High-level integration candidate; protocol/API/license review required |
| [whofi1](https://github.com/Interested-Deving-1896/whofi1) | Repository README says project moved to jedarden-org/whofi and this fork is archived | Historical pointer; do not build against archived fork |
| [mtk-wifi-manager](https://github.com/Interested-Deving-1896/mtk-wifi-manager) | C/Make-based MediaTek Wi-Fi manager source tree; default branch is `forky`; no README.md at repository root | Inspect source and license before adapter design; chipset-specific optional provider |
| [RG35XX_CUSTOM](https://github.com/Interested-Deving-1896/RG35XX_CUSTOM) | Device-specific custom Linux builder for RG35XX_H with Wi-Fi/Bluetooth, kernel and flashing flows | Device integration reference only; flashing explicitly out of scope |
| [wifi-densepose](https://github.com/Interested-Deving-1896/wifi-densepose) | CSI-based pose estimation API/streaming project | Research/experimental sensing adapter; independently validate claims |
| [linux-wifi-hotspot](https://github.com/Interested-Deving-1896/linux-wifi-hotspot) | Linux AP/hotspot GUI and CLI, client display, MAC filters and VPN hotspot capability | Optional AP provider; changes require a reviewed staged plan |
| [RuView](https://github.com/Interested-Deving-1896/RuView) | Repository README currently has architecture and purpose placeholders | Unclassified pending source inspection; no capability assumed |
| [wifi-densepose1](https://github.com/Interested-Deving-1896/wifi-densepose1) | Repository README currently has generated placeholders | Unclassified pending source inspection |
| [wifi-densepose2](https://github.com/Interested-Deving-1896/wifi-densepose2) | Repository README currently has generated placeholders | Unclassified pending source inspection |
| [spectrecomm_firmware-full](https://github.com/Interested-Deving-1896/spectrecomm_firmware-full) | Firmware repository README is placeholder-generated and has no detected license statement there | Firmware provenance/security/license audit required before use |
| [openwifi](https://github.com/Interested-Deving-1896/openwifi) | SDR-based Linux mac80211-compatible full-stack IEEE 802.11 implementation; README notes AGPLv3 and third-party license obligations | Advanced SDR/PHY provider; hardware, regulatory and license gates |
| [HotSpotOS](https://github.com/Interested-Deving-1896/HotSpotOS) | Raspberry Pi OS image builder that falls back to hotspot and bridges Ethernet; README documents a default hotspot password | Image/provisioning reference only; default credentials are unsafe and must never be reused |

The user supplied `linux-wifi-hotspot` twice; it is represented once. The `whofi1` fork explicitly points to a moved upstream repository. Repository metadata/readme inspection is not a full code, dependency, security, or license audit.

## Provider-neutral contracts

- `schemas/bdfs/network-provider.schema.json` describes a provider's identity, domain, capabilities, operation classes, and safety posture.
- `schemas/bdfs/network-observation.schema.json` describes timestamped, source-attributed inventory/diagnostic observations without secrets.
- Providers must declare supported domains and operation classes. Unknown operations fail closed.
- Provider identifiers are stable and namespaced; upstream version/commit and license evidence are recorded separately from runtime capability claims.
- Observations carry provenance and confidence. Discovery is not qualification; a detected interface is not proof of usable connectivity.
- Secrets are references to an approved secret store, never inline values in provider manifests, observations, fixtures, logs, or generated reports.

## Safety and authorization model

1. **Tier 0 — offline:** schema validation, fixture replay, topology planning and report generation. This is the only tier implemented here.
2. **Tier 1 — read-only live discovery:** explicit provider enablement, bounded timeouts/output, allowlisted queries, no saved credential disclosure, and auditable provenance.
3. **Tier 2 — staged mutation plan:** produce a diff, affected interfaces/routes/services, prerequisites, impact analysis, and rollback plan. No apply.
4. **Tier 3 — authorized apply:** separate explicit approval per operation, preflight state capture, bounded execution, postcondition checks, rollback, and an audit record. Not implemented or authorized by this PR.

Never implicitly enable Wi-Fi, create/modify bridges, routes, firewall/NAT rules, DNS/DHCP, VPNs, tunnels, radio settings, firmware, or network services. Never expose provider control over a network listener by default. Prefer local least-privilege IPC and explicit capability allowlists.

## Wireless sensing privacy boundary

CSI sensing is not a generic network diagnostic. It can infer presence, movement, gestures, identity, location, or pose. Any future sensing adapter must be a separately enabled capability with documented purpose, informed consent, data minimization, local processing preference, retention limits, access controls, explicit dataset/model provenance, and an immediate disable path. No person identification, tracking, healthcare, security, or occupancy inference is enabled by the base engine. Do not collect CSI in ordinary inventory mode.

## Integration boundaries

- BDFS owns provider-neutral discovery, evidence, inventory snapshots, staged plans, and host integration contracts.
- Incus-Engine-Subsystem owns guest lifecycle/network attachment execution; BDFS may inventory and qualify the resulting guest network.
- KIM owns authenticated guest lifecycle APIs and migration orchestration.
- KPort consumes BDFS device/driver/network evidence for package and ABI qualification; it does not duplicate host discovery.
- FSA coordinates cross-repository schemas, provenance, authorization, and mirror lineage.
- NetworkManager, systemd-networkd, hostapd, dnsmasq, Linux kernel networking, and upstream provider daemons remain external providers rather than being reimplemented inside BDFS.

## Implementation phases

1. **Foundation (this PR):** architecture, provider and observation schemas, synthetic tests, source disposition, safety boundaries.
2. **Offline inventory engine:** fixture-driven normalization of links, addresses, routes, DNS, Wi-Fi capabilities and provider health; no host calls.
3. **Read-only Linux adapters:** independently reviewed rtnetlink/sysfs/NetworkManager/systemd-networkd adapters with explicit allowlists and bounded output.
4. **Virtual networking adapters:** Incus/container network inventory and attachment evidence; no create/update/delete.
5. **Diagnostics and provenance:** deterministic snapshots, diffs, reachability evidence, confidence and redaction tests.
6. **Staged planning:** dry-run plans for hotspot, VPN, route, firewall, DNS/DHCP and bridge changes, each with rollback metadata.
7. **Separately gated control providers:** explicit authorization, integration tests in disposable VMs, safety review and operator confirmation.
8. **Research sensing providers:** independent privacy, consent, dataset/model and hardware qualification gates.

## Validation

Run the new tests with:

```bash
python3 -m pip install jsonschema
python3 -m unittest discover -s tests/python -p 'test_networking_schemas.py' -v
```

The fixtures are synthetic and prove only contract validation. They do not prove network connectivity, driver support, radio operation, hardware compatibility, security, or runtime qualification.
