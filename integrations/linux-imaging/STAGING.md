# Linux Imaging artifact staging adapter

This module is a BDFS-side, copy-preserving artifact staging primitive. It is
not a remaster backend, Suite runtime adapter, workspace manager, snapshot
provider, or archive implementation.

## Safety contract

- Dry-run is the default; it validates the source against a caller-supplied
  SHA-256 and byte size and does not create the destination.
- A copy requires the explicit `--confirm-copy` command-line switch.
- Source and destination are explicit absolute normalized paths. There is no
  implicit output path.
- Source and parent-directory components are opened without following
  symlinks. The source must be a regular file.
- The destination must not already exist. Creation is exclusive; no overwrite,
  rename, move, or source deletion is performed.
- The source is checked before and after copying. The newly created destination
  is independently re-read and checked against the expected digest and size.
- A failed copy attempts to remove only the destination entry created by that
  invocation. Cleanup failures are reported through the original error and may
  require operator inspection.
- The tool does not import or execute Penguins-Eggs backends, contact Suite,
  inspect host state, invoke package managers, mount filesystems, or create
  BDFS workspaces/snapshots.

## Usage

Dry-run (default):

```sh
python3 scripts/linux_imaging_stage.py \
  --source /absolute/path/input.iso \
  --destination /absolute/path/staging/input.iso \
  --sha256 <64-lowercase-hex> \
  --size-bytes <byte-count>
```

Explicit copy:

```sh
python3 scripts/linux_imaging_stage.py \
  --source /absolute/path/input.iso \
  --destination /absolute/path/staging/input.iso \
  --sha256 <64-lowercase-hex> \
  --size-bytes <byte-count> \
  --confirm-copy
```

The destination's parent directory must already exist and must not contain
symlink components. This tool does not create parent directories. Use only a
caller-selected, controlled staging directory. A successful copy proves byte
identity with the supplied digest/size; it does not authenticate provenance,
qualify a backend, or establish image bootability.

## Tests

Run the fixture-only tests with the repository's normal Python test command:

```sh
python -m unittest discover -s tests/python -p 'test_linux_imaging_stage.py' -v
```

All tests use temporary directories and synthetic bytes. No real ISO, BTRFS
filesystem, backend process, privileged operation, or network is required.
