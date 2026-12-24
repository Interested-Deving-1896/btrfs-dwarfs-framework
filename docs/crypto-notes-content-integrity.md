# crypto-notes immutable research snapshot handling

BDFS may provide content-addressed storage and isolated snapshot facilities for crypto-notes. It does not decide cryptographic correctness, license eligibility or source execution policy.

## Pinned source
- Commit/tree: a9d52cd52f439085d5bcb306a8c318cd258878e9
- 54,740 entries (50,550 blobs; 4,190 trees); 535,256,474 aggregate blob bytes.
- No source code or scripts were executed or imported.

## Storage and integrity
1. Preserve original Git tree identity and per-blob Git SHA.
2. Optionally compute SHA-256 over retrieved bytes beside, not instead of, Git object identity.
3. Store immutable read-only snapshots; represent updates as new versions.
4. Record path, size, type, license evidence, third-party provenance and review state.
5. Verify byte identity on retrieval and report missing, changed or truncated objects.
6. Quarantine executable source, scripts, dependencies, benchmarks and binaries from general build pipelines.

A digest demonstrates that bytes match a recorded digest. It does not authenticate an author, establish licensing or demonstrate algorithm security.

Any future test environment must be disposable, unprivileged, network-denied, secret-free, resource-limited and explicitly approved after threat-model review. Do not substitute a privileged container or ordinary CI runner. No package installation, build, test, proof, benchmark or execution is part of this proposal.

The source README describes MIT/CC0 dual licensing but excludes third-party material. Keep uncertain material link-only until file-level rights and attribution are established.