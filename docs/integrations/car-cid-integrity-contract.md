# CAR / CID integrity and provenance contract

BDFS owns artifact admission and integrity verification. This manifest is an offline contract only; it is not an IPFS/Kubo, Filecoin, Boost/Curio, or Lotus client.

- CAR format and root CID are recorded independently from the CAR file's SHA-256 digest.
- CID metadata is not proof that all CAR blocks have been retrieved or verified. The fixture therefore reports `metadata_checked`, not `blocks_verified` or `root_verified`.
- Provenance records source kind, immutable revision when available, capture time, and a public source URI.
- Paths are relative and traversal is rejected.
- Network access, pinning, Filecoin deal creation, deletion, and provider credentials are hard-disabled in this contract.
- A future verifier must validate CAR block framing, each block's multihash against its bytes, DAG links/root reachability, and CAR root consistency before claiming complete verification.
- Filecoin/Lotus deal and retrieval lifecycle remains a separate backend contract; IPFS content addressing does not imply durable pinning or a paid storage deal.

The synthetic fixture is not a real CAR file and its CID is only a lexical test value. Run under the existing offline test discovery: `python3 -m unittest discover -s tests/python -v`.
