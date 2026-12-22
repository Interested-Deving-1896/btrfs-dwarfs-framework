# Agnostic AppScale Engine

## Purpose

Provide a provider-neutral application-platform planning layer for BDFS, using
[AppScale](https://github.com/AppScale) and
[eager-appscale](https://github.com/Interested-Deving-1896/eager-appscale) as
reference sources. This is a design proposal, not a working deployment.

## Source assessment

The eager-appscale default branch is master. Its README describes a Google App
Engine compatible platform and identifies release 1.13.0 (December 2013).
The tree includes AppController, AppDB, AppDashboard, AppManager, AppServer,
AppTaskQueue and InfrastructureManager. Treat this snapshot as legacy until
its compatibility, dependencies, licensing and upstream status are assessed.

## Responsibilities

BDFS owns the portable application description, environment profiles, artifact
planning and integration with its existing build and guest-image pipelines.
An AppScale adapter should translate supported application descriptors into
an inspectable plan; unsupported features must be reported, not silently
translated. Keep platform-specific behavior behind a versioned adapter.

## Proposed flow

1. Inventory upstream components, licenses and supported runtimes.
2. Define a versioned application manifest and capability report.
3. Produce a deterministic offline plan from fixture inputs.
4. Validate plans with tests for unsupported features and missing inputs.
5. Evaluate an isolated non-production prototype only after separate approval.

## Boundaries

No automatic deployment, cloud provisioning, live service changes or credential
handling is implied. Do not vendor or execute upstream code as part of the
initial planning phase. Preserve upstream attribution and license notices.

## FSA relationship

FSA should track source provenance and coordinate reviewed changes to the
engine and its adapters. BDFS remains responsible for application and runtime
planning; FSA should not become a second application runtime. Start with
shared contract documentation and fixtures, then assess implementation scope.

## Acceptance criteria

- Source revision and license inventory recorded.
- Versioned manifest and capability report specified.
- Offline plan is deterministic and unsupported features are explicit.
- BDFS and FSA responsibilities and review gates documented.
- No live deployment or automatic propagation enabled by this proposal.
