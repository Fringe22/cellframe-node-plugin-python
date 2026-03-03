"""E2E tests: verify manifest JSON format and python_packages support."""
import json
import os
import pytest

FIXTURES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fixtures")


def test_hello_plugin_manifest():
    """Test hello plugin manifest has correct structure."""
    path = os.path.join(FIXTURES_DIR, "test_hello_plugin", "manifest.json")
    with open(path) as f:
        manifest = json.load(f)

    assert manifest["name"] == "test_hello"
    assert manifest["type"] == "python"
    assert "cellframe-node-plugin-python" in manifest["dependencies"]
    assert manifest["python_packages"] == []


def test_venv_plugin_manifest():
    """Test venv plugin manifest has python_packages."""
    path = os.path.join(FIXTURES_DIR, "test_venv_plugin", "manifest.json")
    with open(path) as f:
        manifest = json.load(f)

    assert manifest["name"] == "test_venv"
    assert manifest["type"] == "python"
    assert len(manifest["python_packages"]) > 0
    assert any("pyyaml" in pkg.lower() for pkg in manifest["python_packages"])


def test_binary_plugin_manifest(manifest_path):
    """Root plugin manifest is dap_plugin_manifest compatible."""
    with open(manifest_path) as f:
        manifest = json.load(f)

    forbidden_keys = ["runtime", "configuration", "compatibility", "files", "installation",
                      "build_info", "features"]
    for key in forbidden_keys:
        assert key not in manifest, f"Non-standard key found: {key}"

    assert isinstance(manifest.get("dependencies", []), list)
    assert isinstance(manifest.get("params", []), list)
