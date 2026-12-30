# AIKME upstream source-risk assessment

**Scope:** read-only static triage of the four user-supplied repositories named in the AIKME proposal. No source was executed, built, installed, vendored, or connected to a device, modem, SDR, carrier, signalling network, or secret store.

**Disposition:** all four repositories remain excluded from AIKME runtime/provider integration. This document records a bounded reconnaissance result, not a complete security, dependency, licensing, or provenance audit.

## Evidence and findings

| Repository | Inspected upstream revision | Files inspected | Static finding | AIKME disposition |
|---|---|---|---|---|
| [kiopcgenerator](https://github.com/Interested-Deving-1896/kiopcgenerator) | `d720a915c57b05078fe12e84f1a551a71dedc701` | `README.md` (blob `269bb57dca347254301e58d574e96dad4658bbdb`) | README explicitly describes generating Ki/eKi/OPc material and recovering Ki from eKi. Source entry-point path was not established in this pass. | Quarantine; no execution, vendoring, adapter, or credential workflow. |
| [IRMISMI](https://github.com/Interested-Deving-1896/IRMISMI) | `d27b912362271e8f32af976f125814d5057be639` | `README.md` (blob `0c116d1eb756c0ac999d0d67f8badd801d43d558`) | README describes target-number-based IMSI extraction, modem/Android Termux use, diagnostic-mode restriction bypass, and SMS/network-response-related collection. Implementation files were not established in this pass. | Excluded from runtime and integrations; threat-model reference only. |
| [IMSIsting](https://github.com/Interested-Deving-1896/IMSIsting) | `a850e065a7540f54d88eb64910ac3662acef4853` | `README.md` (blob `7ad39d2e267d890e8b80f570739e3bdb4385f7c6`); `modules/01_radio.sh` (blob `af45300e3658590c808488aa0dbad1e05bcb4c89`); `modules/26_ss7_map.sh` (blob `18b3ac07efc24b87ec2b34448620861b6231c290`) | README documents a broad cellular recon/security toolkit, radio/SDR capture and unredacted identity/evidence output. Static inspection confirms substantial radio-device and signalling-module implementation surfaces. No module was run and no operational procedure is reproduced here. | Quarantined; no execution, orchestration, radio/signalling access, module import, or adapter. |
| [IMSI-catcher](https://github.com/Interested-Deving-1896/IMSI-catcher) | `63182cd95301c0a4e387083144affb4faa64c982` | `README.md` (blob `6c4926af5993c1721c333775c663b2303269dfa1`); `simple_IMSI-catcher.py` (blob `9d2f4bcdad43456a1231c591c352ae1ae8b7901c`) | README describes collecting nearby-phone IMSIs and saving observed identities; the named Python implementation was retrieved for static inspection only. | Excluded from runtime and integrations; threat-model reference only. |

## Required controls

- Do not add any of these repositories as a runtime dependency, provider, plugin, workflow step, submodule, or executable test fixture.
- Do not execute their scripts, build their radio/signalling stacks, connect hardware, or test against real subscribers or carrier infrastructure.
- Do not ingest, store, log, export, or correlate raw subscriber identifiers or authentication material in BDFS.
- Treat any future re-review as a separately scoped static review with pinned commit, license and dependency inventory, provenance verification, and security approval.
- AIKME accepts only opaque references and redacted/signed custody or authorization attestations from an independently approved external authority.

## Coverage limitations

This pass inspected README files for all four repositories and selected implementation files for IMSIsting and IMSI-catcher. It did **not** inspect all source files, transitive dependencies, build scripts, releases, licenses, commit history, CI workflows, binary artifacts, or runtime behavior. The entry-point and implementation paths for kiopcgenerator and IRMISMI remain to be identified before any broader static review. No claim of safety, correctness, maintainability, or license compatibility is made.

## Result

The current AIKME boundary is retained: governance-only schemas and synthetic tests may proceed; these four upstream projects remain quarantined or excluded. No subscriber capture, tracking, extraction, key generation/recovery, credential cloning, modem operation, or signalling activity is an AIKME capability.
