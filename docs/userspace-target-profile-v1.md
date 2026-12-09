# BDFS userspace target profile contract v1

This contract describes one independently qualified userspace target tuple. It is an interface for reusable CI/CD orchestration and artifact hand-off; it is not a claim that all distributions, releases, architectures or artifact kinds are currently supported.

## Ownership and consumers

- BDFS owns source qualification, package-index snapshot identity, target profile validation, root-tree/filesystem operations, artifact integrity and provenance.
- FSA may orchestrate provider-neutral jobs and transport evidence, but does not choose distro policy or promote support states.
- KPort consumes verified BDFS artifacts and owns package identity, dependency closure and package-backend semantics. It must not become a competing rootfs builder.
- kde-neon-editions consumes compatible BDFS outputs and owns Neon edition/channel/profile overlays. It must preserve the actual Ubuntu base and edition distinctions.

## Target identity

A profile binds distribution, release, canonical architecture, artifact kind, libc/ABI, init system, package-index snapshot, source revision/tree digest, toolchain strategy, recipe revision/digest and support evidence. Debian, Devuan, Ubuntu and KDE Neon remain separate distribution identities. KDE Neon profiles must state their actual base release through the profile/release data; do not infer it from the product name.

Architecture aliases are normalized before a profile is written. Keep i386 and i686 distinct. The architecture enum is a controlled vocabulary, not a supported matrix.

## Support states

- `supported`: positive build/test/smoke evidence and a verification timestamp are mandatory.
- `build-tested`: a concrete build evidence record is mandatory; this does not imply runtime smoke-test coverage.
- `source-available-untested`: source/package metadata exists but no build claim is made.
- `unavailable`: no viable source/toolchain/package path is currently established.
- `blocked`: a concrete blocker prevents qualification.

A missing or unknown tuple is not implicitly supported. Do not silently skip unsupported tuples. Cross builds require a sysroot digest; emulated builds require both an emulator identity and sysroot digest. Native build evidence must not be reused for a different architecture.

## Safety

The validator checks shape and declared evidence fields only. It does not fetch sources, verify signatures, prove digests, run recipes, execute package scripts, or certify support. Metadata-only validation is not a build. This initial slice emits no rootfs, package, image or release artifacts and performs no publication, signing, repository activation, privileged filesystem operation or device mutation.

## Current CI reality

The existing default-branch `.github/workflows/build.yml` compiles userspace on Ubuntu 22.04 and 24.04 and separately attempts a kernel-module compile check. That workflow is not evidence of complete Debian/Devuan/Ubuntu rootfs production or a cross-architecture support matrix. This profile contract is the first metadata-validation layer; actual distro/release/architecture qualification remains separate work under #29, #102, #104, #152 and #154.

## KDE Neon identity

A `kde-neon` profile must include an explicit edition (`user`, `testing`, `developer-stable`, or `developer-unstable`) and its actual Ubuntu base distribution/release. The Neon channel and Ubuntu base are separate dimensions: a Neon edition name is not a substitute for the Ubuntu codename. The synthetic User/Noble fixture is metadata-only and remains `source-available-untested`; it does not claim a tested Neon userspace artifact.
