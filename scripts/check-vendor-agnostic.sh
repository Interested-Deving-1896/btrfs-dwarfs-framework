#!/usr/bin/env bash
# Deployment-agnostic vendor fallback checker.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "${SCRIPT_DIR}/check-vendor-agnostic.py" "$@"
