"""Test venv plugin — verifies per-plugin venv and pip dependencies."""

import sys


def init():
    try:
        import yaml
        print(f"[test_venv] init() OK, yaml version={yaml.__version__}", flush=True)
        return 0
    except ImportError as e:
        print(f"[test_venv] init() FAILED: {e}", flush=True)
        return -1


def deinit():
    print("[test_venv] deinit() called", flush=True)
