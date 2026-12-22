# BDFS Identity Federation Engine

## Purpose

BDFS coordinates a single logical user identity across a host and multiple guest operating systems. The cross-platform key is a stable principal UUID, not a Linux username, UID/GID, Windows SID, Android app UID, macOS UID, home-directory path, or systemd-homed identity file.

The initial interface is the [IES Federated Identity Contract v1](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/pull/27). This BDFS document defines the BDFS side of that boundary; it does not claim a production identity provider exists.

## Ownership and integration

| Existing component | Correct role | Must not be treated as |
|---|---|---|
| `userspace/cli/bdfs_home.c` | Local home-directory BTRFS conversion, snapshot/list/delete and DwarFS demotion | Account provisioning, identity authority, or cross-guest sync |
| `tools/homed/homed-identity-check.sh` | Optional local systemd-homed health/repair helper after security review | Cross-platform identity synchronization or a shared signing-key mechanism |
| BDFS identity registry | Canonical principal UUID, approved non-secret profile attributes, revisions, field ownership, target mappings, policy and provenance | Password vault, OS account database, or privileged command runner |
| BDFS home/data engine | Snapshot, export/import, restore and ownership-fidelity reporting for mapped home data | A mechanism for copying host credentials into guests |
| IES | Incus guest discovery and policy-gated adapter execution | BDFS identity authority |
| KIM | User-facing guest lifecycle and identity mapping client | A second identity database or direct privileged guest executor |
| FSA | Repository/source provenance and orchestration | User authentication or account synchronization |

## Identity data model

- Principal UUID: stable across all platforms and all guest instances.
- Target ID: stable identity for one host/guest instance.
- Native mapping: target-local account name and UID/GID, Android profile/app identity, macOS account UID, or Windows SID.
- Principal revision: monotonic authority revision, with field-level provenance and conflict records.
- State: active, suspended, tombstoned. Deletion starts with a tombstone; physical account removal is a separately approved operation.
- Policy: defines authoritative fields, guest-writable fields, privilege grants, home-data sharing, and reconciliation approvals.

Usernames are labels, not identity keys. A username collision must be resolved explicitly. Equal numeric UIDs on two guests do not prove that the accounts represent the same person.

## Directional model

1. Host → BDFS authority: observations are submitted with target identity, adapter version, revision, and evidence. Only host-owned fields are authoritative.
2. BDFS authority → guest: approved profile changes are planned and then reconciled to a selected target.
3. Guest → BDFS authority: guest-originated changes are proposals unless that field is explicitly guest-writable.
4. Guest ↔ guest: never direct replication. Each direction is mediated by BDFS policy and the canonical principal revision.

This supports multi-directional convergence without creating an uncontrolled multi-master account database. Conflicts involving username, account state, UID/GID/SID, group membership, admin rights, or home ownership are surfaced; last-write-wins is prohibited.

## Read-only registry and Linux observation prototype

The first executable slice is `tools/identity/bdfs_identity.py`:

- `validate` validates the non-secret BDFS registry envelope and principal records against `schemas/bdfs/identity-registry.schema.json`.
- `observe-linux` parses explicitly supplied passwd/group export or fixture files into a target-scoped observation. It uses no NSS lookups and does not default to live `/etc/passwd` or `/etc/group`.
- `plan` compares an observation with explicit target-local mappings and reports matched, unmapped, ambiguous, drifted, collision, and missing states.
- Plans are JSON-only reports. The tool has no account-write, registry-write, Incus transport, or homed integration command.

Example offline invocation:

```sh
python -m pip install -r tools/identity/requirements.txt
python tools/identity/bdfs_identity.py validate \
  --registry examples/identity-federation/registry.example.json
python tools/identity/bdfs_identity.py observe-linux \
  --passwd-file ./fixtures/passwd --group-file ./fixtures/group \
  --target-id host-linux
python tools/identity/bdfs_identity.py plan \
  --registry examples/identity-federation/registry.example.json \
  --observation ./observation.json
```

