# AIKME upstream source-risk assessment

**Scope:** read-only static triage of the four user-supplied repositories named in the AIKME proposal. No source was executed, built, installed, vendored, or connected to a device, modem, SDR, carrier, signalling network, or secret store.

**Disposition:** all four repositories remain excluded from AIKME runtime/provider integration. This document records a bounded reconnaissance result, not a complete security, dependency, licensing, or provenance audit.

## Evidence and findings

| Repository | Inspected upstream revision | Files inspected | Static finding | AIKME disposition |
|---|---|---|---|---|
| [kiopcgenerator](https://github.com/Interested-Deving-1896/kiopcgenerator) | `d720a915c57b05078fe12e84f1a551a71dedc701` | `README.md` (blob `269bb57dca347254301e58d574e96dad4658bbdb`); `kiopcgen` (blob `742a596fb984f6d19d9a72e4d4ab00c64eab4df4`); `setup.py` (blob `9be4b43342b9e9d9a0f4823a24c70efea2cfbab3`) | Static inspection confirms a CLI entry point exposing sensitive credential generation/recovery functionality. Packaging metadata identifies GPLv3 and a `pycryptodome` dependency; the complete license/dependency provenance was not audited. No code was executed. | Quarantine; no execution, vendoring, adapter, or credential workflow. |
| [IRMISMI](https://github.com/Interested-Deving-1896/IRMISMI) | `d27b912362271e8f32af976f125814d5057be639` | `README.md` (blob `0c116d1eb756c0ac999d0d67f8badd801d43d558`); `irmismi.sh` (blob `bad60618d745ba3cb2cd991fadac2e6a4961ff58`); `USAGE.md` (blob `094c6230b86cc8b8de942b963bd3c65e9403e126`) | Static inspection confirms implementation paths for modem access, diagnostic-mode changes, SMS activity, cellular monitoring and IMSI extraction. Usage documentation also describes tracking/interception threat scenarios. No script was run and no operational instructions are reproduced. | Excluded from runtime and integrations; threat-model reference only. |
| [IMSIsting](https://github.com/Interested-Deving-1896/IMSIsting) | `a850e065a7540f54d88eb64910ac3662acef4853` | `README.md` (blob `7ad39d2e267d890e8b80f570739e3bdb4385f7c6`); `modules/01_radio.sh` (blob `af45300e3658590c808488aa0dbad1e05bcb4c89`); `modules/26_ss7_map.sh` (blob `18b3ac07efc24b87ec2b34448620861b6231c290`) | README documents a broad cellular recon/security toolkit, radio/SDR capture and unredacted identity/evidence output. Static inspection confirms substantial radio-device and signalling-module implementation surfaces. No module was run and no operational procedure is reproduced here. | Quarantined; no execution, orchestration, radio/signalling access, module import, or adapter. |
| [IMSI-catcher](https://github.com/Interested-Deving-1896/IMSI-catcher) | `63182cd95301c0a4e387083144affb4faa64c982` | `README.md` (blob `6c4926af5993c1721c333775c663b2303269dfa1`); `simple_IMSI-catcher.py` (blob `9d2f4bcdad43456a1231c591c352ae1ae8b7901c`) | README describes collecting nearby-phone IMSIs and saving observed identities; the named Python implementation was retrieved for static inspection only. | Excluded from runtime and integrations; threat-model reference only. |

## Required controls

- Do not add any of these repositories as a runtime dependency, provider, plugin, workflow step, submodule, or executable test fixture.
- Do not execute their scripts, build their radio/signalling stacks, connect hardware, or test against real subscribers or carrier infrastructure.
- Do not ingest, store, log, export, or correlate raw subscriber identifiers or authentication material in BDFS.
- Treat any future re-review as a separately scoped static review with pinned commit, license and dependency inventory, provenance verification, and security approval.
- AIKME accepts only opaque references and redacted/signed custody or authorization attestations from an independently approved external authority.

## Coverage limitations

This pass inspected README files for all four repositories; selected implementation files for IMSIsting and IMSI-catcher; and the `kiopcgenerator` CLI/package metadata plus the `IRMISMI` shell implementation and usage documentation. It did **not** inspect all source files, transitive dependencies, build scripts, releases, complete license texts, commit history, CI workflows, binary artifacts, or runtime behavior. The kiopcgenerator package implementation modules and the full dependency/provenance trees remain outside this review. No claim of safety, correctness, maintainability, or license compatibility is made.

## Result

The current AIKME boundary is retained: governance-only schemas and synthetic tests may proceed; these four upstream projects remain quarantined or excluded. No subscriber capture, tracking, extraction, key generation/recovery, credential cloning, modem operation, or signalling activity is an AIKME capability.


## Additional repository metadata and build-provenance triage (2026-12-30)

This follow-up remains read-only. Repositories were inspected at the following current branch tips; these are observations of the fork snapshots, not proof that they match their upstream parent tips.

| Repository | Fork revision | Declared repository license | Additional evidence | Disposition |
|---|---|---|---|---|
| [IMSIsting](https://github.com/Interested-Deving-1896/IMSIsting) | `a850e065a7540f54d88eb64910ac3662acef4853` | GPL-3.0; root `LICENSE` blob `f288702d2fa16d3cdf0035b15a9fcbc552cd88e7` | Recursive tree contains no conventional root dependency manifest or `.github/workflows`; it does contain a package-build helper. | Quarantined; GPLv3 obligations and complete source/dependency inventory require legal and engineering review before any reuse. |
| [IMSI-catcher](https://github.com/Interested-Deving-1896/IMSI-catcher) | `63182cd95301c0a4e387083144affb4faa64c982` | CC0-1.0; root `LICENSE` blob `2c4afabdb632b5d68e60c9fe9fe0b0819676a729` | Root `Dockerfile` blob `523e6c474491cb7ad71685dd23d86f4864beedd9` installs radio-analysis packages and clones an unpinned external repository during image build. No lockfile or CI workflow was found in the recursive tree. | Excluded. Do not build the container or resolve/run its build-time clone; CC0 metadata does not imply operational safety or third-party rights clearance. |

The current fork metadata identifies IMSIsting's parent as `yslxotwod/IMSIsting` and IMSI-catcher's parent as `Oros42/IMSI-catcher`. The fork branch tips above are pinned for this assessment. The repository API reports the listed SPDX identifiers; this is metadata observation, not a legal opinion or a complete audit of embedded assets, contributors, patents, trademarks, or third-party code.

### AIKME source-admission decision

No AIKME runtime source admission is approved. Neither repository is a dependency, submodule, build input, workflow action, test executable, or provider. The only permitted reuse is non-operational defensive threat-model context after review. Build and runtime inspection remain intentionally out of scope; no commands, scripts, radio components, Docker image, or external clone were executed.

### Remaining evidence gaps

- Full file-by-file source and embedded asset/license inventory for both repositories.
- Complete transitive dependency and version/provenance inventory (the IMSI-catcher Docker build has an unpinned external clone).
- Parent/upstream commit comparison, signed release/tag verification, contributor and commit-history review.
- Binary/artifact and CI provenance, where present.
- Independent security and legal review.

These gaps do not block the governance-only AIKME foundation, but they do block any future integration or redistribution decision.


## Parent-tip comparison and license discrepancy follow-up (2026-12-31)

The four fork branches were compared with the default-branch tips of their declared parent repositories. Each pair resolved to the same commit SHA and the GitHub compare result was **identical / 0 ahead / 0 behind / 0 differing commits** at inspection time:

| Fork | Declared parent | Shared branch tip | Compare result |
|---|---|---|---|
| `Interested-Deving-1896/kiopcgenerator` | `iotconnectivity/kiopcgenerator` | `d720a915c57b05078fe12e84f1a551a71dedc701` | Identical |
| `Interested-Deving-1896/IRMISMI` | `TX-One/IRMISMI` | `d27b912362271e8f32af976f125814d5057be639` | Identical |
| `Interested-Deving-1896/IMSIsting` | `yslxotwod/IMSIsting` | `a850e065a7540f54d88eb64910ac3662acef4853` | Identical |
| `Interested-Deving-1896/IMSI-catcher` | `Oros42/IMSI-catcher` | `63182cd95301c0a4e387083144affb4faa64c982` | Identical |

This closes the narrow question of fork divergence for the inspected default branches. It does not establish signed release provenance, full history integrity, safety, or third-party rights.

### License metadata discrepancy: kiopcgenerator

GitHub repository metadata reports **LGPL-3.0**, while the inspected `setup.py` explicitly declares `license="GPLv3"` and a GPL classifier. This is a material metadata/package declaration discrepancy. Do not select either license as authoritative without checking the complete root license text, file headers, commit history and upstream maintainer clarification. The project remains quarantined; no code or packaging was executed.

### Scope confirmation

The IMSI-catcher Dockerfile was retrieved as text only. It installs radio-analysis packages and clones the external `bkerler/gr-gsm` repository without a commit pin during image build. No container build, package installation, clone, script execution, radio operation or network interaction was performed. This remains a supply-chain and reproducibility blocker in addition to the operational safety exclusion.

The four parent comparisons do not change the AIKME admission decision: all four sources remain excluded from runtime, provider, submodule, build, workflow and test-executable integration. Governance-only opaque-reference schemas and synthetic tests remain the only approved AIKME implementation scope.


## Root license-text verification follow-up (2027-01-01)

A subsequent read-only retrieval of the complete root `LICENSE` file and `setup.py` from both the fork and declared parent (`iotconnectivity/kiopcgenerator`) confirms the discrepancy is not limited to GitHub's SPDX metadata:

- The root `LICENSE` file is the **GNU Lesser General Public License, version 3 (LGPL-3.0)**; its inspected blob SHA is `65c5ca88a67c30becee01c5a8816d964b03862f9` in both fork and parent.
- `setup.py` is identical in fork and parent (blob SHA `9be4b43342b9e9d9a0f4823a24c70efea2cfbab3`) and declares `license="GPLv3"` plus a GPL classifier.
- GitHub repository metadata also reports LGPL-3.0.

This provides stronger evidence of an internal declaration conflict: the checked-in license text and repository metadata say LGPL-3.0, while package metadata says GPLv3. It still does not authorize an independent legal conclusion about the license governing every file or release. The package remains quarantined; no code, tests, package installation, or credential functionality was executed. Resolve with upstream maintainer clarification and a file/header/history review before any reuse or redistribution.

The fork and parent returned identical contents and blob SHAs for the inspected `LICENSE` and `setup.py`; this is corroborating snapshot evidence only, not a complete source or release audit.
