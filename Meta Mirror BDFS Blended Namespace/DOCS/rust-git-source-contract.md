# FSA Rust Git-Source contract

The BDFS FSA backend accepts the **Rust-Git-Source** manifest (`fsa-rust-git-source-v1`) produced by FSA's Git-Source-To-Rust gate. A raw Git-Source acquisition manifest or pre-flush source release is not a BDFS input.

## Mandatory upstream gates

- FSA Git-Source acquisition and immutable source identity.
- Agnostic Git Repository Verified Release Build eligibility.
- Completed FSA Full Chain Flush: `Full Chain Flush`, `live` execution mode, successful conclusion, complete stage inventory, and every required phase successful.
- Exact same 40-character source revision across acquisition, flush and Rust adapter build.
- Project-specific locked, network-disabled Rust adapter output with Cargo.lock and artifact SHA-256 digests.
- Trusted verifier identity and statement digest.

The schema intentionally rejects `plan`, `rehearsal`, failed, skipped, incomplete, or revision-mismatched flush evidence. BDFS independently validates the manifest contract; it does not trust a caller's claim that a source is ready.

## BDFS role

This is an input contract only. It does not enable live ingest, persistent storage, index publication, provider writes or namespace mutation. Existing AMVRBE package/metapackage contracts remain separate and are not silently replaced by this Rust Git-Source contract. A future ingest adapter must validate both this schema and the BDFS namespace policy before any write, with fresh #1011 authorization.
