# BDFS ↔ AQCE Integration Boundary

AQCE is an optional userspace quantum-computing integration. BDFS may package or expose the AQCE client/planner in a blended namespace, but it does not own quantum-provider APIs, credentials, job scheduling, authorization or billing.

## Initial integration state

- Offline AQCE planning and mock/replay are the only enabled modes.
- Simulator SDKs are optional environment dependencies and must be installed only by an explicit package/environment selection.
- Remote provider adapters remain disabled until separately authorized and must resolve credential references through an approved external secret boundary.
- BDFS storage snapshots may preserve circuit inputs and provenance manifests; they must not silently capture credential material, provider tokens or sensitive execution output.
- No kernel module, filesystem hook, mount, or host mutation is needed for a cloud quantum API.

## Namespace contract

Expose AQCE as an optional userspace integration, for example under a BDFS blended namespace such as `/usr/lib/bdfs/integrations/aqce` or an environment-specific equivalent. The actual install path must follow BDFS's canonical packaging and namespace conventions; this document does not create a new global namespace or installer.

The integration consumes the versioned UAAPI request/plan contract and FSA lifecycle/authorization contracts. It must not implement a second provider registry or scheduler.

## Provenance and data handling

Store only explicit circuit artifacts, their content hashes, selected framework/backend identifiers, declared capabilities, compiler metadata, and redacted result provenance. Apply BDFS retention and snapshot policy to user data. Treat provider output as untrusted input and do not persist secrets in snapshots or support bundles.

## Acceptance

- BDFS can include AQCE as an optional userspace component without making it a core boot/runtime dependency.
- Offline planning works without provider SDKs or credentials.
- Mock and simulator outputs are clearly distinguished from QPU/annealer results.
- Unsupported backend capabilities block planning rather than silently changing circuit semantics.
- No BDFS host, mount, namespace or package mutation is part of the initial offline implementation.
