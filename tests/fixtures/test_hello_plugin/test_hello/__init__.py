"""Test hello plugin — verifies that Python plugin loading works."""

_initialized = False


def init():
    global _initialized
    _initialized = True
    print("[test_hello] Plugin initialized successfully")
    return 0


def deinit():
    global _initialized
    _initialized = False
    print("[test_hello] Plugin deinitialized")
