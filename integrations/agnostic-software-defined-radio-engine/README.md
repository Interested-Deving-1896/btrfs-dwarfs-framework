# Agnostic Software Defined Radio Engine

BDFS optional integration contract for software-defined radio (SDR) source
projects, DSP toolchains, hardware capability metadata and reproducible build
workspaces.

## Status

**Design candidate / source inventory only.** This directory does not claim
that any listed SDR stack has been built, installed, connected to radio
hardware, or qualified for live operation. The engine is disabled by default.

- [Capability contract](capabilities.json)
- [Source inventory](source-inventory.json)

## Intended responsibilities

The engine provides a provider-neutral coordination layer for:

1. Discovering and classifying SDR software, hardware-design and DSP repositories.
2. Recording upstream/fork provenance, immutable revisions, licenses, notices
   and dependency relationships before source admission.
3. Detecting host architecture, kernel, toolchain, device interfaces and
   optional dependencies without assuming that hardware is attached.
4. Describing hardware capabilities separately from software support:
   frequency range, receive/transmit capability, channel count, sample rates,
   bandwidth, clocking, FPGA family, firmware and driver compatibility.
5. Coordinating isolated, reproducible builds and tests for GNU Radio,
   SoapySDR, receiver applications, FPGA baseband projects and related tools.
6. Recording IQ data metadata using established formats such as SigMF, while
   keeping potentially sensitive captures out of public logs and default
   telemetry.
7. Using BDFS workspaces, snapshots, checksums and rollback records for build
   inputs and generated artifacts—not as a substitute for radio-device safety
   or firmware provenance.
8. Exposing machine-readable readiness and qualification evidence to other
   BDFS engines without claiming unsupported hardware compatibility.

## Initial source landscape

The supplied account searches surfaced the following repositories:

| Repository | Candidate role | Initial disposition |
|---|---|---|
| [gqrx](https://github.com/Interested-Deving-1896/gqrx) | Qt/GNU Radio receiver and spectrum UI | Primary receiver candidate; audit fork delta and licenses |
| [GNU-Radio-Projects](https://github.com/Interested-Deving-1896/GNU-Radio-Projects) | GNU Radio examples and setup notes | Legacy reference; README targets GNU Radio 3.7 |
| [maia-sdr](https://github.com/Interested-Deving-1896/maia-sdr) | ADALM-Pluto FPGA SDR platform | Multi-component candidate; preserve per-component licenses |
| [LimeSDR-USB](https://github.com/Interested-Deving-1896/LimeSDR-USB) | LimeSDR hardware design | Hardware source candidate; associated gateware/firmware/driver are separate |
| [SDR_baseband](https://github.com/Interested-Deving-1896/SDR_baseband) | FPGA baseband DSP | Candidate RTL/DSP project; synthesis and test claims need independent validation |
| [MurPhySDR](https://github.com/Interested-Deving-1896/MurPhySDR) | AD9364-based hardware | Research-only; README says software completion is not planned |
| [SoftNB](https://github.com/Interested-Deving-1896/SoftNB) | NB-IoT PHY processing | Research candidate; protocol and RF operation require lawful authorization |
| [RF-Transceiver](https://github.com/Interested-Deving-1896/RF-Transceiver) | Arduino RF experiment | Scope review; not automatically admitted to SDR runtime |

The machine-readable inventory is deliberately conservative. Account ownership
does not prove upstream authorship, redistribution rights, maintenance state
or buildability. Exact commits, complete license trees, submodules, vendored
code and build scripts must be audited before any source is used as a package
or build input.

## SigMF source qualification note

The SigMF ecosystem is split into distinct repositories and license scopes:

- `sigmf/SigMF` is the metadata specification/documentation repository; its inspected `LICENSE.md` is CC BY-SA 4.0. It is not the runtime implementation.
- `sigmf/sigmf-python` is the Python implementation; its inspected package metadata declares LGPL-3.0 via `COPYING-LGPL`. Its NumPy, jsonschema, defusedxml, build and test dependencies still need license/provenance review.
- `sigmf/libsigmf` is a C++ implementation fork; its inspected root license and notice are Apache-2.0. Its CMake defaults to git submodules for nlohmann/json and FlatBuffers, so both exact pins and their license/notice trees require separate review.

These are provenance observations, not legal clearance. Neither software implementation is admitted to BDFS builds or runtime yet. See the machine-readable `source-inventory.json` record for observed commits, blob hashes, dependency pins and remaining gates.

## Layered architecture

- **Source layer:** pinned upstream and user-owned projects with provenance
  and license manifests.
- **Abstraction layer:** SoapySDR, UHD, libiio, RTL-SDR and vendor/device
  interfaces, each optional and independently qualified.
- **DSP layer:** GNU Radio, VOLK, application-specific DSP and FPGA baseband
  components.
- **Application layer:** Gqrx and other explicitly admitted receiver/analysis
  applications.
- **Hardware layer:** RTL-SDR, Airspy, HackRF, BladeRF, LimeSDR, USRP,
  ADALM-Pluto and compatible devices. These are capability families, not a
  promise that every model is supported.
- **BDFS lifecycle layer:** isolated build workspaces, snapshots, artifact
  hashes, provenance and rollback.

No single backend is mandatory. Headless BDFS profiles must remain usable
without Qt, GNU Radio, FPGA vendor tools, USB radio devices or radio firmware.

## Safety and operational boundaries

- Receive-only and offline simulation are the default profiles.
- Transmit capability is disabled by default and is never enabled merely
  because a device or driver exposes a transmit API.
- Any transmit experiment requires separate explicit authorization, a
  documented lawful purpose, jurisdiction-specific frequency/power limits,
  suitable RF containment or a properly authorized test environment, and
  human confirmation at the final device-operation boundary.
- No jamming, intentional interference, unauthorized interception,
  unauthorized transmission or evasion of spectrum controls is supported.
- Do not automatically flash firmware, program FPGA bitstreams, replace
  kernel drivers, alter udev rules, change USB permissions or start radio
  services on a host.
- Device discovery must be opt-in, read-only and scoped to explicitly selected
  hardware. It must not probe arbitrary network devices.
- Captured IQ may contain sensitive communications or location information.
  Do not upload captures to CI artifacts, public repositories or telemetry by
  default. Apply access control, retention limits and explicit consent.
- BDFS authorization governs BDFS filesystem/workspace mutations. It does not
  grant radio-spectrum authorization or override local OS permissions.

## Qualification stages

1. **Inventory:** source identity, upstream relationship, license and
   dependency audit.
2. **Build:** pinned source built in a disposable unprivileged environment.
3. **Software tests:** upstream tests plus BDFS integration contract tests.
4. **Device qualification:** explicit device model, revision, firmware,
   driver, kernel and host matrix, with read-only capability evidence.
5. **Receive qualification:** controlled test signal, recorded configuration,
   expected output and independently reviewed evidence.
6. **Transmit qualification:** separate opt-in project and authorization gate;
   never part of default CI or generic smoke tests.
7. **Release:** signed/provenanced artifacts, SBOM, license notices and
   reproducible-build evidence.

## Current limitations

This first slice adds contracts, source research and offline validation only.
It does not add a device driver, package installer, GNU Radio runtime, hardware
discovery command, live capture path, transmitter, firmware flasher or FPGA
programmer. No live hardware or spectrum operation has been performed.
