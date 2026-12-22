# BDFS AppScale reference adapter

This first implementation is an **offline manifest validator and plan generator**.
It is not an AppScale installer, runtime, cloud provider, or deployment tool.

## Contract

- Manifest version: `bdfs.appscale/v1alpha1`
- JSON Schema: [application.schema.json](application.schema.json)
- Example: [hello-python.json](examples/hello-python.json)
- Planner: [plan.py](plan.py)

The planner validates required manifest fields and emits a deterministic JSON
plan. Capability requests are reported as **unverified** until an independently
reviewed compatibility matrix is established. The historical README lists
Python, Java, PHP, and Go; that historical statement is not a current support
guarantee. Unknown runtime names are reported rather than silently rejected or
translated.

## Run locally

```sh
python3 integrations/appscale/plan.py integrations/appscale/examples/hello-python.json
python3 -m unittest discover -s integrations/appscale/tests -v
```

The planner reads only the manifest file. It does not inspect the application
source path, execute application code, access credentials, contact a provider,
provision infrastructure, or deploy a service.

## Next gates

1. Pin exact upstream revisions and complete component/license inventory.
2. Verify runtime and API compatibility against maintained upstream evidence.
3. Expand fixtures for each verified runtime and capability.
4. Add any runtime prototype only behind a separate authorization and isolated
   non-production environment.
