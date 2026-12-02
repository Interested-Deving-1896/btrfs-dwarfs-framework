#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Self-tests for the README mobile/rendering checker.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CHECKER="$ROOT/scripts/check-readme-render.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# A minimal, valid README should pass without warnings.
cat > "$TMP/valid.md" <<'EOF'
# Fixture

[![Built with Ona](https://ona.com/build-with-ona.svg)](https://ona.com)
EOF
output="$(bash "$CHECKER" "$TMP/valid.md" 2>&1)"
grep -q "no issues found" <<< "$output"

# The repository's rewrite-mode directive is workflow metadata, not a leaked
# log line or a bare Markdown reference.
cat > "$TMP/rewrite-directive.md" <<'EOF'
[update-readmes]   Mode: rewrite — migrating to template structure...
# Fixture

[![Built with Ona](https://ona.com/build-with-ona.svg)](https://ona.com)
EOF
output="$(bash "$CHECKER" "$TMP/rewrite-directive.md" 2>&1)"
grep -q "no issues found" <<< "$output"

# Missing H1 is an error and must produce a non-zero exit.
cat > "$TMP/missing-h1.md" <<'EOF'
A document without a heading.
EOF
if bash "$CHECKER" "$TMP/missing-h1.md" >"$TMP/error.out" 2>&1; then
  echo "expected missing-H1 fixture to fail" >&2
  exit 1
fi
grep -q "missing H1 heading" "$TMP/error.out"

# Mobile-incompatible alignment is a warning, not a structural error.
cat > "$TMP/mobile-warning.md" <<'EOF'
# Mobile fixture

[![Built with Ona](https://ona.com/build-with-ona.svg)](https://ona.com)

<img src="https://raw.githubusercontent.com/example/project/main/image.png" alt="fixture" align="right">
EOF
output="$(bash "$CHECKER" "$TMP/mobile-warning.md" 2>&1)"
grep -q "align attribute stripped by GFM" <<< "$output"

echo "test-check-readme-render-mobile: all self-tests passed"
