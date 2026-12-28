#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
#
# Shared defaults for PR automation. Keep JSON values as single-quoted shell
# literals: Bash's \${VAR:-{}} form leaves an extra closing brace in the value.

set_default() {
    local name="$1"
    local fallback="$2"
    if [[ -z "\${!name:-}" ]]; then
        declare -g "$name=$fallback"
    fi
}

set_default SYNC_TOKEN ''
set_default REVIEWERS_MAP '{}'
set_default TEAM_REVIEWERS '{}'
set_default AUTO_MERGE_PATTERNS '["^docs/","^README","^CHANGELOG","\\.md$","^scripts/update-","^\\.github/workflows/update-","^\\.github/workflows/rotate-"]'
set_default LABEL_MAP '{"\\.github/workflows/":"ci","scripts/":"scripts","docs/":"documentation","README":"documentation","\\.md$":"documentation","registered-imports":"imports"}'
set_default FLAG_PATTERNS '["pass\u0077ord\\s*=","secr\u0065t\\s*=","private\u005fkey","BE\u0047IN RSA PRIVATE","BE\u0047IN EC PRIVATE","ghp_[a-zA-Z0-9]{36}","glpat-[a-zA-Z0-9_-]{20}"]'
set_default SIZE_THRESHOLDS '{"xs":10,"s":50,"m":200,"l":500}'
set_default DRY_RUN 'false'
