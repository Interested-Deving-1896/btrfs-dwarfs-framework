#!/usr/bin/env python3
"""Fail when vendored source hardcodes distro-specific fallback values."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SOURCE_SUFFIXES = {".sh", ".bash", ".yml", ".yaml", ".js", ".jsx", ".ts", ".tsx"}

FALLBACK_PATTERNS = (
    ("shell-default", re.compile(r"\$\{\s*[A-Za-z_][A-Za-z0-9_]*(?::-|:=|-|=)([^}]+)\}")),
    ("or-fallback", re.compile(r"\|\|\s*(['\"])(.*?)\1")),
    ("nullish-fallback", re.compile(r"\?\?\s*(['\"])(.*?)\1")),
)

DISTRO_NAME = re.compile(
    r"(?i)(?<![a-z0-9])(?:ubuntu|debian|devuan|fedora|rhel|redhat|centos|"
    r"rocky|almalinux|archlinux|arch|manjaro|opensuse|suse|alpine|gentoo|"
    r"voidlinux|void|kali|raspbian|linuxmint|mint)(?![a-z0-9])"
)
DISTRO_PATH = re.compile(
    r"(?i)(?:/etc/(?:apt|yum\.repos\.d|dnf|pacman\.d|apk)/|"
    r"(?:^|[/_.-])mirrorlist(?:[/_.-]|$))"
)


def is_distro_specific(value: str) -> bool:
    """Return True only for recognizable distro names, paths, or URLs."""
    return bool(DISTRO_NAME.search(value) or DISTRO_PATH.search(value))


def scan_text(text: str) -> list[tuple[int, str, str]]:
    """Return (line number, fallback kind, value) for distro-specific defaults."""
    findings: list[tuple[int, str, str]] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        stripped = line.lstrip()
        if not stripped or stripped.startswith(("#", "//", "/*", "*", "<!--")):
            continue
        for kind, pattern in FALLBACK_PATTERNS:
            for match in pattern.finditer(line):
                if kind == "shell-default":
                    value = match.group(1).strip().strip("'\"")
                else:
                    value = match.group(2).strip()
                if is_distro_specific(value):
                    findings.append((line_number, kind, value))
    return findings


def scan_tree(root: Path) -> list[tuple[Path, int, str, str]]:
    findings: list[tuple[Path, int, str, str]] = []
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in SOURCE_SUFFIXES):
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            raise RuntimeError(f"cannot read {path}: {exc}") from exc
        for line_number, kind, value in scan_text(content):
            findings.append((path, line_number, kind, value))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vendor_dir", nargs="?", default="vendor", help="directory to scan (default: vendor)")
    args = parser.parse_args(argv)
    root = Path(args.vendor_dir)
    if not root.is_dir():
        print(f"[vendor-agnostic] ERROR: scan directory not found: {root}", file=sys.stderr)
        return 2
    try:
        findings = scan_tree(root)
    except RuntimeError as exc:
        print(f"[vendor-agnostic] ERROR: {exc}", file=sys.stderr)
        return 2
    if findings:
        for path, line_number, kind, value in findings:
            print(f"{path}:{line_number}: {kind}: distro-specific fallback {value!r}")
        print(f"[vendor-agnostic] FAILED: {len(findings)} finding(s) in {root}")
        return 1
    print(f"[vendor-agnostic] PASS: no distro-specific fallback defaults found in {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
