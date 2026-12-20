# BDFS Security Assessment Evidence Contract (Draft)

**Status:** proposal only — schema version `0.1.0-draft`.  
**Decision authority:** BDFS maintainers and designated independent reviewers.  
**Runtime status:** not activated; no provider data is accepted or qualified by this proposal.

## Purpose

Define a provider-neutral representation for security-assessment evidence that can be mapped from scanners and assessment systems without making any provider the canonical data model. The proposal is intended to support a later ARTEX → UAAPI → BDFS → FSA-API path.

This file and the accompanying schema are review artifacts. They do not establish a stable BDFS API, compatibility promise, or approval to ingest live security data.

## Ownership boundaries

- **ARTEX:** owns assessment execution, task lifecycle, and its native findings.
- **UAAPI:** owns the ARTEX MCP transport adapter, strict read-only tool allowlist, bounds, normalization, and provider-to-contract mapping.
- **BDFS:** owns the provider-neutral evidence contract, provenance, validation, retention/qualification policy, and any eventual BUN mapping.
- **FSA-API:** may consume only BDFS output that has passed the accepted BDFS validation and qualification process.

No layer may use this contract to expose ARTEX task creation, finding retests, scope mutation, worker control, shell, Docker, browser/proxy execution, or other operator actions.

## Required record groups

| Group | Purpose |
|---|---|
| `provider` | Source identity and adapter version |
| `assessment` | Kind, lifecycle status, optional timestamps and policy |
| `subjects` | Explicit assessed subjects and stable identifiers |
| `findings` | Normalized severity/status/category, optional location and evidence references |
| `coverage` | Complete/partial/unknown coverage plus exclusions and limitations |
| `provenance` | Source revision, retrieval time, payload digest, mapper identity/version |
| `qualification` | Explicit qualification state and review provenance |

## Safety and integrity requirements

1. **Default unqualified.** New records must start as `unqualified`; mapping success is not qualification.
2. **No implicit promotion.** Only an independently reviewed BDFS process may set `qualified`, with reviewer, timestamp, and policy ID recorded.
3. **Preserve uncertainty.** Unknown severity, status, coverage, and assessment state remain representable. Adapters must not invent values.
4. **Preserve source identity and semantics.** Keep provider finding IDs and source revision where available; do not replace them with unstable array positions. Preserve source-reported severity, status, confidence, and category in bounded `source_values` separately from normalized BDFS classifications.
5. **Digest evidence, do not inline secrets.** Evidence is referenced by digest. Raw credentials, tokens, cookies, exploit payloads, private keys, and sensitive egress metadata must not be copied into normalized records.
6. **Bound and redact.** Adapters must impose response-size, string-length, array-count, and time bounds before normalization; redact sensitive values before persistence.

The draft schema also caps normalized collection sizes: 256 subjects, 10,000 findings, 1,000 evidence references per finding, 1,000 included and 1,000 excluded coverage entries, 256 coverage limitations, and 256 qualification reasons. These are contract-level ceilings, not recommended provider page sizes; adapters should use lower per-request and aggregate limits where practical.
7. **No remote dereference.** A locator is inert metadata. Consumers must not automatically fetch URLs or execute referenced artifacts.
8. **Strict extensions.** Provider extensions are namespaced and cannot override normalized fields.
9. **No scope expansion.** Subjects and coverage describe the approved assessment; the contract is not authorization to change scope or initiate work.

## ARTEX mapping notes (proposal)

- ARTEX task identity maps to `assessment_id`; native task state maps to `assessment.status` only through an explicit reviewed mapping table.
- ARTEX findings map to `findings[]`; preserve native finding IDs in `finding_id` or a documented provider reference. Do not infer severity when ARTEX does not supply it.
- Task coverage maps to `coverage`; distinguish completed coverage from partial, excluded, and unknown coverage.
- Source commit/version and retrieval timestamp belong in `provenance`.
- Egress allowlist/proxy-decision metadata is sensitive and must be omitted or separately redacted/access-controlled. It is not ordinary finding evidence.
- ARTEX reports may contain sensitive target or exploit details. Store only the minimum approved, redacted evidence references needed for audit.

## Qualification and BUN

This draft deliberately does not define BUN fields or assert a BUN mapping. BUN mapping must be a separate reviewed extension once BDFS maintainers decide which evidence semantics are stable. An adapter must not label an ARTEX record BDFS-qualified merely because it validates against this draft schema.

## Validation

The schema uses JSON Schema Draft 2020-12. The lightweight Python test checks schema/fixture invariants using the standard library; it is **not** a complete JSON Schema validator. The BDFS CI profile-validation job now installs the pinned `jsonschema==4.24.0` dependency and runs `tests/security/validate_security_assessment_schema.py`, which performs full Draft 2020-12 schema validation against the synthetic positive and negative fixtures. It also verifies that an unreviewed record cannot be promoted to `qualified`, unknown root fields are rejected, and cross-field invariants hold: assessment completion cannot precede its start, finding line ranges must provide both endpoints in ascending order, and subject identities and finding IDs must be unique. These semantic checks are implemented in the validation harness because portable JSON Schema cannot compare two instance values.

Run the lightweight standard-library guard locally:

```sh
make test-security-contract
```

Run full schema validation in an environment with the pinned `jsonschema==4.24.0` dependency installed:

```sh
python3 tests/security/validate_security_assessment_schema.py
```

The regular `make test` target invokes the lightweight guard before the integration suite. The full validator is run by the CI profile-validation job.

## Adoption gates

- BDFS maintainer review of field semantics, identifiers, retention, and qualification authority.
- Independent security review of sensitive-data handling and provenance.
- Pinned JSON Schema Draft 2020-12 validator and full fixture-based validation in CI.
- UAAPI mapping implementation with synthetic MCP server fixtures only.
- Explicit ARTEX read-only allowlist and deny-by-default policy retained.
- FSA-API integration only after the contract is accepted and UAAPI output is independently validated.
- Separate authorization before any live ARTEX connection, scan, write, or runtime activation.
