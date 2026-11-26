# TUXEDO hardware and driver integration

## Sources

- [tuxedo-drivers](https://github.com/Interested-Deving-1896/tuxedo-drivers) — read-only GitHub mirror of TUXEDO Computers' GitLab driver package. Contributions and upstream issue reports belong at [the upstream GitLab project](https://gitlab.com/tuxedocomputers/development/packages/tuxedo-drivers).
- [tuxedo_linux](https://github.com/Interested-Deving-1896/tuxedo_linux) — read-only GitHub mirror of TUXEDO's Linux kernel source. Its current default branch is `tuxedo-6.5-22.04`; contributions belong at [the upstream GitLab Linux project](https://gitlab.com/tuxedocomputers/development/packages/linux).

## BDFS integration boundary

BDFS treats these repositories as external, versioned hardware-enablement inputs. The driver project builds out-of-tree kernel modules against a selected kernel build tree (`KDIR`) and provides Debian/RPM packaging targets. The vendor kernel repository is a complete Linux kernel source tree, not a small driver library.

The intended BDFS integration is:

1. Discover TUXEDO system identity and hardware using read-only host/device probes.
2. Record the detected model, device IDs, kernel release, module availability, firmware requirements and evidence provenance.
3. Resolve a compatible driver package and kernel build target without assuming that every TUXEDO module applies to every model.
4. Build packages in an isolated, reproducible environment against an explicitly selected kernel ABI.
5. Stage packages and configuration into a BDFS image/rootfs only after compatibility, licensing, signature and rollback checks pass.

## Safety and compatibility

- Never replace the running kernel, install modules, load/unload modules, alter Secure Boot state, or change firmware settings during discovery.
- Do not treat the mirrored GitHub repositories as writable upstreams. Submit source fixes to the TUXEDO GitLab projects.
- Do not assume the 6.5/22.04 kernel branch is suitable for current Debian, Devuan, Ubuntu, or other kernel ABIs.
- Preserve kernel/module ABI matching, module signing, Secure Boot policy, firmware licensing and package provenance.
- Keep unsupported hardware and unknown compatibility states explicit; do not silently fall back to a different kernel.
- A BDFS image build may include a driver package only when its target kernel, architecture, device match and package metadata are verified.

## Implementation status

This document establishes the integration contract and source provenance. It does not claim that runtime hardware detection, package building, kernel installation or driver loading has been implemented or tested. Those require dedicated adapters and hardware/VM test evidence.
