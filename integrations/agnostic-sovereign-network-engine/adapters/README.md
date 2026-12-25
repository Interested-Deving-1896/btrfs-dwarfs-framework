# ASNE Linode inventory adapter

The first executable ASNE provider adapter is a **read-only** Linode instance
inventory client. It uses Python's standard library and the official
`https://api.linode.com/v4` endpoint only.

## Use

Inject a narrowly scoped Linode API token through the environment; do not put
it in command-line arguments, source files, logs, snapshots or configuration.
Load the adapter module from this integration directory and call
`inspect_instances()`; it accepts an optional token argument for controlled
runtime injection and otherwise reads `LINODE_API_TOKEN`.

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
