# Agnostic Sovereign eSIM Engine (ASE)

ASE is BDFS's provider-neutral **eSIM/eUICC integration and lifecycle orchestration contract**. It describes how BDFS can discover compatible device capabilities, select an explicitly authorized provisioning or connectivity adapter, request profile operations, and collect verifiable lifecycle evidence without taking ownership of provider credentials or eUICC secrets.

This first implementation is a contract and read-only planner foundation. It is not an LPA, SM-DP+, SM-DS, eUICC implementation, mobile-network operator, connectivity provider, or production provisioning client.

## Scope

Capability families are intentionally separated:

- **Device/eUICC access:** built-in eUICC, removable eUICC/SIM adapter, IoT eUICC module, modem/router interface.
- **Remote SIM provisioning:** consumer RSP, IoT RSP, and legacy M2M RSP are distinct profiles; an adapter must declare the exact GSMA specification family and version it implements.
- **Profile lifecycle:** discovery, download preparation, installation, enable/disable, deletion, notifications and status observation. Each operation has independent authorization and evidence requirements.
- **Connectivity services:** provider catalogue, plan metadata, activation-code delivery, account/subscription operations and usage data. These are carrier APIs, not eUICC protocols.
- **Hardware/security:** secure element and eUICC capabilities, attestation evidence, hardware-backed key custody and device-specific access controls.
- **Modem management:** device inventory, radio state and modem configuration. Modem control does not itself imply eSIM profile provisioning.

## Trust and safety boundaries

1. eUICC-bound profile packages, activation credentials, matching IDs, EIDs, ICCIDs, IMSIs, authentication material and private keys are sensitive. Do not put them in manifests, logs, CI artifacts, issue comments or ordinary BDFS state.
2. Keep GSMA PKI, certificate validation, secure-channel and eUICC security-domain responsibilities with their certified/native components. ASE must not extract or proxy subscriber authentication secrets.
3. Require explicit, scoped authorization for every profile download, install, enable, disable, delete, provider-account action, plan purchase, network attachment and modem/radio state change.
4. No implicit profile switching, deletion, carrier selection, roaming enablement, purchase, activation, or network registration. No silent fallback to a weaker provisioning protocol.
5. Preserve provider, device, eUICC and jurisdictional restrictions. A successful API response is not proof of a compliant or usable profile.
6. Distinguish provider API, discovery metadata, research implementation, hardware product and standards documentation. A repository or listing is not proof of provider endorsement, certification, interoperability or production readiness.
7. No credentials, account creation, eSIM download, profile mutation, purchase, radio operation or network attachment is performed by this planner.

## Ownership

- **BDFS:** target capability composition, compatibility qualification, local policy, evidence and filesystem-backed artifact provenance.
- **FSA:** source admission, immutable source pinning, explicit authorization, orchestration and cross-repository evidence correlation.
- **KPort:** package metadata and delivery after independent qualification; it does not provision profiles.
- **OS/device adapters:** native LPA/eUICC/modem interfaces, platform permissions and device lifecycle.
- **Provider/operator:** subscription authorization, profile preparation and carrier service.

## Qualification

Qualification is per adapter × capability × specification/version × target OS/release × architecture × hardware/eUICC × runtime. Evidence stages:

`declared → source-pinned → built → installed → device-detected → protocol-validated → interoperability-tested → security-reviewed → operator-authorized → qualified`

A source declaration alone never advances an adapter to qualified. Production claims require reproducible builds, provenance, applicable GSMA/industry compliance evidence, threat model, interoperability results, device matrix and operator authorization.

## Read-only planning

Run:

```sh
python3 scripts/bdfs-ase-plan.py --target integrations/esim/target.example.json
python3 -m unittest discover -s tests/python -p 'test_bdfs_ase_plan.py' -v
```

The planner validates policy and declared evidence only. It never contacts providers or devices.

## Current limitations

The example intentionally contains placeholder revisions and disabled policy gates. Karrier One's public service pages and APItracker listing are discovery leads until official API documentation, authentication, commercial terms and support are confirmed. The CarrierOne GitHub organization is treated separately from Karrier One. Telnyx's activation-code guide is provider-specific and does not define a universal carrier API. The listed source projects are candidates, not approved dependencies or production adapters.