The registry example and tests contain synthetic identities only. This is a read-only file-backed prototype, not yet a durable multi-process authority service, host account importer, or production migration store. It deliberately does not inspect a real host by default.

## How home storage participates

The account mapping must be resolved before selecting a home path. The BDFS home engine then manages data independently of account provisioning:

- Snapshot before an approved migration or restore.
- Preserve ownership, ACLs, xattrs, symlinks, hardlinks, quotas and encryption metadata where supported.
- Report unsupported/lost metadata and refuse a migration when policy requires fidelity that the target cannot provide.
- Avoid simultaneous writable mounts of one home in multiple guests unless an explicit locking and filesystem-consistency design exists.
- Do not copy password hashes, private keys, systemd-homed signing keys, MFA seeds, recovery codes, tickets, or session tokens as part of home synchronization.

## systemd-homed helper boundary

The existing helper is tightly coupled to Linux systemd-homed. It reads the host identity file, compares the embedded identity timestamp, and can re-sign the embedded file with a local private key, change ownership, restart systemd-homed and invoke `homectl update`.

It is therefore a local repair tool, not a generic adapter. Before any automated use, it needs a separate security review covering at least:

- Root-owned configuration validation; sourcing a shell config file executes its contents.
- Safe handling of usernames and paths passed into embedded Python/shell commands.
- Private-key access, key rotation and signature format compatibility with upstream systemd-homed.
- Atomic file replacement, permissions, ownership, backup and rollback.
- Explicit dry-run/repair modes and audit evidence.
- Service restart and `homectl update` impact, active-user behavior, and failure recovery.

Do not distribute `local.private` or any homed signing key to Incus guests. Do not run the helper as a guest account synchronization hook.

## Phased implementation

### Phase 0 — contract and audit
- Align BDFS and IES ownership and versioned contract.
- Classify the two existing BDFS tools correctly.
- Define platform-local identity mapping, directionality, conflict handling, and credential exclusions.

### Phase 1 — read-only BDFS identity registry (prototype added)
- Added a strict non-secret registry schema, sample record, explicit offline Linux passwd/group parser, deterministic mapping/drift planner, and synthetic negative/positive tests.
- The prototype reads only caller-supplied files and does not persist or mutate the registry.
- Remaining: durable authority storage, authenticated API, field-level provenance history, signed observation evidence, and real-host observation only after a separately reviewed least-privilege design.

### Phase 2 — read-only IES integration (blocked on a contract extension)
- The current IES Runtime Contract v1 reference provider exposes only `instances.inspect`, which requires a known project and instance name. It does not expose a guest-list operation or guest account metadata.
- Therefore BDFS cannot yet safely enumerate guests or claim host/guest identity discovery. Add an explicitly read-only, authorized, bounded `instances.list` operation and then a separate guest-side identity observation capability through an independently reviewed adapter.
- Unsupported OSes must remain visibly unsupported; do not emulate Linux account semantics.

### Phase 3 — approved per-target reconciliation
- Implement one platform adapter at a time.
- Require explicit approval bound to principal revision, target, field set, policy, and plan digest.
- Use transactional staging, idempotency, recovery evidence, and independent post-write readback.
- Start with non-privileged profile attributes; account creation, group membership, suspension, deletion, and privilege grants each need separate capability and policy gates.

### Phase 4 — home-data coordination
- Bind BDFS home snapshots/restore to principal and target mappings.
- Test metadata fidelity and recovery across supported filesystems and guest families.
- Add multi-guest concurrency/locking controls before shared writable home access.

## Current status and safety

The registry is an offline prototype, not a live identity authority. The current BDFS home CLI and homed helper are not identity federation implementations. The IES Runtime Contract v1 and local provider proposals remain drafts; the local provider is read-only and currently lacks guest enumeration and account observation. No account databases, credentials, Incus guests, host filesystems, or home directories were changed.

No live account reconciliation, credential federation, or production activation is enabled. Independent security review and separately authorized live testing are required before write-capable adapters are implemented or enabled.
