#!/usr/bin/env bash
# SECURITY HOLD: direct credential rotation is intentionally disabled.
#
# The previous entry point read raw values from the environment and wrote them to
# repository Actions secrets. Do not restore direct PAT input or secret writes.
# No broker, independent bootstrap identity, consumer inventory, or verified
# cutover/rollback path is currently connected to this entry point.
#
# This guard intentionally does not read, inspect, print, transmit, or mutate
# any credential environment variable.

set -euo pipefail

printf '%s\n' \
  "Credential rotation is disabled: secure broker handoff is not implemented." \
  "No credential was read, transmitted, stored, changed, or revoked." >&2
exit 1
