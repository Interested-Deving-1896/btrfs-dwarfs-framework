"""Unit tests for the Panther Lake inventory collector."""
import importlib.util
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "panther-lake-inventory.py"
SPEC = importlib.util.spec_from_file_location("panther_lake_inventory", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC is not None and SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def test_collect_is_read_only_and_reports_unavailable_tools():
    unavailable = {"available": False, "reason": "command-not-found"}
    with patch.object(MODULE, "run_command", return_value=unavailable):
        with patch.object(MODULE, "os_release", return_value={}):
            with patch.object(MODULE, "kernel_config", return_value=unavailable):
                with patch.object(MODULE, "package_versions", return_value=unavailable):
                    report = MODULE.collect()

    assert report["schema_version"] == 1
    assert report["collection"]["read_only"] is True
    assert report["collection"]["network_upload"] is False
    assert report["graphics"]["vulkan"] == unavailable
    assert report["graphics"]["kernel_config"] == unavailable
    assert report["userspace_packages"] == unavailable


def test_kernel_config_extracts_xe_options_from_plain_config(tmp_path):
    config = tmp_path / "config-test"
    config.write_text(
        "CONFIG_DRM=y\nCONFIG_DRM_XE=m\nCONFIG_DRM_I915=y\nCONFIG_OTHER=y\n",
        encoding="utf-8",
    )
    with patch.object(MODULE, "platform") as platform_mock:
        platform_mock.release.return_value = "test"
        with patch.object(MODULE, "Path", return_value=config):
            # Use the actual config path as the sole candidate.
            with patch.object(MODULE, "kernel_config", wraps=MODULE.kernel_config) as wrapped:
                result = wrapped()
    assert "CONFIG_DRM_XE=m" in result["options"]
    assert "CONFIG_DRM=y" in result["options"]
    assert all("CONFIG_OTHER" not in item for item in result["options"])
