# BDFS Agnostic Vault Engine (AVE)

This directory contains the initial offline contract for BDFS vault-format and local storage integration. It is metadata-only: no key handling, cryptographic payload processing, provider calls or writes are implemented.

## BDFS ownership

BDFS owns local filesystem/storage, encrypted-artifact staging and format descriptors. It does not become an identity provider or credential database. BDFS AAME #238 continues to store only non-secret account references and metadata. FSA owns cross-repository discovery/orchestration and #1011 authorization. FSA #1446 retains centralized audit-vault and evidence semantics.

## Capability classes

- `encrypted_file`: encrypted file/document formats.
- `secret_encryption`: configuration/payload encryption tools.
- `kms`: external key-service references (not key access).
- `knowledge`: notes/document vaults such as Obsidian.
- `snippet`: developer snippet stores.
- `audit`: classification only; central audit-vault ownership remains with FSA #1446.

A repository is not a secrets backend merely because its name contains "Vault".

## Validation

The Python helper validates local descriptor metadata only:

```sh
python3 -m unittest tests.test_vault_manifest
```

No local vault file contents are opened. No filesystem writes, network, shell subprocesses, credentials, keys, or encryption/decryption operations are performed.

## Future integration

Optional adapters must be separately qualified for provenance, license, format version, cryptographic implementation, maintenance, supported userspaces/architectures and reproducible tests. Preserve originals, enforce path/size/symlink limits, and report encryption, integrity, signatures, append-only semantics, retention and WORM guarantees independently. No adapter is enabled by default.
