# Hybrid Client/Server Engine

The BDFS Meta Mirror service is a single contract with two deployment roles:

- **Client role:** discovers package indexes, fetches package manifests, verifies content digests, and requests read-only package access.
- **Server role:** validates FSA manifests, stores immutable content-addressed objects, maintains indexes, and serves read-only package data.

The client and server share the Rust validation core and package-identity contract. FSA generates the content-addressed package ID; the current Rust core validates identifier shape and eligibility fields but does not yet recompute SHA-256 identities or parse the JSON manifest itself. Transport and persistence adapters must not weaken the package schema or provenance checks.

## Planned service boundaries

- Local Unix socket / CLI adapter for workstation and KDE clients.
- Read-only HTTP API adapter for remote catalog and package retrieval.
- BDFS storage adapter for immutable object persistence and namespace indexing.
- KPort adapter for KDE Discover and AppStream-compatible catalog metadata.
- FSA intake adapter for verified release manifests.

The initial Rust crate in this directory provides the shared validation core and client/server traits. It is not yet a network daemon, filesystem mount, or persistent store.
