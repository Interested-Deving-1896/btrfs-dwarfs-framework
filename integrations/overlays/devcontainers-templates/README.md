# BDFS devcontainers-templates overlay

This directory is the BDFS-owned integration overlay paired with the upstream submodule `devcontainers-templates` as declared in `integrations/overlay-registry.json`.

This scaffold intentionally contains no copied upstream payload yet. Add BDFS-specific adapters, patches, build metadata, and integration glue here through an explicit reconciliation change. Do not copy upstream files over this directory blindly; use the Integrations Overlay Engine plan and preserve provenance for the exact submodule commit.
