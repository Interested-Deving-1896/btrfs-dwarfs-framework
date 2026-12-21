# BDFS Agnostic Automotive Grade Engine

This directory defines the initial AGL provider boundary for the BDFS Agnostic Automotive Grade Engine.

**Current maturity:** architecture, source-provenance contract and offline GitHub/Gerrit metadata adapters. The adapters transform saved provider metadata only; they do not fetch source, execute upstream build code, or perform vehicle/ECU/hardware operations.

## Upstreams and discovery

- AGL website: https://www.automotivelinux.org/
- AGL GitHub: https://github.com/automotive-grade-linux
- AGL Gerrit open, non-WIP changes: https://gerrit.automotivelinux.org/gerrit/q/status:open+-is:wip
- AGL documentation: https://docs.automotivelinux.org/

GitHub and Gerrit are separate source providers. Do not assume that GitHub organization enumeration captures the full AGL source catalog.

A read-only GitHub organization search performed on 2026-12-21 surfaced these useful examples (not an exhaustive or authoritative AGL source inventory):

| Repository | Observed default branch | Discovery note |
|---|---|---|
| [AGL-repo](https://github.com/automotive-grade-linux/AGL-repo) | `trout` | Described upstream as a SoDeV development mirror |
| [meta-agl](https://github.com/automotive-grade-linux/meta-agl) | `trout-sodev` | Described upstream as a SoDeV development mirror |
| [meta-agl-monorepo](https://github.com/automotive-grade-linux/meta-agl-monorepo) | `main` | Public monorepo; repository metadata reports NOASSERTION license |
| [meta-agl-demo](https://github.com/automotive-grade-linux/meta-agl-demo) | `trout-sodev` | Described upstream as a SoDeV development mirror |
| [meta-rcar-demo](https://github.com/automotive-grade-linux/meta-rcar-demo) | `sodev_sparrowhawk_stable` | R-Car demo integration |
| [sodev-demo-workspace](https://github.com/automotive-grade-linux/sodev-demo-workspace) | `main` | Tentative SoDeV demo workspace |
| [zephyr](https://github.com/automotive-grade-linux/zephyr) | `main` | SoDeV development fork of Zephyr |

These branch names are discovery hints only. Every build input must be pinned to an immutable commit and independently checked for license and provenance. GitHub repository metadata and its declared license field are not sufficient proof of redistribution permission.

## Initial contract

- `schemas/source-record.schema.json` describes provider-neutral source provenance records.
- `fixtures/agl-gerrit-source.example.json` is synthetic fixture data, not a real AGL change.
- `scripts/bdfs-automotive-source.py` converts saved Gerrit REST or GitHub repository metadata into a fail-closed source record. It performs no network requests and never downloads source or patchsets.
- `tests/python/test_automotive_source.py` validates the fixture and both adapters with JSON Schema Draft 2020-12.

## Offline provider adapters

The adapter accepts saved JSON metadata. For Gerrit it understands the standard anti-XSSI prefix, selects exactly one change, and requires a full immutable current-revision object ID. For GitHub it accepts one repository metadata object plus an explicit full commit ID. Both providers produce untrusted records with `execution_allowed: false`.

Both paths require caller-supplied license expression, HTTPS license-evidence URL and RFC 3339 observation timestamp; license permission is never inferred from a repository's metadata.

Example Gerrit conversion:

```sh
python3 scripts/bdfs-automotive-source.py \
  --provider gerrit \
  --input /path/to/saved-gerrit-query.json \
  --change 12345 \
  --license-expression NOASSERTION \
  --license-evidence-url https://example.invalid/license-evidence \
  --observed-at 2026-12-21T00:00:00Z
```

Example GitHub conversion (the revision must be the full commit ID corresponding to the saved repository metadata):

```sh
python3 scripts/bdfs-automotive-source.py \
  --provider github \
  --input /path/to/saved-github-repository.json \
  --revision 0123456789abcdef0123456789abcdef01234567 \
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
