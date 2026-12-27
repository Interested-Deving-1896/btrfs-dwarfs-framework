# BDFS Linux 7.5 Driver Core Integration

BDFS consumes LKFM's normalized Driver Core capability inventory for read-only discovery, explanation and presentation. It does not own kernel driver binding, PCI resource management, SR-IOV provisioning or VFIO assignment.

## Upstream context

The primary Linux 7.5 Driver Core merge is [f2ff61f518c31c511059a2891418024190ad34ae](https://github.com/torvalds/linux/commit/f2ff61f518c31c511059a2891418024190ad34ae). The related DRM/Rust merge is [361e242db296dd387eda145115d146b65919e665](https://github.com/torvalds/linux/commit/361e242db296dd387eda145115d146b65919e665). Phoronix summary: https://www.phoronix.com/news/Linux-7.5-Driver-Core.

The changes include per-driver opt-in for `driver_override`, a tainting global compatibility escape hatch, Rust driver lifecycle and devres safety, Rust PCI/SR-IOV/VFIO abstractions, and core lifetime/deferred-probe hardening.

## BDFS responsibilities

- Consume captured LKFM evidence; do not independently infer kernel source, config, build or artifact provenance.
- Present per-driver override policy as one of: opted in, not opted in, globally overridden with taint, or unknown.
- Distinguish an upstream Rust abstraction from a concrete driver implementation and from a qualified hardware function.
- Present PF/VF relationships and VFIO eligibility predicates only when the source evidence explicitly supplies them.
- Preserve unknown, stale, partial and contradictory states as indeterminate.
- Keep driver-override and SR-IOV capabilities separate from Platform Profile modes and power/performance telemetry.

## Read-only boundary

BDFS must not write or trigger:
- `driver_override`, `bind`, `unbind`, `new_id`, `remove_id`;
- `sriov_numvfs` or any VF enable/disable control;
- driver/module load or unload;
- boot parameters such as `allow_driver_override`;
- VFIO device assignment, IOMMU/DMA ownership changes, host detach or guest attach.

Do not offer a “force bind”, “enable VFs”, “switch driver” or “assign to VM” action from this integration. A future control-plane design would require separate explicit authorization and a security review; it is outside this read-only integration.

## Presentation and qualification

Display the exact kernel release, flavour, source commit, config digest, architecture, build identity and artifact digest from LKFM. Label the evidence class (upstream source, flavour source, config, build, runtime snapshot, synthetic fixture, functional test or hardware qualification). Never elevate a synthetic fixture into live support evidence.

For each device, distinguish:
1. driver match policy;
2. driver implementation and opt-in;
3. PCI/SR-IOV/VFIO infrastructure availability;
4. observed runtime binding state;
5. functional validation;
6. physical hardware qualification.

A global override that taints the kernel/module must be visibly distinct from normal per-driver opt-in. Unknown data is not “supported”.

## Integration ownership

LKFM owns the canonical schema and qualification decision. Liqxanmod owns cross-flavour normalization. Liquorix and XanMod provide exact flavour evidence. BDFS owns only read-only consumption, desktop/KDE presentation and user-facing explanations. The kernel and individual driver maintainers own actual device behavior.

No live sysfs writes, host-kernel changes, module operations, boot changes, VF provisioning, VFIO assignment, release, deployment or mirror propagation are part of this PR. Independent review is required before merge.
