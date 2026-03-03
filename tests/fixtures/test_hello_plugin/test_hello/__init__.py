"""Test hello plugin — basic lifecycle test."""

import sys


def init():
    print(f"[test_hello] init() called, Python {sys.version}", flush=True)
    return 0


def deinit():
    print("[test_hello] deinit() called", flush=True)
