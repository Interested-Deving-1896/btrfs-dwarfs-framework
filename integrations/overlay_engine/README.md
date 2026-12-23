# BDFS Integrations Overlay Engine

The engine coordinates the two representations of an integration:

- **Upstream submodule:** independently maintained source, pinned by a full Git commit SHA.
- **BDFS overlay directory:** BDFS-owned adaptation and integration work, kept separate from upstream history.

The registry at `integrations/overlay-registry.json` records each pair, its upstream URL, the current Gitlink pin, and its BDFS overlay path.

## Intended lifecycle

1. Fetch/materialize the exact submodule commit in an isolated staging area.
2. Compare staged upstream content with the BDFS overlay.
3. Identify upstream additions/updates separately from BDFS-owned modifications.
4. Stop on conflicts; never silently overwrite or delete overlay content.
5. Reconcile changes explicitly, then update the Gitlink pin and provenance together.
6. Validate the overlay and record the resulting commit and source pin.

The planner is deliberately **offline and plan-only**. It validates the registry and emits a deterministic synchronization plan. It does not fetch remote repositories, copy files, modify submodules, write overlays, or update pins.

## Run

```sh
python3 integrations/overlay_engine/plan.py
python3 integrations/overlay_engine/plan.py --output /tmp/bdfs-integrations-plan.json
```

## Layout contract

```text
integrations/
  overlay-registry.json
  overlay_engine/                 # engine implementation (BDFS-owned)
  <integration>-upstream/         # upstream submodule where already named this way
  <integration>/                  # BDFS overlay for paired integrations
  overlays/<integration>/         # BDFS overlay for other registered submodules
```

Existing submodule paths are retained in this proposal to avoid a mass Gitlink relocation. The registry makes the pairing explicit. A later migration can normalize all upstream paths under a common `upstream/` namespace after a dedicated compatibility and mirror review.

## Invariants

- Full 40-character immutable commit pins; no floating branch references.
- Upstream and overlay paths are distinct and remain under `integrations/`.
- No implicit overwrite, deletion, merge, commit, or push.
- Overlay conflicts require explicit reconciliation.
- The upstream snapshot and resulting overlay commit must remain traceable to one another.
- Existing local-only integrations are not assigned invented upstream repositories; they can be registered when their upstream source is identified.

## Three-way inventory comparison

`compare.py` accepts three JSON objects mapping relative file paths to SHA-256 content digests: the common upstream baseline, candidate upstream, and current overlay. Missing paths represent deletions. It reports unchanged, converged, upstream-only, overlay-only and conflicting changes. It does not apply changes or infer a baseline.

```sh
python3 integrations/overlay_engine/compare.py --baseline baseline.json --upstream upstream.json --overlay overlay.json
```

Exit status 0 means no conflicts, 1 means conflicts, and 2 means invalid input. A conflict-free report is not approval to overwrite files. Inventories must be generated from verified snapshots; file modes, symlinks, renames and provenance require separate handling before any apply stage. No live synchronization or pin updates are implemented.

## Snapshot inventory

`python3 integrations/overlay_engine/snapshot.py DIRECTORY` emits a sorted SHA-256 inventory of regular files in an already materialized directory, excluding .git metadata. Symlinks and special files are rejected. Use only stable, isolated snapshots. This does not verify the Git commit, file modes or provenance, and is not an apply mechanism. The caller must establish the baseline and source identity separately.
