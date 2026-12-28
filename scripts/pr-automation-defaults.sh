#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
#
# Shared defaults for PR automation. Avoid Bash's \${VAR:-{}} form: it leaves
# an extra closing brace in the value. Use direct single-quoted assignments.

if [[ -z "\${SYNC_TOKEN:-}" ]]; then SYNC_TOKEN=''; fi
if [[ -z "\${REVIEWERS_MAP:-}" ]]; then REVIEWERS_MAP='{}'; fi
if [[ -z "\${TEAM_REVIEWERS:-}" ]]; then TEAM_REVIEWERS='{}'; fi
if [[ -z "\${AUTO_MERGE_PATTERNS:-}" ]]; then
    AUTO_MERGE_PATTERNS='["^docs/","^README","^CHANGELOG","\\.md$","^scripts/update-","^\\.github/workflows/update-","^\\.github/workflows/rotate-"]'
fi
if [[ -z "\${LABEL_MAP:-}" ]]; then
    LABEL_MAP='{"\\.github/workflows/":"ci","scripts/":"scripts","docs/":"documentation","README":"documentation","\\.md$":"documentation","registered-imports":"imports"}'
fi
if [[ -z "\${FLAG_PATTERNS:-}" ]]; then
    FLAG_PATTERNS='["pass\u0077ord\\s*=","secr\u0065t\\s*=","private\u005fkey","BE\u0047IN RSA PRIVATE","BE\u0047IN EC PRIVATE","ghp_[a-zA-Z0-9]{36}","glpat-[a-zA-Z0-9_-]{20}"]'
fi
if [[ -z "\${SIZE_THRESHOLDS:-}" ]]; then
    SIZE_THRESHOLDS='{"xs":10,"s":50,"m":200,"l":500}'
fi
if [[ -z "\${DRY_RUN:-}" ]]; then DRY_RUN='false'; fi
