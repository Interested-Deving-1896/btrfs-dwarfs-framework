# Linux kexec integration contract

Status: design proposal; no runtime implementation or activation is implied.

## Purpose and ownership

BDFS may provide an optional, host-local kernel handoff integration for systems that already have a bootable kernel and a matching initramfs installed. The integration is a convenience path for an explicitly requested warm handoff. It is not a kernel installer, package manager, bootloader, image publisher, or replacement for a normal reboot.

BDFS owns the common discovery, safety, authorization, evidence, and operator interface contract. Kernel projects own artifact naming and packaging compatibility. KDE Neon Editions owns only edition/profile packaging declarations. The upstream `xferior/linux-kexec` project remains an independently maintained upstream candidate; no upstream source is vendored by this proposal.

## Upstream review and current decision

The reviewed upstream shell entry point checks for root and a `kexec` executable, discovers kernel/initramfs candidates using a limited set of `/boot` filename patterns, then runs `kexec -l` followed by `kexec -e`. Its `--latest` and `--current` modes are immediate handoff paths, not dry-run modes. The interactive path also executes the handoff after selection.

No root-level LICENSE file was found in the inspected upstream repository revision. Therefore BDFS must not copy, vendor, package, or execute that script until license provenance/permission and a pinned source revision are resolved. A BDFS-native adapter around the host's documented `kexec-tools` interface may be evaluated independently, subject to this contract.

## Capability boundary

Implement as three separate capabilities; never combine them into a single implicit command:

1. **Discover (read-only):** enumerate candidate kernel images and initramfs files, report their paths, metadata, architecture, and provenance. Do not load a kernel, change files, install packages, or require privilege escalation.
2. **Preflight (read-only):** validate the selected pair and host constraints. Produce a deterministic report with explicit pass, fail, unknown, and unsupported states. Unknown is blocking.
3. **Handoff (mutating/irreversible):** only after a separate explicit operator action, revalidate the exact candidate and host state, load it with `kexec -l`, verify load acceptance, and then require a distinct confirmation before `kexec -e`. Never execute either command from discovery, preflight, package installation, image building, CI, or a default boot path.

The default state is disabled. No automatic package installation, bootloader modification, signing, deployment, reboot, or kernel handoff is in scope.

## Candidate and evidence contract

A candidate record should include:

- canonical kernel image path and observed file identity (size, modification time, and digest where practical);
- canonical initramfs path and observed file identity;
- kernel release/version and architecture when reliably extractable;
- source/package provenance when available, otherwise `unknown`;
- running-kernel relationship (current, installed alternative, or unknown);
- discovery method and timestamp.

Preflight must verify that both paths are regular readable files, the architecture is supported and consistent, the initramfs is paired with the selected kernel, and the host's command line/root-device assumptions are compatible. Filename similarity alone is not proof of a valid pair.

Preflight must fail closed when any of the following is true or cannot be established:

- `kexec` is unavailable or its supported mode is unknown;
- kernel/initramfs is missing, unreadable, stale, mismatched, or ambiguous;
- architecture, firmware/boot mode, or kernel ABI compatibility is unsupported;
- Secure Boot, signature enforcement, kernel lockdown, or platform policy blocks or makes the handoff uncertain;
- encrypted root, storage unlock, resume, device-mapper, LVM/RAID, network root, or required initramfs contents cannot be verified;
- the selected image does not preserve the required root and boot parameters;
- there is no documented, reachable recovery path to the normal bootloader/firmware route.

A successful `kexec -l` means only that the kernel was accepted for loading. It is not proof that the next kernel booted or that the system is healthy.

## Operator interaction and authorization

The operator-facing flow must display the exact kernel and initramfs paths, versions, architecture, command-line/root assumptions, security-mode findings, and recovery instructions before any handoff.

Loading and executing are distinct confirmation boundaries. Confirmation must bind to the exact candidate identity and fresh preflight result; any file or host-state drift invalidates it. No `--latest`, `--current`, `--force`, or equivalent shortcut may bypass the confirmation gates. Non-interactive automation must remain in discovery/preflight mode unless a future, separately reviewed authorization contract explicitly covers a narrowly scoped target.

Privilege is checked only when the operator requests the handoff. Do not escalate privileges automatically or accept a caller-supplied arbitrary command string.

## Recovery and postflight

Before handoff, show how to return through the normal bootloader/firmware path and warn that kexec bypasses portions of the ordinary firmware and bootloader sequence. Do not alter or remove the existing boot entry.

Postflight must distinguish:
- load rejected;
- load accepted but execution not requested;
- execution requested but outcome not independently observed;
- new kernel boot observed;
- required system health checks passed;
- recovery required or outcome unknown.

A process that loses control during `kexec -e` cannot self-certify success. Independent evidence (for example, a later boot/session reporting the expected kernel identity and health checks) is required. No status should report full success based only on command exit status or load acceptance.

## Integration responsibilities

- **BDFS:** common contract, discovery/preflight API, explicit handoff boundary, evidence model, offline tests, and operator recovery documentation.
- **liqxanmod:** validate its installed kernel naming and initramfs pairing against the common candidate model; do not add a kernel build dependency.
- **Liquorix Unified Kernel:** validate package outputs across supported distributions/architectures; keep `kexec-tools` an optional runtime dependency, not a build dependency.
- **XanMod Unified Kernel:** validate package outputs and its existing BDFS integration boundary; do not alter kernel defaults.
- **KDE Neon Editions:** consider optional manifest/profile declarations only after per-edition package and security compatibility is proven; do not make kexec a default image component.

Consumers must not fork the safety policy or independently implement a competing handoff authorization mechanism. They should provide packaging metadata and compatibility evidence to the BDFS contract.

## Test strategy

All CI tests are offline and mocked. They must prove:

- discovery never invokes `kexec`;
- preflight never invokes `kexec -l` or `kexec -e`;
- handoff is disabled by default;
- load and execute confirmations are separate and bound to the exact candidate digest/identity;
- candidate or host-state drift invalidates prior confirmation;
- missing tools/files, mismatched pairs, unsupported architectures/modes, Secure Boot/lockdown uncertainty, encrypted-root uncertainty, and missing recovery evidence block handoff;
- command failures and partial outcomes are represented without claiming successful boot;
- paths with whitespace and shell metacharacters are handled as data, not command fragments;
- package/build/image workflows never trigger a handoff.

No CI job may invoke a real kexec command, load a kernel, reboot, alter boot entries, or mutate host packages.

## Delivery gates

1. Resolve upstream license/provenance and choose either a permitted pinned upstream dependency or a clean BDFS-native adapter.
2. Agree on the BDFS contract and evidence schema.
3. Implement read-only discovery and preflight with offline tests.
4. Add the separately gated handoff only after threat review and explicit confirmation design review.
5. Integrate each consumer independently after package compatibility evidence is available.
6. Perform any real-host acceptance only as a separately reviewed, explicitly authorized test with a verified recovery route. This document does not authorize that test.

## Current limitations

The initial upstream review was static and bounded. It does not prove compatibility with every kernel package, architecture, firmware mode, Secure Boot configuration, encryption stack, or initramfs generator. No source was copied or executed, no submodule was added, and no host or boot state was changed.
