# ASCE adapter contracts

This document defines the first adapter boundaries. It is deliberately a contract, not an assertion that any provider is already connected or qualified.

## Shared adapter interface

Every adapter must expose a versioned capability declaration and implement these conceptual operations:

- `discover()`: return provider identity, API/protocol version, endpoint identity and supported capabilities without reading user file contents.
- `inspect_capabilities()`: report supported operations and relevant limits; never infer support from a repository name or a successful TCP connection.
- `plan(operation, scope)`: produce a deterministic plan with explicit resources, side effects, required permissions, expected consistency and rollback/compensation limits.
- `execute(plan, authorization)`: unavailable in the initial adapter milestone. A future implementation must enforce authorization again at execution time and produce a tamper-evident evidence record.
- `verify(result)`: independently verify the postcondition; a successful HTTP response alone is not proof that a multi-step operation completed correctly.

Required adapter metadata:

- stable adapter ID and contract version;
- canonical source, immutable source revision, license and provenance;
- provider/API version range and tested version;
- supported target OS/architecture/runtime;
- declared capabilities, unsupported capabilities and known limitations;
- authentication mechanism and external secret reference (never secret material);
- endpoint trust policy, TLS policy and network boundary;
- consistency, pagination, retry, rate-limit and idempotency semantics;
- data classification, encryption boundary, retention, deletion and export behavior;
- test evidence, qualification scope, operator and qualification expiry/review date.

Unknown, unimplemented or untested behavior must be reported as unsupported/unknown, never silently treated as supported.

## Nextcloud collaboration/files adapter

### Intended role

Connect to a user-operated Nextcloud server for files, folders, metadata and explicitly enabled collaboration capabilities. This adapter is independent from IPFS and from the historical `files_external_ipfs` app.

### Implemented discovery slice

`scripts/bdfs-asce-nextcloud.py` currently performs only unauthenticated HTTPS `GET /status.php` discovery:

- HTTPS is mandatory; URL credentials, query strings, fragments, malformed authorities, control characters, backslashes, malformed percent-encoding, encoded traversal/separator/control characters and dot-segment paths are rejected.
- TLS certificate verification remains enabled using Python's default HTTPS context.
- Redirects are rejected rather than followed.
- Ambient HTTP/HTTPS proxy environment settings are bypassed so the explicitly configured endpoint is contacted directly.
- Timeout and response size are bounded; JSON and installed/version fields are validated.
- No authentication, user enumeration, WebDAV, OCS, app discovery, file metadata or content access is implemented.
- Tests use a mocked transport and synthetic responses; no live server was contacted.

This is a discovery prototype, not a qualified Nextcloud files adapter.

### Protocol boundary for future work

- Negotiate and record the server version before relying on version-sensitive behavior.
- Use documented server interfaces such as WebDAV for file operations and OCS APIs for supported application/administration capabilities.
- Treat app-specific APIs as optional capability modules with their own version and permission requirements.
- Use a dedicated least-privilege service identity or app password where supported; credentials are supplied only through an external secret provider.
- Require HTTPS with certificate validation. Do not accept self-signed or invalid certificates by default.
- Keep user identity, group membership, sharing permissions, federation and encryption semantics native to Nextcloud.
- Use ETags, file IDs and server-provided change metadata for reconciliation; do not assume event delivery is complete or ordered.

### Capability tiers

| Tier | Capabilities | Initial status |
|---|---|---|
| Discovery | server identity/version from public status endpoint | Implemented prototype; mock-tested, not qualified |
| Metadata read | bounded directory listing, metadata, ETag/change tokens | Contract only |
| Content read | explicit file download with bounded scope and integrity verification | Disabled pending authorization |
| Content write | upload/create/replace | Disabled pending authorization |
| Collaboration | share links, ACLs, groups, circles, federation | Disabled; separate authorization and review |
| Administration | users, apps, server configuration | Unsupported by default |

### Required safety rules

- A metadata listing must have an explicit root scope, pagination bound and maximum result count.
- A download must identify exact file IDs/paths, destination, byte limit and integrity expectations.
- A write must define overwrite behavior, conflict policy, temporary upload cleanup and post-write verification.
- Never use a broad administrator token for ordinary file access.
- Do not infer end-to-end encryption from TLS or server-side encryption.
- A Nextcloud deletion response does not prove deletion from snapshots, replicas, backups or clients.
- Federation and share-link creation are disclosure operations and require a separate authorization scope.

