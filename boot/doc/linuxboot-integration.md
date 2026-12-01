# BDFS LinuxBoot and platform boot integration

## Purpose and ownership

BDFS owns the authoritative boot manifest, firmware/architecture compatibility evidence, kernel selection reference, root-assembly contract and recovery policy. FSA consumes the BDFS manifest when planning BDFS-native runner execution; it must not maintain a second LinuxBoot or kernel registry. Incus remains the VM/container runtime and does not make a firmware or boot path supported merely because it can launch a guest.

LinuxBoot is a firmware-stage Linux kernel plus initramfs/userspace. It is **not** the production operating-system kernel. The intended chain is:

```text
Platform firmware initialization
        |
        v
LinuxBoot firmware payload (UEFI DXE or coreboot payload)
        |
        v
u-root initramfs: discover platform and verify BDFS boot manifest
        |
        v
Verify production kernel + initramfs + BDFS root/artifact identities
        |
        v
verified kexec handoff
        |
        v
Production OS kernel -> BDFS initramfs/root assembly -> init/userspace
```

The production kernel choice is referenced from the BDFS-owned tri-kernel manifest, not copied into a second FSA policy. The requested order remains Liqxanmod primary, Liquorix Unified Kernel fallback 1, XanMod Unified Kernel fallback 2; this ordering is not an activation claim. Each selected artifact still requires an immutable revision/digest and architecture, ABI, initramfs, signature and BDFS filesystem compatibility evidence.

## Current baseline versus claims

The existing `boot/doc/boot-integration.md` documents a GRUB-led path into BDFS initramfs-tools or dracut root assembly. That is useful root-assembly documentation. It is **not** proof of a complete bootloader installer/configurator, nor evidence that BIOS/MBR, UEFI, EFI-stub, LinuxBoot, or any multi-architecture combination has passed emulator or hardware boot tests.

The existing `boot/install.sh` installs initramfs integration and maintenance components and rebuilds initramfs. It does not install/configure GRUB, systemd-boot, EFI-stub entries or LinuxBoot firmware payloads. Do not extend it into a universal bootloader or firmware writer.

The machine-readable draft is `profiles/boot/linuxboot-support-matrix.example.json`, validated against `schemas/bdfs/linuxboot-support-matrix.schema.json`. Every matrix row starts as `planned`; the fixture intentionally contains zero-filled placeholder firmware identity and cannot be activated. Replace placeholders only with verified immutable artifact evidence.

## Capability and support matrix semantics

Firmware interface, partition-table format, CPU architecture and handoff mechanism are independent dimensions. For example, UEFI does not imply GPT in every implementation, and EFI-stub is a kernel handoff mode rather than a partition-table format.

The support-state vocabulary is monotonic evidence, not a promise:

| State | Meaning |
|---|---|
| `planned` | Candidate only; no implementation or validation claim |
| `implemented` | Code/configuration path exists; no test-level claim |
| `ci-tested` | Relevant automated checks passed for the exact revision |
| `emulator-tested` | Reproducible boot test passed in a named firmware emulator |
| `hardware-tested` | Actual named board/platform boot was independently recorded |
| `unsupported` | Explicitly rejected for this profile/combination |

A higher state requires retained evidence. `hardware-tested` must identify the actual board and test record; QEMU/OVMF or CI results must never be promoted to hardware evidence. Unknown firmware or missing evidence is not support.

Initial evaluation lanes:

| Architecture | Candidate firmware / layout | Handoff to evaluate | Initial status |
|---|---|---|---|
| x86_64 | Legacy BIOS + MBR | GRUB BIOS | planned |
| x86_64 | UEFI + GPT | LinuxBoot UEFI DXE; GRUB UEFI; EFI-stub | planned |
| x86_64 | Coreboot, board-specific layout | LinuxBoot coreboot payload | planned |
| i686 | Legacy BIOS + MBR | GRUB BIOS | planned |
| i686 | IA32 UEFI, compatible firmware only | EFI-stub / qualified UEFI loader | planned |
| AArch64 | UEFI + GPT | LinuxBoot only where port/payload is qualified; EFI-stub | planned |
| RISC-V 64 | UEFI where platform firmware supports it | EFI-stub / qualified LinuxBoot payload | planned |
| ARM 32-bit / other | Board-specific | Determine actual board boot convention first | planned |

