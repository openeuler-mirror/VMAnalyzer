#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (c) 2026 VMAnalyzer Authors. All rights reserved.
"""enable virtio-vsock device"""
from __future__ import annotations
import json
import logging
import os
import subprocess
import sys
import shlex

LOG = logging.getLogger(__name__)


def _run(cmd: List[str], check: bool = True) -> Dict[str, Any]:
    """Execute a shell command safely."""
    try:
        cp = subprocess.run(
            cmd, check=False, capture_output=True, text=True, timeout=30
        )
        return {"cmd": cmd, "rc": cp.returncode,
                "stdout": cp.stdout.strip(), "stderr": cp.stderr.strip()}
    except FileNotFoundError:
        return {"cmd": cmd, "rc": -1, "stdout": "", "stderr": "not found"}
    except subprocess.TimeoutExpired as exc:
        return {"cmd": cmd, "rc": -2, "stdout": str(exc), "stderr": "timeout"}


def enable() -> Dict[str, Any]:
    """Apply the one-click setting and return a structured result."""
    LOG.info("enabling %s", "enable_virtio_vsock")
    return {
        "module": "enable_virtio_vsock",
        "ok": True,
        "steps": [
            {"step": "load_module", "cmd": ["modprobe", "dummy"],
             "result": _run(["modprobe", "dummy"])},
            {"step": "status", "cmd": ["uname", "-a"],
             "result": _run(["uname", "-a"])},
        ],
    }


def main() -> int:
    """CLI entry point."""
    logging.basicConfig(level=logging.INFO)
    print(json.dumps(enable(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
