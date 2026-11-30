#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-or-later
# Fail when vendor source embeds a distro-specific fallback instead of receiving
# the value from deployment configuration.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
TARGET="${1:-vendor}"

case "${TARGET}" in
  vendor|vendor/*) ;;
  *)
    echo "ERROR: scan target must be vendor or a path below vendor/" >&2
    exit 2
    ;;
esac

TARGET_PATH="${REPO_ROOT}/${TARGET}"
if [[ ! -d "${TARGET_PATH}" ]]; then
  echo "ERROR: vendor scan target does not exist: ${TARGET}" >&2
  exit 2
fi
VENDOR_ROOT="$(realpath "${REPO_ROOT}/vendor")"
TARGET_REAL="$(realpath "${TARGET_PATH}")"
if [[ "${TARGET_REAL}" != "${VENDOR_ROOT}" && "${TARGET_REAL}" != "${VENDOR_ROOT}/"* ]]; then
  echo "ERROR: vendor scan target resolves outside vendor/: ${TARGET}" >&2
  exit 2
fi

python3 - "${TARGET_PATH}" <<'PY'
from __future__ import annotations

import re
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
distro = (
    r"ubuntu|debian|devuan|fedora|arch(?:linux)?|alpine|opensuse|suse|"
    r"rhel|centos|rocky|alma|gentoo|manjaro|nixos|kali|linuxmint|pop!_os"
)
mirror = r"(?:mirrorlist(?:\.[a-z0-9.-]+)?|sources\.list|pacman\.conf|dnf\.conf)"
fallbacks = [
    re.compile(
        rf"\$\{{[A-Za-z_][A-Za-z0-9_]*:-[^}}]*(?:{distro}|{mirror})[^}}]*\}}",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\|\|\s*['\"][^'\"]*(?:{distro}|{mirror})[^'\"]*['\"]",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\?\?\s*['\"][^'\"]*(?:{distro}|{mirror})[^'\"]*['\"]",
        re.IGNORECASE,
    ),
]
extensions = {
    ".sh", ".bash", ".yml", ".yaml", ".ts", ".tsx", ".js", ".mjs", ".cjs", ".json",
}
excluded = {".git", "node_modules", "dist", "build", "coverage"}
findings = []

for path in sorted(root.rglob("*")):
    if any(part in excluded for part in path.parts):
        continue
    if path.is_symlink() or not path.is_file() or path.suffix.lower() not in extensions:
        continue
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        continue
    for number, line in enumerate(text.splitlines(), 1):
        if any(pattern.search(line) for pattern in fallbacks):
            findings.append((path.relative_to(root), number, line.strip()))

if findings:
    for path, number, line in findings:
        print(f"{path}:{number}: distro-specific fallback: {line}")
    print(f"Found {len(findings)} distro-specific fallback(s) in {root}")
    raise SystemExit(1)

print(f"PASS: no distro-specific fallback expressions found in {root}")
PY
