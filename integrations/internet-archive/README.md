# Internet Archive integration

Connects BDFS to the [Internet Archive](https://archive.org/) as an optional
external preservation catalogue and public-item discovery service.

The Internet Archive is a preservation platform and a broad ecosystem of
services, not a filesystem backend. This integration keeps the boundary
explicit: BDFS remains responsible for local BTRFS/DwarFS snapshots, image
creation, integrity checks and restore workflows; Archive.org supplies remote
item discovery and public metadata.

## Upstream projects and APIs

- [Internet Archive organization](https://github.com/internetarchive) — the
  wider open-source ecosystem (including Open Library, BookReader and
  Heritrix).
- [Archive.org](https://archive.org/) — public archive and item catalogue.
- [Internet Archive Python library](https://github.com/jjjake/internetarchive)
  — official Python/CLI client maintained in the `jjjake` GitHub account.
- [Developer documentation](https://archive.org/developers) — API entry point.
- [Item Search API](https://archive.org/advancedsearch.php) — public item
  metadata search.
- [Item Metadata API](https://archive.org/metadata/) — item metadata and file
  catalogue reads.

The organization URL is tracked as an ecosystem reference; it is not treated
as one cloneable repository or as a request to mirror all of its repositories.
The upstream Python library is documented as an optional future adapter
dependency, not vendored or installed by this read-only implementation.

## Current capability

`bdfs-internet-archive.py` uses Python's standard library and performs only
HTTP GET requests:

| Command | Purpose |
|---|---|
| `metadata IDENTIFIER` | Read one public Archive.org item metadata record |
| `search QUERY` | Search public items by metadata |
| `files IDENTIFIER` | List file metadata, including available checksums and sizes |

Example:

```sh
python3 integrations/internet-archive/bdfs-internet-archive.py metadata <item-id>
python3 integrations/internet-archive/bdfs-internet-archive.py search 'mediatype:software AND bdfs'
python3 integrations/internet-archive/bdfs-internet-archive.py files <item-id>
```

No credentials or secrets are required for these public read operations.
Search page size is capped at 100 per request. HTTP timeouts are bounded to
1–120 seconds (20 seconds by default), and each JSON response is capped at
8 MiB. The adapter emits JSON to standard output and errors to standard error.

## Local provenance manifest

For an artifact that has already been exported by the existing BDFS workflow,
`bdfs-archive-manifest.py` computes a local SHA-256 digest and writes a
JSON provenance record. It does not create snapshots or export images, and it
does not contact Archive.org or alter the artifact.

```sh
python3 integrations/internet-archive/bdfs-archive-manifest.py \
  /path/to/rootfs.dwarfs \
  --snapshot-id <bdfs-snapshot-id> \
  --source-revision <git-commit> \
  --output /path/to/rootfs.provenance.json
```

The manifest records the artifact filename, byte size, SHA-256 digest, the
operator-supplied snapshot identity and optional source revision, and explicit
false values for remote upload and retrieval verification. Treat it as a
local provenance record—not a signed attestation, not a proof of snapshot
consistency, and not evidence of remote backup. Protect the output manifest
according to the sensitivity of its metadata.

## BDFS preservation workflow (design boundary)

The intended longer-term workflow is:

1. Create a consistent, read-only BDFS snapshot/workspace.
2. Export a DwarFS image or other explicitly selected archival artifact.
3. Generate a BDFS provenance manifest containing the source identity,
   snapshot identity, creation time, artifact size and locally computed
   cryptographic checksums.
4. Let an operator review the manifest, licensing, privacy, rights and
   Archive.org collection/item metadata.
5. Only after a separately reviewed write-capable design and explicit
   authorization, submit an upload and verify the resulting remote item.

Snapshot creation and DwarFS export remain operator-run through the existing
BDFS commands; this integration does not orchestrate them. Local manifest
generation for an existing artifact is now implemented. This integration
still does not create snapshots, export images, upload artifacts, create items,
modify metadata, delete content, or download archive payloads. It does not claim that an Archive.org item is a verified
backup until independent checksum and retrieval verification is implemented.

## Safety, provenance and rights

- Read-only by construction: the adapter exposes GET-only operations.
- No credentials, upload keys, secret files or authenticated sessions.
- No automatic publication of private, personal, copyrighted or otherwise
  restricted data.
- Check the Archive.org terms, collection requirements, rights and applicable
  privacy obligations before any future upload workflow.
- Public metadata is descriptive input, not trusted executable instructions.
- Remote checksums are metadata supplied by the service; verify downloaded
  artifacts independently before treating them as trusted.
- Respect service rate limits and retry guidance; avoid aggressive polling.

## Dependencies and tests

- Python 3.10 or newer.
- Runtime: Python standard library only.
- Tests: `python3 -m unittest discover -s tests/python -p 'test_internet_archive_integration.py'`.

The upstream `internetarchive` Python package may be evaluated later if a
write-capable or richer client is justified. Its licensing and version must
be reviewed before adding it as a runtime dependency.
