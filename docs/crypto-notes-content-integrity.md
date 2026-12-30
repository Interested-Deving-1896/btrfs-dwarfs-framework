# crypto-notes immutable research snapshot handling

BDFS may provide content-addressed storage and isolated snapshot facilities for crypto-notes. It does not decide cryptographic correctness, license eligibility or source execution policy.

## Pinned source
- Commit/tree: a9d52cd52f439085d5bcb306a8c318cd258878e9
- The earlier recursive inventory recorded 54,740 entries (50,550 blobs; 4,190 trees) and 535,256,474 aggregate blob bytes.
- The pinned `notes/` tree (`4ecb18cf25e7c2165de5a44781afb575aa3b4a35`) contains **223 numbered topic directories**. The earlier description of this as “one substantive note” was inaccurate and is withdrawn. Detailed static soundness/generated-vector review has so far focused on `000001-threshold-ml-dsa`; the other topics remain subject to their own inventory and review.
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

## Research-state and execution hazards

The note's own soundness account says its proof coverage varies by design: many bounds are argued on paper; the Lean developments rely on explicit hardness, random-oracle, idealization, tooling and processor-model assumptions; Rust refinement uses translation tooling and laws; timing for crates is tested rather than generally proved. Machine-code results cover only four programs in two honest-majority Moulin forms on x86-64 and AArch64. BDFS manifests must preserve these scope distinctions rather than label a snapshot or its contents simply “verified”.

The research also identifies nonce reuse, cloned processes, restored disks, rollback, stale counters, missing erasure and committee/key misbinding as security hazards. Any future isolated workspace must therefore be treated as a research sandbox only: no production keys, no signing service, no persistent secret state, no network, no shared runner credentials, and no automatic promotion. A content digest or immutable snapshot protects byte identity; it does not enforce protocol duties or protect runtime secrets.



## Verified input provenance

The canonical Framework audit records independent byte-level verification of all 19 SHA-256 input digests in the pinned threshold ML-DSA `cases.txt` header against exact upstream refs. This is static provenance correlation for the current small input set only; it does not establish legal rights, output correctness, cryptographic security, or authorization to execute. See [the Framework generated-vector provenance audit](https://github.com/Interested-Deving-1896/Agnostic-Unified-AI-Agent-Framework/blob/main/docs/crypto-notes/generated-vector-provenance-audit.md).

## Shared provenance manifest

BDFS manifests should serialize the canonical Framework provenance schema v1.0.0: [`crypto-research-artifact.schema.json`](https://github.com/Interested-Deving-1896/Agnostic-Unified-AI-Agent-Framework/blob/main/schemas/crypto-research-artifact.schema.json). Preserve Git tree/blob identity separately from optional SHA-256 content digests. Schema validation confirms record shape only; it does not authenticate the source, clear licensing, or prove cryptographic correctness. Immutable storage must preserve unknown and unreviewed states without upgrading them.
