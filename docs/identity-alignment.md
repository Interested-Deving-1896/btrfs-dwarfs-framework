# BDFS identity-alignment adapter

Status: **design baseline; offline/read-only**. Coordinated by [FSA #1660](https://github.com/Interested-Deving-1896/fork-sync-all/issues/1660).

## Existing contracts to preserve

BDFS already has typed filesystem and composition concepts. In particular, schemas/bdfs/directory-tree-manifest.schema.json identifies a manifest and root kind, and records relative paths, entry types, modes, file sizes and SHA-256 values. Those path and content fields must not be reinterpreted as the logical identity of a source tree, filesystem, image or build.

## BDFS identity domains

| Domain | Native identity / evidence | Keep distinct from |
|---|---|---|
| Repository/source tree | Provider repository ID, exact commit SHA, submodule source and revision | Checkout path and branch name |
| Blended namespace member | BDFS profile/member ID plus manifest provenance | Mountpoint or display name |
| Filesystem tree | Manifest ID, root kind, canonical tree manifest digest | Device path, mount path, inode-like observations |
| File/content object | SHA-256 of declared file bytes and size | Owning project or package identity |
| Build input | Source identity, exact revision, build recipe and dependency pins | Human-readable version alone |
| Image/output | Artifact digest, format, build manifest and producing revision | Filename, tag, registry URL |
| Composition | Composition/profile identity and ordered typed input relationships | Resulting image digest alone |

## Adapter rules

1. Preserve BDFS-native manifest IDs and existing schema versions.
2. Treat paths as scoped locators; the same path in two roots is not the same entity.
3. Treat a file digest as content identity only for the declared byte subject.
4. Represent overlays, imports, image derivation and build inputs as typed lineage.
5. Bind every snapshot to exact source commits and manifest digests.
6. Return unsupported or needs-review when no authoritative identity exists; do not synthesize identity from paths or names.

## Offline acceptance fixtures

Include path reuse across roots, identical content from different sources, changed content under a stable source identity, renamed source locators with unchanged provider IDs, missing source revision, changed dependency pin, broken overlay lineage and duplicate manifest IDs.

No BDFS image creation, mount, filesystem mutation, import/export, publication or deployment is part of this adapter baseline. No runtime registration is implied.
