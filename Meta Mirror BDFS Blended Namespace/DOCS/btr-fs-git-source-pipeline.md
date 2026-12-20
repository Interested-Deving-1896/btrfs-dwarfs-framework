# BDFS btr-fs-git Source Snapshot Pipeline

## Purpose

The BTRFS Git Source Snapshot Pipeline reuses the existing BDFS submodule at
`integrations/btr-fs-git`. It does not vendor, fork, or replace that integration.
The pipeline is a BTRFS-native snapshot stage alongside (not instead of) the
FSA Rust Git-Source manifest contract.

## Ordered gates

1. Accept only a valid `fsa-rust-git-source-v1` manifest.
2. Require the manifest's successful live FSA Full Chain Flush evidence,
   immutable source revision, Rust artifact digest, and trusted verifier fields.
3. Resolve an already-provisioned BTRFS subvolume through an explicit
   operator-supplied subvolume identity and absolute path.
4. Prepare a `bdfs-btr-fs-git-source-plan-v1` plan naming the existing
   `integrations/btr-fs-git` backend and its documented `local_commit`
   operation.
5. At a later, separately authorized runtime boundary, the BFG integration may
   create a local BTRFS snapshot/commit. The snapshot result must be captured as
   independent evidence before BDFS considers any namespace ingest.

## Reuse boundary

The current BDFS integration documents BFG as a tool for Git-like BTRFS
snapshot workflows, and the existing LFS adapter uses `bfg local_commit` on a
BTRFS subvolume. This pipeline reuses that capability; it does not pretend BFG
is a generic remote Git clone/fetch client or that a Rust artifact is itself a
BTRFS subvolume.

## Safety and current implementation

This PR adds only a versioned, fail-closed plan contract and tests. It does not
run `bfg`, create a subvolume, create a snapshot, fetch remote repositories,
write provider state, ingest into the blended namespace, publish an index, or
deploy anything. The plan schema requires `executed`, `provider_write`,
`namespace_mutated`, and `published` to remain false.

A future executor must validate the upstream Rust Git-Source schema again,
verify that the target path is a BTRFS subvolume, capture the exact BFG
integration revision and snapshot result, and obtain fresh #1011 authorization
for the local filesystem write and any subsequent namespace ingest.
