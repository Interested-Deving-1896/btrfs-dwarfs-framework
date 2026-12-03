# ASNE Linode inventory adapter

The first executable ASNE provider adapter is a **read-only** Linode instance
inventory client. It uses Python's standard library and the official
`https://api.linode.com/v4` endpoint only.

## Use

Inject a narrowly scoped Linode API token through the environment; do not put
it in command-line arguments, source files, logs, snapshots or configuration:

```sh
export LINODE_API_TOKEN='(inject from your secret manager)'
python -c 'from integrations.agnostic_sovereign_network_engine.adapters.linode_inventory import inspect_instances; print(inspect_instances())'
```

The adapter performs only `GET /linode/instances`, follows bounded page
numbers (maximum five pages of 100), uses a 10-second request timeout, and
returns an allow-listed set of non-address instance metadata. It deliberately
omits IP addresses, credentials, raw provider payloads and filesystem paths.
It has no create, update, delete, reboot, resize, mount or provisioning method.

## Tests

Run the focused offline tests:

```sh
python -m unittest tests.python.test_asne_linode_inventory -v
```

The tests inject a fake HTTP opener; they do not contact Linode. Live provider
qualification remains separate and requires an operator-supplied token with
read-only permissions.
