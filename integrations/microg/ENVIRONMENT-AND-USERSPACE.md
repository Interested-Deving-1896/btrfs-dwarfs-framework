# MicroG environment and userspace engine bindings

The MicroG integration has an explicit, versioned binding to the BDFS
environment and userspace directory domains. It does not create replacement
environment/userspace engines: each directory declares its owning BDFS engine
(engine_id) and remains governed by that engine's contract.

## Binding contract

environment.example.json declares the Android ROM build environment directory,
the Android target userspace directory, their owning engine IDs, the MicroG
target and namespace, and a read-only non-recursive discovery policy.

The binding schema is schemas/bdfs/android-microg-environment.schema.json.

## Read-only discovery

Run a declaration-only plan:

~~~sh
python3 scripts/bdfs-microg-environment-plan.py --binding integrations/microg/environment.example.json
~~~

To inspect immediate entries beneath the declared directories, supply a
trusted root containing those paths:

~~~sh
python3 scripts/bdfs-microg-environment-plan.py \
  --binding integrations/microg/environment.example.json \
  --root /path/to/bdfs-workspace
~~~

Inspection is shallow and read-only. It does not recurse, follow symlinks,
read file contents, execute hooks, or invoke the owning engines. Resolved
paths must remain beneath the supplied root. Output records directory entries
and declared engine ownership; it does not claim an engine is operational.

## Handoff and ownership

1. The BDFS environment engine owns environment lifecycle and directory semantics.
2. The BDFS userspace engine owns userspace composition and directory semantics.
3. The MicroG engine consumes their declared target/path references and emits a plan.
4. The existing BDFS blended namespace owns Btrfs/DwarFS composition.
5. KPort owns APK package metadata and delivery; FSA owns orchestration,
   authorization, workflow lifecycle, and evidence correlation.

This first slice supports manifest binding and safe directory discovery. It
does not mutate either directory, stage APKs, mount a namespace, invoke
privileged engine actions, or run builds. A future adapter must use the
published, versioned interfaces and authorization gates of the owning engines;
no private filesystem layout or guessed engine CLI is assumed.
