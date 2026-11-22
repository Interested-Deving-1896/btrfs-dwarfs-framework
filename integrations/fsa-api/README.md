# BDFS API extension for FSA Multi-API

This is a BDFS-owned API extension. It is not an FSA-owned copy of BDFS logic.

## Contract

- Route manifest: `config/routes.yml`
- Adapter implementation: `adapters/`
- Data authority: `integrations/registry/integrations.json`
- Validation authority: `scripts/validate-integration-registry.py`

The routes expose read-only list, inspect, validate, provenance, compatibility and status operations. They do not mutate registry entries or Git submodule pins and do not perform imports, exports, publication, activation, host operations, secret access or source synchronization.

## Query parameters

- `GET /api/bdfs/integrations` — list inventory.
- `GET /api/bdfs/integrations/inspect?id=<integration-id>` — inspect one record.
- `GET /api/bdfs/integrations/validate` — compare the inventory against Git submodule pins using the existing validator.
- `GET /api/bdfs/integrations/provenance?id=<integration-id>` — provenance status/evidence.
- `GET /api/bdfs/integrations/compatibility?id=<integration-id>` — declared compatibility status.
- `GET /api/bdfs/integrations/status` — aggregate status counts.

Validation is read-only and requires a Git checkout containing the submodule gitlinks. No network fetch is performed. Missing or unverified evidence remains unverified; the API does not promote status values.

## FSA Multi-API integration

FSA supplies the Multi-API composition engine and a consumer opt-in. BDFS owns this route manifest and adapter implementation. The FSA template must not overwrite these files. The BDFS entry remains disabled in FSA's generic example until both repositories pass cross-repository contract tests and a reviewed consumer configuration explicitly enables it.
