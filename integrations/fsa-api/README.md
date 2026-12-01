# BDFS API extension for FSA Multi-API

This is a BDFS-owned API extension. It is not an FSA-owned copy of BDFS logic.

## Contract

- Route manifest: `config/routes.yml`
- Adapter implementation: `adapters/`
- Data authority: `integrations/registry/integrations.json`
- Validation authority: `scripts/validate-integration-registry.py`

The routes expose read-only list, inspect, validate, provenance, compatibility and status operations. They do not mutate registry entries or Git submodule pins and do not perform imports, exports, publication, activation, host operations, secret access or source synchronization.

Every response uses a stable JSON envelope with `ok`, `code`, and either `data` or `error`. The `code` field is an application-level result code (for example, 404 for a missing registry entry or 409 for failed validation); it is **not** a claim about the HTTP transport status. Actual HTTP status mapping must be defined and tested by the selected FSA/UAAPI backend before runtime activation.

## Authentication

Every route is marked `auth: true`, and the adapter independently enforces authentication before reading the registry or running validation. Configure either:

- `BDFS_INTEGRATIONS_AUTH` — dedicated BDFS integration API token (takes precedence); or
- `UAA_AUTH` — shared UAAPI bearer token.

Clients must send either `Authorization: Bearer <token>` or `X-API-Key: <token>`. If neither server token is configured, the adapter fails closed with application code 503. Missing or invalid client credentials return application code 401. Do not put token values in manifests, route files, logs or build artifacts.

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
