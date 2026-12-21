# BDFS Agnostic Automotive Grade Engine

This directory defines the initial AGL provider boundary for the BDFS Agnostic Automotive Grade Engine.

**Current maturity:** documentation and metadata-contract proposal only. No upstream build code is executed, no Gerrit patches are applied, and no vehicle/ECU/hardware operations are provided.

## Upstreams

- AGL website: https://www.automotivelinux.org/
- AGL GitHub: https://github.com/automotive-grade-linux
- AGL Gerrit open, non-WIP changes: https://gerrit.automotivelinux.org/gerrit/q/status:open+-is:wip
- AGL documentation: https://docs.automotivelinux.org/

GitHub and Gerrit are separate source providers. Do not assume that GitHub organization enumeration captures the full AGL source catalog.

## Initial contract

- `schemas/source-record.schema.json` describes provider-neutral source provenance records.
- `fixtures/agl-gerrit-source.example.json` is synthetic fixture data, not a real AGL change.
- The architecture, trust boundaries and qualification gates are documented in [doc/engines/agnostic-automotive-grade-engine.md](../../doc/engines/agnostic-automotive-grade-engine.md).

## Provider rules

1. Pin immutable commit/revision identifiers; branches and tags are discovery hints, not reproducibility guarantees.
2. Gerrit open changes are review candidates only. The initial provider is read-only.
3. Never execute recipes, patches, scripts or CI artifacts from unreviewed upstream changes.
4. Record license and redistribution evidence before mirroring or exporting source/artifacts.
5. Build execution, privileged virtualization, hardware-in-the-loop and all vehicle-facing operations are out of scope for this initial contract.

## Validation

Validate the JSON fixture against the JSON Schema Draft 2020-12 contract using a validator that supports that published dialect. The dialect identifier names the schema specification; it is not a claim that the project is using a 2020 software release.
