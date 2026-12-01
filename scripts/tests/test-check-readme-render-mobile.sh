#!/usr/bin/env bash
# Regression tests for mobile-specific README rendering diagnostics.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CHECKER="$ROOT/scripts/check-readme-render.sh"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

fail() {
  echo "test-check-readme-render-mobile: $*" >&2
  exit 1
}

cat > "$tmp/align.md" <<'EOF'
# Mobile fixture

[![AI agent ready](https://img.shields.io/badge/AI_agent-ready-2ea44f)](https://example.com)

<img src="https://raw.githubusercontent.com/example/project/main/image.png" alt="fixture" align="left">
EOF

set +e
align_output="$(bash "$CHECKER" "$tmp/align.md" 2>&1)"
align_status=$?
set -e
[[ "$align_status" -eq 0 ]] || fail "align fixture returned $align_status: $align_output"
grep -q '<img align=...>' <<<"$align_output" || fail "align warning was not reported"

cat > "$tmp/uppercase-image.md" <<'EOF'
# Mobile fixture

[![AI agent ready](https://img.shields.io/badge/AI_agent-ready-2ea44f)](https://example.com)

![fixture](https://raw.githubusercontent.com/example/project/main/image.PNG)
EOF

set +e
image_output="$(bash "$CHECKER" "$tmp/uppercase-image.md" 2>&1)"
image_status=$?
set -e
[[ "$image_status" -eq 0 ]] || fail "uppercase image fixture returned $image_status: $image_output"
grep -q 'uppercase extension' <<<"$image_output" || fail "uppercase image extension warning was not reported"

echo "test-check-readme-render-mobile: all mobile diagnostics passed"
