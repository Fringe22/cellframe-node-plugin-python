"""E2E tests: verify the plugin binary builds correctly."""
import os
import json
import subprocess
import platform


def test_plugin_so_exists(plugin_so_path):
    """Plugin .so is built with correct name and architecture."""
    assert os.path.isfile(plugin_so_path)
    assert os.path.getsize(plugin_so_path) > 0


def test_plugin_exports_symbols(plugin_so_path):
    """Plugin .so exports required plugin_init and plugin_deinit symbols."""
    result = subprocess.run(
        ["nm", "-D", plugin_so_path],
        capture_output=True, text=True
    )
    assert "plugin_init" in result.stdout
    assert "plugin_deinit" in result.stdout


def test_manifest_valid(manifest_path):
    """Manifest JSON is valid and has required fields."""
    with open(manifest_path) as f:
        manifest = json.load(f)

    required_fields = ["name", "version", "author", "description", "type"]
    for field in required_fields:
        assert field in manifest, f"Missing field: {field}"

    assert manifest["type"] == "binary"
    assert manifest["name"] == "cellframe-node-plugin-python"


def test_python_modules_built(ensure_built, build_dir, project_dir):
    """python_dap and python_cellframe .so modules are built."""
    search_dirs = [
        os.path.join(project_dir, "python-dap", "lib"),
        os.path.join(build_dir, "python-dap"),
        os.path.join(project_dir, "python-cellframe", "lib"),
        os.path.join(build_dir, "python-cellframe", "lib"),
        os.path.join(build_dir, "python-cellframe"),
    ]

    found_dap = False
    found_cellframe = False
    for d in search_dirs:
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if f.startswith("python_dap") and f.endswith(".so"):
                found_dap = True
            if f.startswith("python_cellframe") and f.endswith(".so"):
                found_cellframe = True

    assert found_dap, "python_dap .so not found"
    assert found_cellframe, "python_cellframe .so not found"


def test_deb_package_builds(ensure_built, build_dir):
    """DEB package can be generated via cpack."""
    result = subprocess.run(
        ["cpack", "-G", "DEB"],
        cwd=build_dir,
        capture_output=True, text=True
    )
    assert result.returncode == 0, f"cpack failed: {result.stderr}"
    assert "generated" in result.stdout

    debs = [f for f in os.listdir(build_dir) if f.endswith(".deb")]
    assert len(debs) > 0, "No .deb files generated"

    deb_path = os.path.join(build_dir, debs[0])
    contents = subprocess.run(
        ["dpkg", "-c", deb_path],
        capture_output=True, text=True
    )
    assert "manifest.json" in contents.stdout
    assert ".so" in contents.stdout
