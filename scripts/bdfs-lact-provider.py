#!/usr/bin/env python3
"""Normalize captured LACT read-only API responses into a BDFS AAHE envelope.

This tool never opens a socket or invokes LACT. It accepts captured/synthetic
responses so mapping and policy can be tested offline before a separately
reviewed transport client is introduced.
"""
import argparse
import json
import re
import sys
from pathlib import Path

PROVIDER_ID = "lact.gpu"
LACT_REVISION = "8a04261e26d0fc3dc3960828d0d1c9d1d209a68e"
TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")


def response_data(response, expected_type=None):
    if not isinstance(response, dict) or response.get("status") != "ok":
        return None
    data = response.get("data")
    if expected_type is not None and not isinstance(data, expected_type):
        raise ValueError("LACT response data has an unexpected shape")
    return data


def normalize(source, collected_at):
    if not TIMESTAMP.fullmatch(collected_at):
        raise ValueError("collected_at must be an RFC3339 timestamp with timezone")

    devices_response = source.get("list_devices")
    devices = response_data(devices_response, list)
    base = {
        "contract_version": "1.0.0",
        "provider_id": PROVIDER_ID,
        "domain": "gpu",
        "interface": "LACT JSON API (captured response)",
        "interface_version": "LACT API at pinned source revision",
        "access": "read-only",
        "collected_at": collected_at,
        "source_revision": LACT_REVISION,
        "observations": [],
        "evidence_refs": [],
        "limitations": [
            "LACT is a GPU provider only; CPU, NPU and TPU evidence is owned by independent AAHE subengines.",
            "Provider observations are detection/observation only and do not qualify drivers, runtimes, controls or workloads.",
            "Input is a captured response; this adapter does not connect to or activate the LACT daemon.",
            "Only allowlisted identity and read-only descriptive fields are copied; configuration/control fields are excluded."
        ],
        "diagnostics": []
    }

    if devices is None:
        base["status"] = "unavailable"
        base["limitations"].append("LACT list_devices response was unavailable or returned an error.")
        return base

    details = source.get("device_info", {})
    if not isinstance(details, dict):
        raise ValueError("device_info must be an object keyed by LACT device ID")

    missing_details = False
    for index, device in enumerate(devices):
        if not isinstance(device, dict):
            raise ValueError("each list_devices entry must be an object")
        device_id = device.get("id")
        if not isinstance(device_id, str) or not device_id:
            raise ValueError("each LACT device requires a non-empty id")
        name = device.get("name")
        if name is not None and not isinstance(name, str):
            raise ValueError("LACT device name must be a string or null")

        observation = {
            "observation_id": f"lact-gpu-{index}",
            "subject": device_id,
            "state": "detected",
            "scope": "LACT list_devices"
        }
        if name:
            observation["value"] = {"name": name}

        detail_response = details.get(device_id)
        info = response_data(detail_response, dict) if detail_response is not None else None
        if info is None:
            missing_details = True
        else:
            value = observation.setdefault("value", {})
            driver = info.get("driver")
            if isinstance(driver, str):
                value["driver"] = driver
            vram = info.get("vram_size")
            if isinstance(vram, int) and not isinstance(vram, bool) and vram >= 0:
                value["vram_bytes"] = vram
            pci = info.get("pci_info")
            if isinstance(pci, dict):
                pci_device = pci.get("device_pci_info")
                if isinstance(pci_device, dict):
                    for source_key, target_key in (
                        ("vendor_id", "pci_vendor_id"),
                        ("model_id", "pci_device_id"),
                        ("vendor", "pci_vendor"),
                        ("model", "pci_model")
                    ):
                        item = pci_device.get(source_key)
                        if isinstance(item, (str, int)) and not isinstance(item, bool):
                            value[target_key] = item
            drm = info.get("drm_info")
            if isinstance(drm, dict):
                drm_name = drm.get("device_name")
                if isinstance(drm_name, str):
                    value["drm_device_name"] = drm_name
            api_info = info.get("api_info")
            if isinstance(api_info, dict):
                for key in ("vulkan_instances", "opencl_instances"):
                    entries = api_info.get(key)
                    if isinstance(entries, list):
                        value[key + "_count"] = len(entries)
            if not value:
                observation.pop("value", None)

        base["observations"].append(observation)

    if not devices:
        base["status"] = "success"
        base["limitations"].append("LACT reported no GPU devices; this does not affect CPU/NPU/TPU subengines.")
    elif missing_details:
        base["status"] = "partial"
        base["limitations"].append("One or more device_info responses were absent or unsuccessful; identity remains detected only.")
    else:
        base["status"] = "success"
    return base


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="JSON file containing captured LACT API responses")
    parser.add_argument("--output", type=Path, help="Write normalized provider-result JSON to this path")
    parser.add_argument("--collected-at", required=True, help="RFC3339 timestamp including timezone")
    args = parser.parse_args()
    try:
        source = json.loads(args.input.read_text(encoding="utf-8"))
        if not isinstance(source, dict):
            raise ValueError("input root must be an object")
        result = normalize(source, args.collected_at)
        rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
        else:
            sys.stdout.write(rendered)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"LACT adapter error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
