#!/usr/bin/env python3
"""Offline, non-destructive QEMU disk inspection and conversion for BDFS.

This adapter never imports into Incus, launches guests, or publishes artifacts.
Conversion requires an explicit caller assertion that the source is offline.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

INPUT_FORMATS = {"raw", "qcow2", "vmdk", "vdi", "vpc", "vhdx", "qed", "parallels"}
OUTPUT_FORMATS = {"raw", "qcow2", "vmdk"}
VMDK_SUBFORMATS = {
    "monolithicSparse", "monolithicFlat", "twoGbMaxExtentSparse",
    "twoGbMaxExtentFlat", "streamOptimized",
}
VMDK_EXTENT_FORMATS = {"SPARSE", "FLAT", "ZERO"}
MAX_TIMEOUT = 3600
CHUNK_SIZE = 1024 * 1024
Runner = Callable[..., subprocess.CompletedProcess[str]]


class AdapterError(ValueError):
    """A safe refusal or external-tool failure."""


def regular_file(path: Path, label: str) -> Path:
    if path.is_symlink() or not path.is_file():
        raise AdapterError(f"{label}: must be an existing regular, non-symlink file")
    return path.resolve(strict=True)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run_qemu(binary: str, args: list[str], timeout: int,
             runner: Runner = subprocess.run) -> str:
    try:
        result = runner([binary, *args], text=True, capture_output=True,
                        check=False, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise AdapterError(f"qemu-img invocation failed: {exc}") from exc
    if result.returncode:
        detail = (result.stderr or result.stdout or "no diagnostic output").strip()
        raise AdapterError(f"qemu-img exited {result.returncode}: {detail[:2000]}")
    return result.stdout


def validate_vmdk_extents(info: dict[str, Any], path: Path) -> None:
    """Fail closed unless QEMU identifies one self-contained descriptor extent."""
    specific = info.get("format-specific")
    if not isinstance(specific, dict) or specific.get("type") != "vmdk":
        raise AdapterError("VMDK format-specific metadata is missing or unrecognized")
    data = specific.get("data")
    if not isinstance(data, dict):
        raise AdapterError("VMDK extent metadata is missing or malformed")
    extents = data.get("extents")
    if not isinstance(extents, list) or not extents:
        raise AdapterError("VMDK extent list is missing or malformed")
    if len(extents) != 1:
        raise AdapterError("multi-extent VMDK layouts are rejected until all extent files can be admitted as one bundle")
    extent = extents[0]
    if not isinstance(extent, dict):
        raise AdapterError("VMDK extent entry is malformed")
    filename = extent.get("filename")
    if not isinstance(filename, str) or filename != path.name:
        raise AdapterError("external VMDK extent files are rejected until bundle hashing and staging are implemented")
    extent_format = extent.get("format")
    if not isinstance(extent_format, str) or extent_format.upper() not in VMDK_EXTENT_FORMATS:
        raise AdapterError("VMDK extent format is missing or unsupported")


def qemu_info(binary: str, path: Path, timeout: int,
              runner: Runner = subprocess.run) -> dict[str, Any]:
    output = run_qemu(binary, ["info", "--output=json", str(path)], timeout, runner)
    try:
        info = json.loads(output)
    except json.JSONDecodeError as exc:
        raise AdapterError("qemu-img info returned invalid JSON") from exc
    if not isinstance(info, dict):
        raise AdapterError("qemu-img info must return a JSON object")
    fmt = info.get("format")
    if fmt not in INPUT_FORMATS:
        raise AdapterError(f"unsupported or unrecognized disk format: {fmt!r}")
    if info.get("encrypted") is True:
        raise AdapterError("encrypted disk images are not accepted by this adapter")
    if info.get("backing-filename"):
        raise AdapterError("backing-file images are rejected; flattening must be a separate reviewed operation")
    if info.get("snapshots"):
        raise AdapterError("images containing internal snapshots are rejected pending explicit snapshot policy")
    if fmt == "vmdk":
        validate_vmdk_extents(info, path)
    return info


def inspect_disk(source: Path, binary: str = "qemu-img", timeout: int = 120,
                 runner: Runner = subprocess.run) -> dict[str, Any]:
    source = regular_file(source, "source")
    version = run_qemu(binary, ["--version"], timeout, runner).strip()
    info = qemu_info(binary, source, timeout, runner)
    return {
        "result": "inspected", "source": str(source),
        "source_size_bytes": source.stat().st_size,
        "source_sha256": sha256_file(source), "qemu_img_version": version,
        "disk": info, "side_effects": False, "imported": False, "deployed": False,
    }


def convert_disk(source: Path, output: Path, output_format: str, *,
                 source_is_offline: bool, vmdk_subformat: str | None = None,
                 binary: str = "qemu-img", timeout: int = 3600,
                 runner: Runner = subprocess.run) -> dict[str, Any]:
    if not source_is_offline:
        raise AdapterError("conversion refused: pass --source-is-offline only after staging an offline immutable copy")
    if output_format not in OUTPUT_FORMATS:
        raise AdapterError(f"unsupported output format: {output_format}")
    if vmdk_subformat and (output_format != "vmdk" or vmdk_subformat not in VMDK_SUBFORMATS):
        raise AdapterError("VMDK subformat is invalid or only applies to VMDK output")
    source = regular_file(source, "source")
    output = output.expanduser()
    if output.exists() or output.is_symlink():
        raise AdapterError("output must not already exist; refusing to overwrite")
    parent = output.parent.resolve(strict=True)
    if not parent.is_dir():
        raise AdapterError("output parent must be an existing directory")
    output = parent / output.name
    if output == source or output.name in {"", ".", ".."}:
        raise AdapterError("output must be a distinct file path")
    timeout = max(1, min(int(timeout), MAX_TIMEOUT))
    version = run_qemu(binary, ["--version"], timeout, runner).strip()
    before_digest = sha256_file(source)
    source_info = qemu_info(binary, source, timeout, runner)
    source_format = source_info["format"]
    args = ["convert", "-p", "-f", source_format, "-O", output_format]
    if vmdk_subformat:
        args.extend(["-o", f"subformat={vmdk_subformat}"])
    args.extend([str(source), str(output)])
    try:
        run_qemu(binary, args, timeout, runner)
        if output.is_symlink() or not output.is_file():
            raise AdapterError("qemu-img did not produce a regular output file")
        output_info = qemu_info(binary, output, timeout, runner)
        if output_info["format"] != output_format:
            raise AdapterError(f"output format mismatch: expected {output_format}, got {output_info['format']}")
        after_digest = sha256_file(source)
        if after_digest != before_digest:
            raise AdapterError("source changed during conversion; derivative rejected")
        return {
            "result": "converted-and-verified",
            "source": {"path": str(source), "format": source_format,
                       "size_bytes": source.stat().st_size, "sha256": before_digest},
            "output": {"path": str(output), "format": output_format,
                       "size_bytes": output.stat().st_size,
                       "sha256": sha256_file(output), "qemu_info": output_info},
            "adapter": {"id": "bdfs-qemu-img", "version": version},
            "vmdk_subformat_requested": vmdk_subformat,
            "lineage": {"parent_sha256": before_digest},
            "warnings": [
                "Conversion does not prove VM bootability.",
                "Firmware, controller, boot order and auxiliary-disk metadata are maintained separately.",
                "VMDK feature support depends on the installed QEMU build and source subtype.",
            ],
            "side_effects": True, "incus_imported": False,
            "guest_launched": False, "published": False,
        }
    except Exception:
        if output.exists() and not output.is_symlink() and output.is_file():
            output.unlink()
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qemu-img", default="qemu-img", help="qemu-img executable (default: qemu-img)")
    sub = parser.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect", help="read-only disk inspection")
    inspect.add_argument("source", type=Path)
    inspect.add_argument("--timeout", type=int, default=120)
    convert = sub.add_parser("convert", help="convert an offline staged disk copy")
    convert.add_argument("source", type=Path)
    convert.add_argument("output", type=Path)
    convert.add_argument("--output-format", required=True, choices=sorted(OUTPUT_FORMATS))
    convert.add_argument("--source-is-offline", action="store_true",
                         help="assert that source is a staged offline copy, not attached to a running VM")
    convert.add_argument("--vmdk-subformat", choices=sorted(VMDK_SUBFORMATS))
    convert.add_argument("--timeout", type=int, default=MAX_TIMEOUT)
    args = parser.parse_args()
    try:
        if args.command == "inspect":
            report = inspect_disk(args.source, args.qemu_img, args.timeout)
        else:
            report = convert_disk(args.source, args.output, args.output_format,
                                  source_is_offline=args.source_is_offline,
                                  vmdk_subformat=args.vmdk_subformat,
                                  binary=args.qemu_img, timeout=args.timeout)
    except (AdapterError, OSError) as exc:
        print(json.dumps({"result": "rejected", "error": str(exc), "side_effects": False},
                         sort_keys=True), file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
