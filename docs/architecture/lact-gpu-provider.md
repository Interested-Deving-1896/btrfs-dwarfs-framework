# LACT GPU provider for BDFS AAHE

## Role and pin

LACT is an optional Linux GPU information, monitoring and configuration application. It is a GPU-specific provider for the AAHE GPU subengine; it is not a CPU, NPU or TPU detector. The BDFS integration must never infer support for those independent subengines from LACT.

- Downstream fork: [Interested-Deving-1896/LACT](https://github.com/Interested-Deving-1896/LACT)
- Upstream: [ilya-zlobintsev/LACT](https://github.com/ilya-zlobintsev/LACT)
- Initial source pin: `8a04261e26d0fc3dc3960828d0d1c9d1d209a68e`
- License: MIT (retain upstream attribution and license notices).
- Upstream API contract: [docs/API.md](https://github.com/ilya-zlobintsev/LACT/blob/master/docs/API.md)

The pin is the current downstream fork `master` head, not a claim that the fork is fully current. A live compare on 2026-12-29 found upstream `master` one commit ahead (`3d608cbe70aa615bb5bf01610cee757ae90896c9`, `fix: instruction cache labeled as data (#1314)`); the downstream fork still points at the pinned commit. Keep the pin explicit and do not claim fork/upstream parity. Re-audit and deliberately synchronize the fork before adopting the upstream-only change or shipping a package.

## API safety boundary

LACT's JSON API uses newline-delimited JSON over a Unix socket (normally `/run/lactd.sock`) or an optional TCP listener. The documented API has read-only requests such as `ping`, `list_devices`, `system_info`, `device_info`, `device_api_info`, `device_stats` and `device_clocks_info`, alongside state-changing configuration, clock, power, fan, profile and device lifecycle requests.

A future live transport, if separately reviewed and authorized, must use a strict allowlist of the read-only requests above, prefer the local Unix socket, apply bounded timeouts and response sizes, and reject unknown commands. It must never accept arbitrary command names or forward caller-supplied request JSON. No TCP listener should be enabled by this integration.

The current `scripts/bdfs-lact-provider.py` is deliberately an offline normalizer: it reads captured JSON responses and does not open sockets, start a service, install LACT or execute commands. This keeps schema mapping and negative-case tests deterministic while the live transport/security design remains a separate gate.

## Normalized evidence

The adapter accepts a capture object containing the LACT `list_devices` response and optional `device_info` responses keyed by device ID. It emits the existing BDFS AAHE provider-result envelope:

- provider ID `lact.gpu`, domain `gpu`, access `read-only`;
- LACT device ID and name, plus allowlisted driver, PCI identity, DRM device name, VRAM size and API-instance counts where present;
- observation state remains `detected`; no provider result can assert driver validation, runtime qualification, controls availability or workload support;
- missing daemon, missing device details and an empty GPU inventory remain distinct (`unavailable`, `partial`, and successful empty result respectively).

The adapter preserves CPU/NPU/TPU independence and never copies power limits, fan settings, clocks, voltage, overdrive or other configuration fields.

Example (offline captured input only):

```sh
python3 scripts/bdfs-lact-provider.py \
  --input captured-lact-read-only.json \
  --collected-at 2026-12-29T12:00:00Z \
  --output lact-provider-result.json

python3 scripts/bdfs-validate-manifests.py \
  --schema-kind architecture-hardware-provider-result \
  --document lact-provider-result.json
```

## Qualification and packaging

LACT detection is not proof that a GPU driver is correct, that Vulkan/OpenCL/compute is operational, or that any workload is supported. BDFS owns host/device/driver/firmware/runtime and whole-system qualification. KPort owns package recipe, dependency, ABI/toolchain, build and artifact qualification. FSA owns shared contract governance, admission, provenance and cross-repository coordination.

Keep LACT optional and out of default images until per-distribution dependency, package provenance, license and security reviews pass. Do not enable or start the daemon automatically. Package build/install evidence must remain separate from runtime/driver/workload evidence.

## Explicitly out of scope

No fan/power/clock/voltage writes, overclocking, undervolting, device reset/detach, module or firmware changes, daemon activation, TCP listener, package publication, mirror propagation, image deployment or physical GPU testing. Any future write capability needs separate explicit consent, authenticated local authorization, narrow capability scoping, bounded values, confirmation/revert, rollback and independent security review.
