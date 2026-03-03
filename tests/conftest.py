import os
import sys
import pytest
import subprocess
import shutil
import configparser

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(TESTS_DIR)
BUILD_DIR = os.path.join(PROJECT_DIR, "build")
FIXTURES_DIR = os.path.join(TESTS_DIR, "fixtures")


@pytest.fixture(scope="session")
def stage_config():
    config = configparser.ConfigParser()
    config.read(os.path.join(TESTS_DIR, "stage-env.conf"))
    return config


@pytest.fixture(scope="session")
def build_dir():
    return BUILD_DIR


@pytest.fixture(scope="session")
def project_dir():
    return PROJECT_DIR


@pytest.fixture(scope="session")
def ensure_built(build_dir, project_dir):
    """Ensure project is built before running e2e tests."""
    if not os.path.exists(build_dir):
        os.makedirs(build_dir)
    cmake_cmd = [
        "cmake", project_dir,
        "-DBUILD_WITH_NODE=ON",
        "-DBUILD_PLUGIN_PACKAGE=ON",
        "-DCMAKE_BUILD_TYPE=Debug",
    ]
    subprocess.run(cmake_cmd, cwd=build_dir, check=True, capture_output=True)
    make_cmd = ["make", "-j" + str(os.cpu_count() or 4),
                "cellframe-node-plugin-python", "python_dap", "python_cellframe"]
    subprocess.run(make_cmd, cwd=build_dir, check=True, capture_output=True)
    return build_dir


@pytest.fixture
def plugin_so_path(ensure_built, build_dir):
    """Path to the built plugin .so file."""
    import platform
    arch = platform.machine()
    name = f"cellframe-node-plugin-python.linux-common.{arch}.so"
    path = os.path.join(build_dir, name)
    assert os.path.exists(path), f"Plugin .so not found: {path}"
    return path


@pytest.fixture
def manifest_path():
    return os.path.join(PROJECT_DIR, "dist", "plugin-python.json")


@pytest.fixture
def tmp_plugins_dir(tmp_path):
    """Temporary plugins directory with our plugin installed."""
    plugin_dir = tmp_path / "cellframe-node-plugin-python"
    plugin_dir.mkdir()
    return tmp_path
