# BDFS Integrations

See the [repository integrations overview](../README.md#integrations) and the [Integrations Overlay Engine architecture](../docs/architecture/integrations-overlay-engine.md).

The authoritative upstream-to-overlay mapping is [overlay-registry.json](overlay-registry.json). Each registered upstream Git submodule has a separate BDFS-owned overlay directory. Use the offline planner:

```sh
python3 integrations/overlay_engine/plan.py
```

This initial version validates and plans only. It does not fetch or copy upstream content, overwrite overlays, or move Gitlink pins.
