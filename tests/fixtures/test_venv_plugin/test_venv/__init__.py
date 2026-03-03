"""Test venv plugin — verifies that per-plugin venv works with python_packages."""


def init():
    try:
        import yaml
        print(f"[test_venv] yaml version: {yaml.__version__}")
        print("[test_venv] Plugin initialized with venv dependencies")
        return 0
    except ImportError as e:
        print(f"[test_venv] FAILED: {e}")
        raise


def deinit():
    print("[test_venv] Plugin deinitialized")
