# BDFS package and kernel provenance gates

**Date:** 2026-12-25  
**Role:** package/image consumer; LKFM remains authoritative for kernel qualification.

# Linux supply-chain finding and kernel optimization assessment

**Assessment date:** 2026-12-25  
**Mode:** evidence-led, read-only integration planning; no live host remediation, kernel installation, package deployment, or release.

## Finding A — Debian Anacron backdoor

Track **CVE-2026-159651**. The affected upstream Debian package versions are anacron **2.3-46 through 2.3-53**; Ubuntu 26.10 package **2.3-50ubuntu1** is explicitly identified as affected. Debian's fixed version is **2.3-53.1**. Debian 12 (bookworm) and Debian 13 (trixie) are listed as not affected because their package versions predate the malicious change. Do not infer derivative status from a distro family name: inspect the actual package source/version and vendor advisory.

The payload is unknown. A package update removes the known backdoor code but does not establish whether a host was previously compromised. If an affected package was installed, preserve evidence and follow the distribution's incident-response guidance; do not claim compromise or clean status from package version alone.

**Defensive inventory check (read-only):**
```sh
apt-cache policy anacron
dpkg-query -W -f='${Package} ${Version}\n' anacron 2>/dev/null || true
```
Compare the installed version against the affected range and the distribution's own fixed-version advisory. Never run a payload, create a trigger file, or test the backdoor on a production host.

## Finding B — x86 memory-management optimization

Track upstream commit **`909bdfd52e61aecc9cbceee0b95087524003e368`**, subject **`x86/mm: Remove the zapped-entry checks`**, authored by Kiryl Shutsemau. It removes 67 lines across five kernel files. The commit was merged into the **tip x86/mm development branch**; confirm its ancestry in the exact kernel source revision before treating it as present in a release or vendor branch.

The reported gains were measured in a KVM guest on Zen 4 with SafeRET enabled: 6% for 1 GiB anonymous-memory `MADV_DONTNEED`, 8% for shared-memory `MADV_DONTNEED`, and 5% for `munmap()`; transparent huge pages were unchanged. These are workload-specific results, not general CPU-performance guarantees. The change does not disable SafeRET/SRSO mitigation. Do not disable mitigations to chase performance.

## Shared acceptance requirements

- Record source URL, provider, package/kernel identity, full commit SHA, observation time, and evidence completeness.
- Separate confirmed upstream facts from derivative-package status and local-system observations.
- Treat missing, stale, conflicting, or incomplete evidence as **unknown**, never as safe/passed.
- Keep security disposition separate from performance qualification.
- Require exact source ancestry, supported configuration, build success, regression tests, and reproducible benchmark metadata before promotion.
- No automatic package installation, kernel installation, bootloader changes, reboot, mitigation changes, release, or mirror propagation.
- Preserve human approval and rollback/recovery gates for any future mutation.

## Primary references

- Debian CVE tracker: https://security-tracker.debian.org/tracker/CVE-2026-159651
- CVE record: https://www.cve.org/CVERecord?id=CVE-2026-159651
- Google Security disclosure (oss-security): https://www.openwall.com/lists/oss-security/2026/12/24/12
- Debian fixed commit: https://salsa.debian.org/debian/anacron/-/commit/1a02eb9a1b1adfa23c789dfcfadab5324d498ad7
- Kernel tip commit: https://git.kernel.org/tip/909bdfd52e61aecc9cbceee0b95087524003e368
- Kernel patch discussion: https://lists.openwall.net/linux-kernel/2026/11/05/2059
- Performance report: https://www.phoronix.com/news/Linux-7.5-x86-mm


## BDFS integration

BDFS should consume the finding through package inventory, image manifests, SBOMs and reproducible build metadata. It should not independently fork vulnerability intelligence or declare a kernel safe.

- Inventory `anacron` in every Debian/Devuan/Ubuntu-derived root filesystem, image, package cache and build manifest.
- Compare the resolved source package and binary package versions with the distribution's advisory; record architecture and repository origin.
- Block promotion of images containing affected Anacron builds unless an explicit, documented exception is approved by the security owner. Unknown package origin/version is not a pass.
- Confirm the fixed package is actually selected in the image build and resulting artifact; do not treat a source-repository fix as proof that a cached image is fixed.
- Attach SBOM, package hashes, source revision, build environment and test evidence to each artifact.
- Consume LKFM's qualified kernel identity/configuration/provenance; do not install or promote kernels based only on version strings.
- Benchmark the upstream x86/mm change only after LKFM confirms the exact commit is in the selected kernel source. Keep SafeRET enabled and record CPU family, microcode, guest/host context, kernel config, workload and baseline.

BDFS may report `affected`, `fixed`, `not_affected` or `unknown`; it must not claim a host is uncompromised merely because the package is fixed.


## Implemented read-only inventory helper

`scripts/bdfs-anacron-cve-audit.py` inspects the installed Anacron package in the host or a target root filesystem:

```sh
python3 scripts/bdfs-anacron-cve-audit.py
python3 scripts/bdfs-anacron-cve-audit.py --root /path/to/image-root
```

The JSON result distinguishes `potentially_affected`, `fixed_by_upstream_version`, `outside_affected_range`, `not_installed`, and `unknown`. A `potentially_affected` result exits with status 2; `unknown` exits with status 3. The helper performs no network access or package mutation. It intentionally labels the affected range as potential because vendor-specific backported fixes require a separate advisory check. A clean package-version result does not establish that a machine was never compromised.
