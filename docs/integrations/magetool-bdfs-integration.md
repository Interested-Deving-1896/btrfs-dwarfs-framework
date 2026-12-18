# MageTool integration in BDFS

## Status

Initial architecture and source-provenance tranche. MageTool source code is **not yet vendored, packaged, built, or activated**.

- BDFS tracking issue: [#270](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/issues/270)
- User-maintained fork: https://github.com/Interested-Deving-1896/magetool
- Upstream parent: https://github.com/Aero99op/magetool
- Pinned audited fork commit: `55fd2f15418324e80daf742ce2a813cc9ec3003d`
- License declared by repository: Apache-2.0
- Machine-readable record: `vendor/magetool/source.json`

## Integration intent

MageTool is a multi-component project, not a single BDFS library. BDFS should consume it through independently qualified components while preserving the upstream project as an independently versioned source.

### Capability tracks

| Track | Upstream component | Intended BDFS role | Qualification required |
|---|---|---|---|
| Developer CLI | `cli/` TypeScript CLI | Local repository inspection, security evidence, review reports | Path containment, symlink policy, bounded scans, deterministic output, CLI tests |
| Agent interface | `cli/src/mcp/` stdio MCP server | Optional local tools for BDFS/FSA-aware agents | MCP protocol conformance, argument validation, workspace allowlist, output redaction, no implicit write tools |
| Media/document UI | `frontend/` Next.js application | Optional userspace media/document workspace | Dependency/license audit, build isolation, browser privacy, API inventory, accessibility |
| Processing API | `backend/` Python API | Optional local service adapter | Endpoint/auth audit, upload limits, temp-file lifecycle, SSRF review, network binding policy |
| Worker | `backend/worker/` | Optional isolated processing worker | Queue trust boundaries, resource quotas, process isolation, cleanup and failure tests |
| External deployment | Cloudflare/hosted services and deployment workflows | Not enabled by default | Separate deployment and external-service authorization |

## BDFS placement

- `vendor/magetool/`: source identity, pinned revision, license/provenance, audit records and later upstream patch metadata. Do not place an unreviewed full application here.
- `packaging/`: later, isolated recipes for CLI, frontend and backend/worker as separate deliverables. Do not make the frontend/backend dependencies global BDFS dependencies.
- `userspace/`: optional package integration and user-facing entry points, only after package builds and runtime tests pass.
- `environments/`: expose qualified packages through explicit environment profiles. Do not activate services or network listeners as an installation side effect.
- `docs/integrations/`: architecture, qualification evidence and operating constraints.

This follows the BDFS source → packaging → userspace → environment flow. FSA may later orchestrate source acquisition and reproducible builds, while BDFS remains authoritative for package formats and environment policy.

## Initial source audit

### CLI and MCP

The CLI exposes `inspect`, `audit`, `review`, `serve` and `init`. The MCP server exposes repository inspection, security scanning and PR-review report generation.

Review observations from the pinned source:

1. The repository scanner ignores hidden entries and configured directory names, and uses `Dirent` checks that do not recurse through directory symlinks. This is useful but is not a complete security boundary.
2. The MCP tool schemas accept a caller-supplied directory path. The current implementation does not enforce an approved workspace root or canonical-path containment. A BDFS wrapper must enforce this before invoking any scanner.
3. The audit implementation reopens file paths supplied by the scanner and reports snippets. BDFS integration must redact credential-like values and must never upload findings or file contents to remote services by default.
4. The rule set is small and regex-based. Findings are advisory, with known false-positive and false-negative risk; a clean report is not proof of security.
5. The review implementation obtains a Git diff using a fixed `git diff` command when no diff is supplied. Keep execution behind a controlled local adapter with an explicit repository root and time/resource limits.
6. MCP stdio is the preferred initial transport. Do not enable a TCP listener or remote MCP endpoint as part of package installation.
7. The existing CLI tests are small. BDFS needs negative tests for path traversal, symlink escapes, ignored-path bypasses, oversized files, secret redaction, malformed MCP requests, and untrusted diff input.

### Media frontend, backend and worker

The frontend combines browser-side media tooling (including FFmpeg WebAssembly and Fabric.js) with API-facing features. The backend and worker introduce a separate Python dependency/runtime surface. These should not be treated as one trust domain.

Before packaging:
- inventory every route, upload/download path, temporary-file location and external API call;
- verify file type from content, not filename or MIME claim alone;
- enforce size, duration, pixel/frame, memory, CPU and wall-clock limits;
- use per-job isolated temporary directories and guaranteed cleanup;
- prevent arbitrary URL fetches and SSRF in any URL-based workflow;
- bind local services to loopback by default and require explicit configuration for wider exposure;
- review CORS, authentication, rate limiting and error/log redaction;
- audit frontend/backend/worker dependency trees independently;
- build reproducibly in isolated environments without deployment secrets.

## Security and governance contract

- Default mode is offline and read-only.
- The initial BDFS adapter must accept an explicit workspace root and reject paths outside it after canonicalization.
- Do not follow symlinks outside the approved root. Test races and dangling links.
- Do not execute arbitrary repository scripts, build hooks, package lifecycle scripts, or untrusted diff content.
- Do not automatically fix files, rotate credentials, dispatch workflows, post PR comments, approve PRs, merge PRs, or alter provider state.
- Treat MageTool audit/review output as evidence for a human/AI review workflow, not an authorization or merge verdict.
- Keep credentials out of manifests, logs, fixtures, MCP output and generated reports.
- Preserve upstream notices and the Apache-2.0 license if any source is redistributed. Audit transitive dependency licenses independently.
- No hosted service, Cloudflare deployment, Hugging Face deployment, external API, or network listener is enabled by this integration tranche.

## Qualification and delivery sequence

1. **Source pin and provenance** — complete in this tranche.
2. **CLI hardening adapter** — path allowlisting, deterministic JSON output, redaction, timeouts and offline fixtures.
3. **MCP contract** — strict schemas, stdio-only operation, workspace scoping and protocol tests.
4. **Media component audit** — separate frontend, backend and worker dependency/security inventories.
5. **Packaging** — independent package recipes, checksums, SBOM/license records and reproducible build evidence.
6. **Userspace integration** — explicit optional entry points; no automatic service enablement.
7. **Environment integration** — opt-in profiles and offline integration tests.
8. **Operational qualification** — documented resource budgets, sandbox policy, upgrade/rollback tests and separate activation authorization.

## Acceptance criteria

- Source manifest validates against its schema and pins the exact source commit.
- No unreviewed source code is copied into BDFS core.
- CLI adapter rejects out-of-root paths and symlink escapes.
- CLI and MCP tests run offline and produce deterministic machine-readable evidence.
- Secrets are redacted from output and fixtures.
- Frontend/backend/worker remain independently packaged and have no implicit external-service activation.
- License and dependency inventories are recorded for every distributed component.
- BDFS CI passes on the integration branch.
- Draft PR remains unmerged pending review.

## Current limitations

This tranche records architecture and provenance only. It does not claim that MageTool has been installed, built, integrated into the BDFS CLI, exposed in a userspace image, or qualified for production use.


## BDFS-owned offline adapter (qualification tranche 2)

The first adapter is deliberately BDFS-owned rather than a direct invocation of MageTool's untrusted CLI/MCP implementation. It inventories one explicitly selected local workspace, hashes regular files, and reports a small set of credential-like patterns without returning matched values or source snippets.

Run it explicitly:

```sh
python3 scripts/magetool-bdfs-audit.py --workspace /path/to/approved/workspace
```

The adapter:
- requires an existing directory and resolves the selected root before traversal;
- does not follow symlinks, and records links as links without opening their targets;
- rejects entries that resolve outside the approved root;
- applies deterministic ordering and bounded depth, file-count, per-file-size and total-byte limits;
- opens candidate files with `O_NOFOLLOW` where the platform provides it and verifies the opened object is a regular file;
- emits only paths, rule identifiers and severity for findings; it never emits matched secret values or file excerpts;
- produces stable JSON with no timestamps or machine-specific absolute paths;
- does not execute Git, shell commands, package scripts, MageTool code, MCP servers or network requests.

The scanner is intentionally narrow and advisory. Its patterns are not a substitute for a dedicated secret scanner, and neither positive nor negative results authorize a security decision. Symlink records contain only a boolean escape indicator, not the target path.

Offline tests cover deterministic output, credential-value redaction, symlink non-following, depth/file/byte limits and non-directory roots. This adapter does not yet qualify MageTool's original CLI/MCP code; that requires a separate upstream patch review and runtime test tranche.

## Remaining component qualification

The frontend, backend and worker remain deferred and independently unqualified. Their dependency lockfiles and service routes require separate review before recipes are added. In particular, deployment workflows and environment examples in upstream MageTool are reference material only and must not be copied into BDFS automation or executed as part of this integration.

See also the component-by-component findings and explicit packaging decisions in [the MageTool component audit](magetool-component-audit.md).
