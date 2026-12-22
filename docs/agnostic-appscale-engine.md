# Agnostic AppScale Engine

## Purpose

Provide a provider-neutral application-platform planning layer for BDFS. The
primary upstream reference is [AppScale GTS](https://github.com/AppScale/gts);
the supplied [eager-appscale](https://github.com/Interested-Deving-1896/eager-appscale)
repository is retained as a separate legacy reference. The first implementation
is an offline contract and plan generator, not a working deployment.

## Source assessment

- **Primary upstream:** `AppScale/gts`, default branch `master`, pinned
  reference commit `46f909cf5dc5ba81faf9d81dc9af598dcf8a82a9` (2020-05-26).
- **Release:** upstream `RELEASE` and `VERSION` identify AppScale GTS 3.8.1,
  released October 2019.
- **Maintenance status:** upstream README says commercial support ended in 2019;
  source remains available. The latest recorded commit above is from May 2020.
- **License:** upstream root LICENSE is Apache-2.0. This does not replace a
  per-component and bundled-dependency license inventory.
- **Runtime claims:** upstream README lists Python, Go, PHP and Java. Treat
  these as historical project claims, not proof of compatibility with current
  language runtimes, OS releases, kernels, databases or cloud APIs.
- **Legacy fork:** `eager-appscale` master README describes AppScale 1.13.0
  (December 2013); its root LICENSE states Apache-2.0. Keep this fork distinct
  from the newer GTS source and verify its exact commit before reuse.

The primary source is pinned for reproducible assessment only. It is not vendored,
built, executed or deployed by this PR.

## Responsibilities

BDFS owns the portable application description, environment profiles, artifact
planning and integration with its existing build and guest-image pipelines.
The initial adapter lives in `integrations/appscale/`:

- `application.schema.json` defines the v1alpha1 JSON manifest contract.
- `examples/hello-python.json` is a non-deploying fixture.
- `plan.py` validates manifests and emits deterministic offline plans.
- `tests/test_plan.py` verifies validation, determinism and capability reporting.
- `.github/workflows/appscale-contract.yml` runs secretless pull-request checks.

The planner does not inspect source directories, execute application code,
contact providers, access credentials, provision infrastructure or deploy.
Requested capabilities remain unverified until a reviewed compatibility matrix
exists. Unknown runtimes are reported; they are not silently translated.

## Proposed flow

1. Inventory upstream components, exact revisions, licenses and dependencies.
2. Define and evolve the versioned application manifest and capability report.
3. Produce deterministic offline plans from fixture inputs.
4. Validate missing inputs, unsupported or unverified features and schema drift.
5. Evaluate an isolated non-production prototype only after separate approval.

## Boundaries

No automatic deployment, cloud provisioning, live service changes or credential
handling is implied. Do not vendor or execute upstream code as part of the
initial planning phase. Preserve upstream attribution and license notices.

## FSA relationship

FSA tracks source provenance and coordinates reviewed changes to the engine and
its adapters. BDFS remains responsible for application and runtime planning;
FSA is not a second application runtime. The companion FSA PR records the
machine-readable integration/source entry and coordination gates.

## Acceptance criteria

- [x] Initial versioned manifest and JSON Schema specified.
- [x] Deterministic offline planner and example fixture added.
- [x] Tests cover required fields, determinism and unverified capabilities.
- [x] Secretless pull-request workflow added for the offline contract.
- [x] Primary upstream GTS revision, release, support caveat and root license recorded.
- [ ] Per-component/dependency inventory and runtime/API compatibility verified.
- [ ] Any isolated runtime prototype separately authorized.
- [ ] Independent review and required CI complete before merge.
- [x] No live deployment or automatic propagation enabled by this work.
