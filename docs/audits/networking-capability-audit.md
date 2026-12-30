# BDFS networking capability audit

**Audit date:** 2026-12-29  
**Audited ref:** `main` at tree `7e38f8ab69b4bf7f010f5d03a8be1f260a7b3fd2`  
**Purpose:** distinguish BDFS-owned networking capabilities from local IPC, container-runtime networking, and references to external projects.

## Executive finding

The audited BDFS tree does **not currently demonstrate a general-purpose IP networking engine or network-management subsystem**. It contains networking-adjacent plumbing and runtime integrations, but these should not be described as BDFS implementations of VPN, routing, firewall, DNS, DHCP, network policy, service discovery, or network orchestration.

The most concrete networking-related elements are:

1. A Linux **Netlink listener** between the BDFS kernel module and userspace daemon. This is a kernel/userspace event channel for BDFS filesystem events, not an IP networking feature.
2. A **Unix-domain socket** used by the BDFS CLI to communicate with its daemon. This is local IPC, not TCP/UDP service networking.
3. An **Incus CI profile** with a bridged virtual NIC attached to the externally named `gitlab-enhanced` bridge. This configures the test runner's Incus network attachment; it does not implement a BDFS network engine.
4. IncusOS and Dev Container integrations that import/export images and interact with Incus, Docker/Podman and the Dev Container CLI. Networking for launched guests/containers is delegated to those runtimes and their host configuration.

No first-party BDFS implementation was identified in the audited tree for VPN/tunnel management, WireGuard, ZeroTier, IP routing, firewall/NAT, DNS, DHCP/IPAM, network-interface configuration, overlay networking, network observability/telemetry, or network policy orchestration.

## Capability inventory

| Area | Evidence in repository | Assessment |
|---|---|---|
| Kernel/userspace event transport | `userspace/daemon/bdfs_netlink.c` | **Implemented BDFS IPC.** Opens an AF_NETLINK socket and translates BDFS kernel events into daemon jobs. Protocol number is configurable; messages are BDFS event records. Not IP networking. |
| CLI-to-daemon transport | `userspace/daemon/bdfs_socket.c`, `userspace/daemon/bdfs_daemon.h` | **Implemented local IPC.** Unix-domain stream socket, JSON-like command/response protocol. Not a TCP/UDP listener or remote management API. |
| Incus virtual NIC attachment | `ci/incus-profile-bdfs.yaml` | **Configured integration.** Test profile attaches `eth0` as `nictype: bridged` to parent `gitlab-enhanced`. Profile validation is structural; it does not apply the profile or prove runtime connectivity. |
| Incus / IncusOS integration | `integrations/incus-os/` | **Runtime integration, not network engine.** Imports BDFS archives as Incus images and reports Incus status. Guest networking is owned by Incus and host configuration. |
| Dev Container integration | `integrations/devcontainer/` | **Runtime integration, not network engine.** Uses Docker/Podman and Dev Container CLI for build/up/snapshot/import/export. Container networking is delegated to the selected runtime. |
| Container/VM network lifecycle | No BDFS-owned network lifecycle contract found in audited paths | **Not established.** No BDFS-owned bridge, veth, virtual switch, subnet, IPAM, route, DNS or DHCP lifecycle was identified. |
| VPN / secure overlay | No first-party implementation or provider contract found | **Not established.** WireGuard, ZeroTier and comparable providers are not evidenced as implemented BDFS capabilities in this audit. |
| Firewall / NAT / packet filtering | No first-party implementation found | **Not established.** No nftables/iptables policy engine, firewall ruleset manager, NAT or port-forwarding engine was identified. |
| DNS / DHCP / IPAM | No first-party implementation found | **Not established.** No DNS resolver/zone, DHCP server/client management or address-allocation engine was identified. |
| Routing / interface management | No first-party implementation found | **Not established.** No BDFS-owned route, link, VLAN, bond, Wi-Fi or interface configuration engine was identified. |
| Network telemetry / diagnostics | No first-party networking telemetry engine found | **Not established.** The daemon's netlink event logging is BDFS filesystem observability, not network telemetry. |
| Network storage / transfer | BDFS DwarFS export/import and container image transfer flows | **Storage/image movement only.** These use local files and external runtime/transport mechanisms; they do not establish a BDFS network transfer protocol or distributed storage engine. |
| Mirror-list proxy | `vendor/infra-dashboard/mirrorlist-proxy/` currently exposes only a `.gitignore` and license in the audited tree | **Vendor placeholder/evidence insufficient.** Do not count it as a working BDFS proxy capability. |

## Important semantic distinctions

