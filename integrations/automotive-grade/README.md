# BDFS Agnostic Automotive Grade Engine

This directory defines the initial AGL provider boundary for the BDFS Agnostic Automotive Grade Engine.

**Current maturity:** architecture, source-provenance contract and an offline Gerrit metadata adapter. No upstream build code is executed, no Gerrit patches are fetched/applied, and no vehicle/ECU/hardware operations are provided.

## Upstreams

- AGL website: https://www.automotivelinux.org/
- AGL GitHub: https://github.com/automotive-grade-linux
- AGL Gerrit open, non-WIP changes: https://gerrit.automotivelinux.org/gerrit/q/status:open+-is:wip
- AGL documentation: https://docs.automotivelinux.org/

GitHub and Gerrit are separate source providers. Do not assume that GitHub organization enumeration captures the full AGL source catalog.

## Initial contract

- `schemas/source-record.schema.json` describes provider-neutral source provenance records.
- `fixtures/agl-gerrit-source.example.json` is synthetic fixture data, not a real AGL change.
- `scripts/bdfs-automotive-source.py` converts a saved Gerrit REST response into one fail-closed source record. It performs no network requests and never downloads patchsets.
- `tests/python/test_automotive_source.py` validates the fixture and adapter with JSON Schema Draft 2020-12.

## Offline Gerrit metadata adapter

The adapter accepts a saved Gerrit REST query response, including the standard anti-XSSI prefix. It requires a full immutable current-revision object ID, selects exactly one change, marks all resulting records untrusted, and always sets `execution_allowed` to `false`. It requires caller-supplied license expression, HTTPS license-evidence URL and observation timestamp; it never infers license permission from project metadata.

Example (using a locally saved response; this command makes no network request):

```sh
python3 scripts/bdfs-automotive-source.py \
  --input /path/to/saved-gerrit-query.json \
  --change 12345 \
  --license-expression NOASSERTION \
  --license-evidence-url https://example.invalid/license-evidence \
  --observed-at 2026-12-21T00:00:00Z
```

## Provider rules

1. Pin immutable commit/revision identifiers; branches and tags are discovery hints, not reproducibility guarantees.
2. Gerrit open changes are review candidates only. The adapter is offline and read-only.
3. Never execute recipes, patches, scripts or CI artifacts from unreviewed upstream changes.
4. Record license and redistribution evidence before mirroring or exporting source/artifacts.
5. Build execution, privileged virtualization, hardware-in-the-loop and all vehicle-facing operations remain out of scope.

## Validation

Run `python3 -m unittest discover -s tests/python -v` in an environment with the repository's `jsonschema` test dependency installed. The schema dialect identifier names the JSON Schema specification; it is not a claim that the project is using a 2020 software release.
