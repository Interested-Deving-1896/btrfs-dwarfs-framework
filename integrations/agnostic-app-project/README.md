# Disposable Incus VM admission contract

The plan-only validator at `integrations/agnostic-app-project/isolation.py`
checks a machine-readable policy before a future execution backend is eligible.
The example is `examples/agnostic-app-project/isolation-policy.json`.

This is an admission-policy declaration check, **not** a VM provisioner and
not evidence that the host enforces these controls. The emitted plan explicitly
sets `execution_performed` and `host_enforcement_verified` to false. A real
backend must separately prove Incus VM capability, guest/policy identity,
resource enforcement, absence of host mounts/devices/sockets/credentials,
deny-egress behavior, artifact quarantine and successful VM destruction.
Until that evidence is collected and independently reviewed, ProjectCenter
builds remain blocked at plan-only mode.

