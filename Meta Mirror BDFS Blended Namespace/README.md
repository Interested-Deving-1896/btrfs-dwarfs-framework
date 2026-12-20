# Meta Mirror BDFS Blended Namespace

The Meta Mirror BDFS Blended Namespace is the content-addressed package namespace for repository releases that have passed FSA's complete pipeline and mirror verification gates and a project-specific Rust build attestation.

This is a shared namespace contract, not a second synchronization system.

## Backends

- FSA Backend: supplies source revision, AFPAE assembly provenance, full-pipeline evidence, mirror-run evidence, Rust build evidence, and the release eligibility manifest.
- KPort Backend: presents eligible packages to KDE users through KDE-first discovery and package-management integration. KPort is a consumer, not a release authority.
- Shared: schemas, package identities, attestations, compatibility metadata, and immutable indexes.

## Directory map

- FSA Backend/: FSA evidence intake and release-manifest contract.
- KPort Backend/: KDE-first catalog and client contract.
- shared/: package schema, provenance, compatibility, and index contracts.
- services/: hybrid BDFS client/server engine interface.
- packages/ and indexes/: reserved for future immutable package objects and generated indexes; this initial change does not populate or publish them.

## Eligibility invariants

1. The AFPAE result must be verified for the required full-pipeline workflow group.
2. The mirror run and every required mirror destination must succeed for the exact same source commit SHA.
3. A Rust build attestation must bind the exact source revision, profile, target, toolchain, Cargo.lock digest, and output artifact digest.
4. Trusted verification must validate the evidence statement; self-asserted JSON is not sufficient.
5. Any missing, stale, failed, partial, or mismatched evidence blocks ingestion.
6. An eligible manifest is not permission to publish, install, activate, or mutate a namespace.

## Hybrid service model

The service exposes a local client interface and a server-side namespace provider through the same package contract. The client validates and requests packages; the server validates, stores, indexes, and serves immutable package objects. This initial implementation defines a Rust core contract and deterministic validation primitives only; it does not yet mount filesystems, persist packages, expose network endpoints, or write a live namespace.

## Safety

No provider writes, package publication, namespace mutation, mirror propagation, deployment, or merge is performed by this change. Live ingest requires separate #1011 authorization at the final write boundary.


## KDE-style metapackages

Individual repositories are packaged as independently verified components. A separate metapackage manifest composes an explicit, revision-pinned set of those component package IDs, with a deterministic component-set digest and compatibility metadata. This gives KPort a KDE-metapackage-like collection layer without weakening per-repository eligibility. No wildcard or implicit repository inclusion is allowed, and every component must independently pass all release gates. The schema is in shared/metapackage.schema.json; publication and namespace mutation remain disabled.


## Offline metapackage composition

BDFS includes a local composer at scripts/meta_mirror_metapackage.py. It accepts only individually eligible FSA package manifests, independently recomputes each package ID from the canonical source/provenance identity, rejects missing or mismatched full-pipeline/mirror/Rust/trust evidence, and emits a deterministic collection manifest with a sorted component-set digest. The composer never accesses the network or publishes the result.

Example:

    python3 scripts/meta_mirror_metapackage.py \
      --component /path/to/fsa-package.json \
      --component /path/to/another-package.json \
      --collection-id kde.neon.core \
      --name "KDE Neon Core" \
      --architecture amd64 --architecture arm64 \
      --edition neon-user \
      --output /tmp/kde-neon-core.metapackage.json

Run the combined offline Rust and composer tests with:

    make meta-mirror-test

The Rust core validates typed package and metapackage descriptors; the Python composer parses manifests and recomputes SHA-256 package/component identities. Signature verification and live namespace ingest remain separate future adapters.