## IPFS Kubo local-node adapter

### Intended role

Interact with an explicitly configured, operator-controlled Kubo node. Kubo is a local protocol implementation, not a hosted storage provider and not a substitute for an independent pinning/backup policy.

### Endpoint trust

The implementation, `scripts/bdfs-asce-kubo.py`, accepts only explicit loopback IP-literal HTTP endpoints. It supports version/identity discovery and an opt-in `inspect_repository()` call to Kubo `repo/stat`; that call returns only non-negative aggregate counters and an optional bounded repository-format version, discarding `RepoPath`. Both paths are read-only and mock-tested, not qualified. This is not a general remote-node adapter.

- Default to a loopback endpoint or a separately configured private management network.
- Reject public IP addresses, public gateways and untrusted remote RPC endpoints by default.
- Never expose the Kubo RPC API to the public Internet.
- Require TLS and authenticated transport for remote private-network endpoints.
- Verify the node identity and API version before using it.
- The HTTP RPC API is privileged control-plane access. Do not treat browser gateway URLs as RPC endpoints.
- Apply request timeouts, response-size bounds, concurrency limits and node resource quotas.

### Capability tiers

| Tier | Operations | Initial status |
|---|---|---|
| Discovery | version and node identity via loopback-only prototype | Implemented prototype; mock-tested, not qualified |
| Discovery (extended) | `repo/stat` aggregate counters (`RepoSize`, `StorageMax`, `NumObjects`, optional repository format version); local path is discarded | Implemented read-only prototype; mock-tested, not qualified |
| Read metadata | inspect known CID metadata and local pin state | Contract only |
| Read content | retrieve exact CID with byte/depth limits and integrity verification | Disabled pending authorization |
| Add/publish | add content, announce/provider discovery | Disabled; public disclosure risk |
| Pin/unpin | mutate local retention/persistence state | Disabled; explicit per-CID authorization |
| Routing/admin | peer, swarm, config, repo maintenance | Unsupported by default |

### Content and persistence semantics

- A CID identifies content; it is not an access-control token, secret, encryption key or proof of availability.
- A local pin proves only that the selected node reports a local pin state. It does not prove independent replication, disaster recovery or future retrieval.
- A successful add may publish provider/metadata information depending on node/network configuration. Treat publication as a disclosure operation.
- Unpinning may make content eligible for garbage collection on that node; it does not erase other copies.
- Private content must be encrypted before publication using an independently reviewed encryption design. Do not place encryption keys in CIDs, manifests, logs or adapter evidence.
- For production qualification, verify retrieval from an independently controlled second node and test recovery after node loss.

## Cross-provider transfer contract

Cross-provider movement is a distinct workflow, not a generic filesystem copy.

A transfer plan must declare:

1. source provider, account/tenant, object IDs and exact version/ETag;
2. destination provider, account/tenant, path/bucket/namespace and region;
3. byte count, content hash algorithm and expected digest;
4. encryption-at-rest and end-to-end encryption requirements;
5. source and destination authorization scopes;
6. conflict/overwrite policy, temporary object naming and cleanup;
7. retention and deletion behavior at both ends;
8. retry/resume behavior and idempotency key;
9. verification evidence and failure compensation limits.

No transfer starts unless source read and destination write are both explicitly authorized. A transfer must not delete the source by default. A move is modeled as verified copy followed by a separately authorized source deletion.

## Qualification gates for first adapters

1. Contract/schema tests and deterministic plan tests.
2. Mock-server tests for success, pagination, throttling, malformed responses, timeout and partial failure.
3. Security tests for endpoint allowlists, TLS verification, secret redaction and path/URL validation.
4. Compatibility tests against explicitly pinned server/node versions.
5. Isolated disposable-instance integration tests with synthetic data.
6. Recovery, backup and independent-replica verification.
7. Operator review and scoped authorization before any real account or data is used.

Until every gate is evidenced for a specific version and deployment profile, the adapter remains declared or experimental, not qualified.
