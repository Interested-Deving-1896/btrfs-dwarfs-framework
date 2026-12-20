#!/usr/bin/env bash
# shallow-reclone-gl.sh
#
# Replaces a GitLab repository's full history with a shallow clone from its
# upstream source. This operation is destructive and must be explicitly
# authorized by the workflow's confirmation input.
#
# Required env vars:
#   AUTHORIZE_DESTRUCTIVE_RECLONE — exact value REPLACE_MIRROR_HISTORY
#   GITLAB_TOKEN                  — GitLab PAT with write access to the target
#   UPSTREAM_URL                  — source URL (credential-bearing URL)
#   GITLAB_URL                    — GitLab target URL (credential-bearing URL)
#   GITLAB_PROJECT_ID             — numeric target project ID (audit context)
#
# Optional:
#   DEPTH                          — shallow depth (default: 50)

set -euo pipefail

if [[ "${AUTHORIZE_DESTRUCTIVE_RECLONE:-}" != "REPLACE_MIRROR_HISTORY" ]]; then
    echo "[shallow-reclone] ERROR: destructive mirror replacement is not authorized." >&2
    exit 64
fi

for required_var in GITLAB_TOKEN UPSTREAM_URL GITLAB_URL GITLAB_PROJECT_ID; do
    if [[ -z "${!required_var:-}" ]]; then
        echo "[shallow-reclone] ERROR: required variable ${required_var} is missing." >&2
        exit 64
    fi
done

DEPTH="${DEPTH:-50}"
if [[ ! "${DEPTH}" =~ ^[1-9][0-9]*$ ]]; then
    echo "[shallow-reclone] ERROR: DEPTH must be a positive integer." >&2
    exit 64
fi

info() { echo "[shallow-reclone] $*"; }

info "Upstream: ${UPSTREAM_URL//*@/***@}"
info "GitLab:   ${GITLAB_URL//*@/***@}"
info "Depth:    ${DEPTH}"
info "Target project ID: ${GITLAB_PROJECT_ID}"

work_dir=$(mktemp -d)
trap 'rm -rf "${work_dir}"' EXIT

info "Cloning upstream (depth=${DEPTH})..."
git clone --bare --depth="${DEPTH}" --no-tags "${UPSTREAM_URL}" "${work_dir}"

info "Fetching tags (depth=1)..."
git -C "${work_dir}" fetch --depth=1 --tags origin

info "Force-pushing branches to GitLab..."
git -C "${work_dir}" push --force "${GITLAB_URL}" \
    '+refs/heads/*:refs/heads/*'

info "Force-pushing tags to GitLab..."
git -C "${work_dir}" push --force "${GITLAB_URL}" \
    '+refs/tags/*:refs/tags/*'

info "Branch and tag pushes completed successfully."
info "GitLab housekeeping is intentionally not triggered automatically."
