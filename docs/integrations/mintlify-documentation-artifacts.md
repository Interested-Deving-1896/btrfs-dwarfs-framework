# BDFS documentation artifact pipeline: Mintlify compatibility

## Purpose

Define an offline-first documentation artifact path that can validate Markdown/MDX documentation and optionally prepare content for a Mintlify-compatible site without making BDFS depend on a hosted service.

## Inputs

- Markdown and MDX source files
- Optional `docs.json` navigation/site configuration
- Frontmatter and reusable snippets/components
- Local images, downloadable assets, and API specifications (OpenAPI, AsyncAPI, GraphQL)
- Toolchain and dependency lock metadata

## Offline pipeline

1. Inventory source files and classify Markdown, MDX, config, assets, snippets, and API schemas.
2. Validate frontmatter and required metadata.
3. Parse `docs.json` as data; validate navigation references and local paths.
4. Validate MDX syntax and supported component references using pinned local tooling.
5. Check local links and asset references without requiring network access.
6. Validate API specifications with a pinned schema validator.
7. Produce a deterministic build manifest containing source commit, file hashes, tool versions, warnings, and output hashes.
8. Store generated artifacts in a local or separately authorized artifact location; do not publish them.

## Storage and provenance

- Documentation source remains in Git; generated site output is derived and reproducible.
- A content-addressed artifact manifest may use SHA-256 hashes and existing BDFS provenance conventions.
- Keep source files, generated output, cache, and backups as distinct artifact classes.
- Optional BTRFS snapshots may preserve local build state; snapshot creation/retention follows BDFS local policy.
- IPFS/Filecoin publication or paid storage is not implied by content hashing or artifact generation. Any network pinning, deal creation, retrieval billing, or deletion remains outside this proposal and requires separate authorization.

## Mintlify-specific compatibility notes

- Mintlify uses Markdown/MDX pages and a `docs.json` configuration file; its hosted renderer/editor is optional.
- Avoid requiring hosted-only components for semantic correctness. Core content must remain understandable as standard Markdown/MDX.
- Keep Mintlify CLI and plugins out of the BDFS base system unless separately evaluated, pinned, licensed, and explicitly enabled.
- Record any proprietary or hosted dependency in the manifest.

## Acceptance checks

- [ ] Offline source inventory and config parsing.
- [ ] Deterministic manifest with source commit and hashes.
- [ ] Clear distinction between source and generated output.
- [ ] No hosted account, API key, GitHub App, or network dependency required for validation.
- [ ] No publish, pin, paid storage deal, or delete operation.
- [ ] Missing or unsupported MDX components fail with an actionable diagnostic rather than silently changing content.

## References

- https://github.com/mintlify
- https://www.mintlify.com/docs/reference/concepts
- https://www.mintlify.com/docs/editor/index
- https://github.com/mintlify/docs/blob/main/skill.md