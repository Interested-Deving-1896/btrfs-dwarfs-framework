# BDFS Agnostic Polling Engine integration

BDFS consumes the shared APE policy for read-only observation of OS, kernel,
driver, runtime, service, and storage state. BDFS remains the owner of its
system-specific probes and must report provenance and capability boundaries.

The initial TypeScript module at `src/engine/agnostic-polling.ts` provides
pure interval validation, bounded exponential backoff, UTC/epoch deadline
planning, pause handling, and due checks. It does not create timers, spawn
processes, access the network, read privileged state, or mutate the host.

Before adding live probes, integrate with BDFS's existing authorization and
approval gates, protected credential references, audit/event bus, and daemon
security boundary. Polling must not imply permission to remediate or deploy.