LinuxBoot upstream documents UEFI and coreboot integration points and lists reference platforms, but upstream platform references are not BDFS qualification. QEMU Q35, Intel S2600WF, Dell R630, Winterfell, Leopard and Tioga Pass may be considered as upstream-informed test candidates; none is marked BDFS-tested by this contract. Start with QEMU/OVMF and a supported coreboot emulation path where available. Physical board testing is a later, separately authorized phase.

## Selection, fallback and failure behavior

1. Discover firmware, architecture, boot mode, partition layout, Secure Boot state and available handoff capabilities read-only.
2. Select LinuxBoot only when the exact platform/payload combination is positively qualified by current evidence and the BDFS boot manifest is verified.
3. Verify the LinuxBoot payload identity, u-root initramfs, provenance and target. Verify the production kernel, matching initramfs, signatures, root-image manifest and compatibility independently before `kexec`.
4. Use LinuxBoot as the preferred firmware-stage path only on qualified platforms. Otherwise use a platform-native OS bootloader only when its exact compatibility is independently qualified and explicit BDFS policy allows it.
5. Preserve a known-good recovery entry. Do not silently rewrite boot order or remove the previous working entry.
6. Provider permission/policy denial is terminal. Neither a platform-native boot path nor Incus fallback may bypass that denial.
7. A build failure, missing artifact, timeout, absent heartbeat or ambiguous boot observation is not proof that a kernel or bootloader failed. Do not trigger kernel fallback from those conditions.

LinuxBoot's firmware-stage kernel is separate from the production OS kernel. The production kernel fallback order is controlled only by the verified BDFS tri-kernel policy. Kernel fallback requires platform/boot evidence of an actual failed boot attempt and an independently verified next artifact. Retain the known-good distribution recovery entry.

## Security and mutation boundaries

- This contract is discovery/planning/verification only. `firmware_mutation`, host EFI/NVRAM writes, SPI writes, boot-sector writes and partition changes remain false/out of scope.
- Never bypass Secure Boot, measured-boot policy, firmware rollback protection or provider policy. Record whether the complete chain is signed/measured and which component verifies each handoff.
- Do not place credentials, reusable bootstrap tokens or private signing keys in firmware payloads, u-root initramfs, BDFS images, Btrfs snapshots, caches or exported artifacts.
- Sign/attest artifacts outside the runner using the approved signer/credential broker. A runner must not inherit writer credentials merely because it verifies boot state.
- Unknown, stale, ambiguous or incomplete capability evidence fails closed; it is not treated as support.
- Physical firmware deployment requires a separate target-specific authorization, recovery plan and independent verification. It is not part of FSA runner provisioning.

## Validation sequence

1. Validate the JSON Schema and draft fixture; assert the fixture remains `activation_state: draft` and its zero-filled firmware identity cannot pass verified activation.
2. Test capability detection and deterministic boot-plan generation without writing to a device.
3. QEMU/OVMF x86_64 UEFI tests; SeaBIOS x86_64 BIOS tests with appropriate MBR/GPT cases; test EFI-stub separately.
4. Add cross-architecture emulation only when the selected firmware and kernel toolchains are reproducible.
5. Test missing/corrupt manifest, digest mismatch, wrong architecture, absent upper storage, failed `kexec`, Secure Boot policy, recovery-entry preservation and interrupted image update.
6. Only after emulator evidence, propose physical target pilots under separate explicit authorization.

No support row may advance based solely on schema validation, a successful build, a provider image import, runner registration, or a VM launch. End-to-end success requires independent observation of the exact firmware/payload, production kernel, BDFS root assembly, intended task postconditions and cleanup/recovery state.

## Upstream references

- [LinuxBoot project book — introduction](https://book.linuxboot.org/intro.html)
- [LinuxBoot components](https://book.linuxboot.org/components.html)
- [LinuxBoot FAQ](https://book.linuxboot.org/faq.html)
- [LinuxBoot upstream repository and supported-platform notes](https://github.com/linuxboot/linuxboot)
- [u-root](https://github.com/u-root/u-root)

These references describe upstream LinuxBoot concepts and platforms; they do not certify BDFS compatibility.