### Netlink is not IP networking

`userspace/daemon/bdfs_netlink.c` creates an `AF_NETLINK` socket, binds to a BDFS event multicast group, receives kernel-emitted BDFS event structures and dispatches filesystem jobs. This is Linux kernel/userspace communication. It does not implement IP packets, routing, interfaces, VPNs, firewalling or network services.

### The daemon socket is local IPC

`userspace/daemon/bdfs_socket.c` creates an `AF_UNIX` stream socket at the configured local path (default documented in `bdfs_daemon.h` as `/run/bdfs/daemon.sock`). It exposes CLI commands to the local daemon. It should not be described as a remote network API.

The socket implementation uses lightweight string matching for request fields and delegates privileged operations through the daemon. Its protocol parsing, peer authorization, filesystem permissions, request framing/size handling and command authorization deserve a focused security review before any remote transport or broader service exposure is considered. This audit does not certify the IPC interface as secure.

### Incus networking is upstream-owned

The tracked CI profile configures a bridged NIC and depends on an existing host bridge named `gitlab-enhanced`. The repository's validator explicitly performs structural validation only; it does not contact Incus or apply the profile. This is useful integration evidence, but it does not prove that BDFS creates, manages, secures or validates the bridge.

### Container networking is delegated

The Dev Container and IncusOS scripts wrap existing runtime commands and focus on filesystem workspaces, image import/export, snapshots and updates. The presence of a container runtime dependency does not mean BDFS owns the runtime's network stack.

## Audit scope and confidence

This is a repository-tree and source inspection of the default `main` ref at the tree SHA above. It inspected the networking-relevant source paths, integration scripts, CI Incus profile and path inventory. GitHub code search did not return indexed matches for the initial network keyword queries, so absence findings are based on the inspected tree and relevant source paths—not a formal proof that no networking-related code exists in every generated artifact, unindexed file, historical branch, submodule checkout or external runtime.

The audit does not execute BDFS, configure an Incus host, inspect live interfaces, query host routes, contact a VPN provider, or verify runtime connectivity. The presence of a config/script is not treated as proof of successful operation.

## Recommended architecture direction

If networking is to become a first-class BDFS capability, add a provider-neutral **BDFS Networking Engine** rather than conflating it with the existing Netlink event listener or Unix IPC server.

Suggested ownership boundaries:

- **BDFS Networking Engine:** provider-neutral inventory, capability contracts, desired-state planning, evidence/provenance, validation and lifecycle orchestration contracts. Keep the core safe and backend-agnostic.
- **Provider adapters:** separate adapters for Linux links/routes, NetworkManager, systemd-networkd, nftables, WireGuard, ZeroTier, Incus networks and container runtimes. Each adapter must declare read-only versus mutating operations and supported capabilities.
- **Incus/IES:** guest and VM network attachment contracts, bridge/NIC lifecycle and guest connectivity test lanes; do not duplicate Incus's network implementation inside BDFS.
- **KPort:** package and ABI qualification for optional networking providers and tools; do not own live host network configuration.
- **FSA:** cross-repository schema, provenance, authorization and workflow orchestration.
- **Security boundary:** discovery and planning should be read-only by default. Applying routes, firewall policy, DNS/DHCP changes, tunnel state, bridge changes or remote access must require explicit authorization, bounded plans, preflight checks, rollback/recovery and isolated tests.

A provider-neutral capability model should distinguish at least: detected, configured, available, connected, operational, policy-compliant and workload-verified. Merely detecting a binary, interface or provider must never imply a working connection or secure configuration.

## Suggested follow-up work

1. Add a machine-readable networking capability schema and provider manifest format, with explicit read-only/mutating permissions.
2. Add offline fixtures for links, routes, DNS, DHCP, firewall, VPN and Incus network inventory; unknown providers/capabilities must remain unknown.
3. Add read-only adapters first (inventory and diagnostics only), with no daemon activation or host writes.
4. Define IES/KIM contracts for VM NIC attachment, isolated network fixtures, connectivity evidence and rollback.
5. Add a security review of the existing daemon Unix socket independently of the networking-engine proposal.
6. Only introduce apply operations after authorization, rollback, disposable-VM testing and independent review gates are in place.

## Conclusion

BDFS currently has **kernel/userspace IPC, local daemon IPC, and container/VM runtime integration points**. It does not yet demonstrate a complete BDFS-owned networking engine. Network configuration and connectivity are presently delegated to Linux host services, Incus, Docker/Podman and other external components. The next coherent step is a read-only, provider-neutral networking inventory and evidence contract, followed by separately gated provider adapters.
