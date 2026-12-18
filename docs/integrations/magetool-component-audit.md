# MageTool component security and packaging audit

- Upstream: https://github.com/Interested-Deving-1896/magetool
- Reviewed commit: `55fd2f15418324e80daf742ce2a813cc9ec3003d`
- Review type: static source inspection; no upstream scripts, builds, deployment workflows or services executed
- Overall status: **not qualified for packaging or environment exposure**

## Executive decision

Keep MageTool registered as a pinned upstream source, but do not copy or activate the full application yet. The CLI/MCP code has material workspace-boundary and sensitive-output issues. The media service stack has upload, service-exposure, and worker isolation concerns. BDFS should use its own bounded offline adapter while upstream hardening and component-by-component qualification proceed.

## Findings

### Critical — insecure fallback API secret

`backend/config.py` defines a static `API_SECRET` fallback and only prints a warning when it is active. A deployable backend must fail closed when a strong secret is absent; a warning is not an access-control boundary. The frontend is also instructed to mirror the secret through a public-prefixed environment variable, which must not be used to distribute a server credential.

**Disposition:** backend packaging blocked until authentication is redesigned around server-side secrets, safe defaults, and tests proving unauthenticated access is denied.

### High — overly broad worker CORS policy

`backend/worker/main.py` configures wildcard origins together with credentialed CORS and accepts uploads to a processing endpoint. This is not an acceptable default for a service that may receive user files.

**Disposition:** worker remains disabled. Require explicit origin allowlists, no wildcard credential mode, authentication between coordinator and workers, and network isolation.

### High — upload limits and content validation are not enforced at the streaming boundary

The backend's request-body middleware checks only the declared `Content-Length`; it does not establish an aggregate streaming limit for requests without that header. Several upload helpers stream chunks to disk without checking a maximum while writing. Other validation helpers read the entire upload into memory to measure size and then rewind it. The worker's upload helper similarly streams without a configured maximum. In addition, the upload MIME validator accepts a file when either the declared content type **or** detected content type is allow-listed, so an allow-listed client-supplied header can satisfy the check even when content detection disagrees.

**Disposition:** do not package upload endpoints until limits are enforced during streaming, content validation fails closed on disagreement, and quotas cover concurrent jobs, disk usage, decoded media dimensions/duration, and per-job timeouts.

### High — path containment check uses a string prefix

`backend/middleware/security.py` implements path containment with `str(resolved_path).startswith(str(resolved_base))`. A sibling path sharing the same textual prefix can pass this check (for example, a base ending in `/data` and a candidate under `/database-escape`).

**Disposition:** replace with path-component containment (`Path.relative_to` after canonicalization), reject symlink escapes, and test sibling-prefix, traversal, dangling-link and race cases.

### High — CLI/MCP workspace boundary and sensitive output

The pinned CLI scanner accepts a caller-supplied directory and has no canonical approved-root policy or hard aggregate traversal budget. The MCP tool schema accepts arbitrary directory paths and defaults to the server's current working directory. The audit engine includes matched source-line snippets in reports, which can expose credential values. Its regex checks are narrow and are not a complete security scanner.

**Disposition:** BDFS does not directly invoke this implementation. The new BDFS-owned offline adapter enforces an explicit workspace, bounded traversal, symlink non-following and path/rule-only findings. Upstream CLI/MCP remains unqualified until patched and separately tested.

### Medium — deployment-oriented defaults and external behavior

The backend defaults to `HOST=0.0.0.0` and `DEBUG=True`; keep-alive behavior can be automatically enabled based on hosting environment variables. The worker is designed for distributed remote processing and has its own public service surface. These behaviors are unsuitable as implicit BDFS package-install side effects.

**Disposition:** any future service packages must default to disabled, bind to loopback unless explicitly configured, and require an explicit deployment profile and authorization.

### Medium — dependency reproducibility and install hooks are not qualified

The Python backend and worker requirements use open-ended minimum-version constraints rather than a fully resolved, hash-locked environment. The Node package manifests define lifecycle scripts (including a `prepare` build hook); package installation must therefore be treated as code execution, not as a passive metadata operation. The frontend and CLI lockfiles need independent reproducibility and license checks.

**Disposition:** generate per-component lock/constraint artifacts with hashes, SBOMs and license inventories. Do not execute upstream package lifecycle hooks in an acquisition or audit job; use isolated, reviewed build steps only after dependency review.

### Medium — provenance metadata needs reconciliation

The fork's CLI package metadata names a different author/repository identity (`Wolvestorm11`) than the reviewed fork and its declared parent. This may be inherited metadata, but authorship, copyright notices, and redistribution provenance must be reconciled before vendoring source.

**Disposition:** preserve the upstream license and notices; verify contributor attribution and per-component licensing before source redistribution.

## Component decisions

| Component | Current decision | Reason |
|---|---|---|
| BDFS-owned offline adapter | Implemented, CI pending | Bounded, read-only, advisory; no upstream code execution |
| MageTool CLI | Deferred | Workspace boundary, output redaction, traversal budgets |
| MageTool MCP | Deferred | Arbitrary path schema, inherited CLI risks, protocol hardening required |
| Frontend | Deferred | Dependency tree and browser upload/media behavior require independent review |
| Backend API | Blocked | Fallback secret, upload limits, path validation, CORS/service defaults |
| Worker | Blocked | Wildcard credentialed CORS, unbounded uploads, unauthenticated distributed processing |
| Deployment workflows | Excluded | No deployments or service activation authorized |

## Required qualification gates

1. Reconcile source authorship and license notices; produce per-component dependency/SBOM and license inventories.
2. Patch and test CLI/MCP workspace-root enforcement, traversal budgets, redaction, schema validation, error handling and stdio-only behavior.
3. Patch backend path containment, authentication, CORS, upload streaming limits, temp-file isolation/cleanup and resource budgets.
4. Require authenticated coordinator-to-worker communication, private network placement and worker upload/output quotas.
5. Audit frontend routes, URL fetches, browser-side processing, dependency advisories and lockfile reproducibility.
6. Build each component independently in isolated, network-restricted CI; retain checksums and build attestations.
7. Add opt-in package recipes and userspace entry points only after the above gates pass.
8. Expose environment profiles only after package/runtime tests pass. Keep services disabled by default.

No production activation, live deployment, external API calls, remote listeners, automatic PR actions, or provider mutations are part of this review.
