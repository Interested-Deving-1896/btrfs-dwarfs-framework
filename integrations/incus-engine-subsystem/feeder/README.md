# Incus Engine Subsystem → BDFS artifact feeder

This is a read-only, offline verifier for the first supported hand-off boundary. It does not build component repositories, mount artifacts, invoke BDFS workspace commands, call Incus, publish images, or activate IncusOS updates.

## Flow

1. Export/fetch the authoritative upstream `components.yml` into a local, reviewed snapshot. The feeder never silently substitutes a second component registry.
2. Build an artifact in the owning component's own pipeline and produce a manifest conforming to `artifact-manifest.schema.json`.
3. Pin the source to a full Git commit SHA; declare target platform and architecture from the build output, not the verifier host.
4. Run the verifier. It checks registry identity and component membership, the Linux-only allowlist, immutable source revision, platform, format, file size, SHA-256, provenance, license, and archive member safety.
5. Only a separately reviewed adapter may translate a verified artifact into an Incus image. Import, publication, instance creation, update, and reboot remain separate gated actions.

## Current allowlist

Only `linux-toolkit` is currently eligible for IncusOS intake, and only when the artifact explicitly declares a Linux target. Android/Waydroid, macOS, Windows, and `image-server` are separate lanes and are rejected as IncusOS rootfs inputs.

## Offline invocation

```sh
python3 -m pip install -r integrations/incus-engine-subsystem/feeder/requirements-feeder.txt
python3 integrations/incus-engine-subsystem/feeder/validate_artifact.py \
  --registry components.yml \
  --manifest artifact-manifest.json \
  --artifact payload.tar.gz \
  --report intake-report.json
```

The registry file is an input snapshot from upstream `Interested-Deving-1896/Incus-Engine-Subsystem`; this repo does not vendor component implementations or claim the snapshot is automatically refreshed. Keep its commit/retrieval provenance alongside the CI input.

A successful report means only that the supplied local file passed this verifier. It is not a signature/attestation trust decision, build reproducibility proof, Incus compatibility test, or authorization to import/publish/update. The report explicitly records `execution: none`, `imported: false`, and `published: false`.

## IncusOS boundary

The existing `integrations/incus-os/bdfs-incusos.sh` has state-changing `import` and `update` commands. This feeder never calls them. Its declared target architecture is validated from the manifest; it must not be inferred from `uname -m` on the machine running intake.
