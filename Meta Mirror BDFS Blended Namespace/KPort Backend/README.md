# KPort Backend — KDE First

KPort is the KDE-first consumer and presentation backend for the Meta Mirror BDFS Blended Namespace.

## KDE-first behavior

- Present eligible packages in KDE Discover through KPort's package-provider integration.
- Use AppStream-compatible metadata where applicable, with explicit provenance and trust details.
- Display source repository, exact source revision, mirror verification status, Rust build profile/target, package digest, architecture, and compatibility.
- Filter by KDE Neon edition, architecture, runtime, and declared package capabilities.
- Expose update, rollback, and removal only after the BDFS storage lifecycle implements those operations safely.

## Authority boundaries

KPort may discover, query, preview, and request installation of packages that BDFS has already accepted. It cannot mark evidence trusted, make a blocked package eligible, rewrite release provenance, or publish into the namespace.

This first slice is a catalog and integration contract. It does not register a Discover backend, publish AppStream repositories, install packages, or activate a KDE service.


## Metapackage collections

KPort can present BDFS metapackages as KDE-first collections in Discover, similar in user experience to KDE metapackages. A metapackage is an explicit, revision-pinned set of individually eligible repository packages; it is not a wildcard over all mirrored repositories. Every component must independently pass FSA's full-pipeline, mirror, Rust-build, and trusted-provenance gates. KPort displays the component list, compatibility, and provenance and never promotes a blocked component.
