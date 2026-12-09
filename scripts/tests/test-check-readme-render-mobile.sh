#!/usr/bin/env bash
# Regression tests for scripts/check-readme-render.sh.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CHECKER="${ROOT}/scripts/check-readme-render.sh"
TMPDIR_TEST="$(mktemp -d)"
trap 'rm -rf "${TMPDIR_TEST}"' EXIT

expect_status() {
  local expected="$1"
  local file="$2"
  local output status
  set +e
  output="$(bash "${CHECKER}" "${file}" 2>&1)"
  status=$?
  set -e
  if [[ "${status}" -ne "${expected}" ]]; then
    printf 'Expected exit %s, got %s for %s\n%s\n' "${expected}" "${status}" "${file}" "${output}" >&2
    exit 1
  fi
}

cat > "${TMPDIR_TEST}/valid.md" <<'EOF'
# Valid README

[![Built with Ona](https://ona.com/build-with-ona.svg)](https://ona.com)

A short description.
EOF
expect_status 0 "${TMPDIR_TEST}/valid.md"

cat > "${TMPDIR_TEST}/duplicate-h1.md" <<'EOF'
# First heading

[![Built with Ona](https://ona.com/build-with-ona.svg)](https://ona.com)

# Second heading
EOF
expect_status 1 "${TMPDIR_TEST}/duplicate-h1.md"

cat > "${TMPDIR_TEST}/unclosed-fence.md" <<'EOF'
# Fenced README

[![Built with Ona](https://ona.com/build-with-ona.svg)](https://ona.com)

```sh
echo "not closed"
EOF
expect_status 1 "${TMPDIR_TEST}/unclosed-fence.md"

cat > "${TMPDIR_TEST}/unclosed-ai-marker.md" <<'EOF'
# AI README

[![Built with Ona](https://ona.com/build-with-ona.svg)](https://ona.com)

<!-- AI:start:summary -->
This section is intentionally missing its end marker.
EOF
expect_status 1 "${TMPDIR_TEST}/unclosed-ai-marker.md"

echo "test-check-readme-render-mobile: all regression tests passed"
