#!/usr/bin/env python3
# _*_coding: utf-8 _*_
"""Gather module for get vm define time."""

from __future__ import annotations
import json
import os
from datetime import datetime
import subprocess
from typing import Dict, Any
import shlex
import logging
LOG = logging.getLogger(__name__)


def execute_cmd(cmd: list, timeout: int = 30) -> Dict[str, Any]:
    """Documentation for this component."""
    result = {
        "code": -1,
        "stdout": "",
        "stderr": ""
    }
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout
        )
        result["code"] = proc.returncode
        result["stdout"] = proc.stdout.strip()
        result["stderr"] = proc.stderr.strip()
    except subprocess.TimeoutExpired:
        result["stderr"] = f"Command timed out（{timeout}s）: {' '.join(cmd)}"
    except Exception as e:
        result["stderr"] = f"Command raised an exception: {str(e)}"
    return result


def get_vm_list() -> list:
    """Documentation for this component."""
    cmd_result = execute_cmd(["virsh", "list", "--all", "--name"])
    if cmd_result["code"] != 0:
        return []
    return [vm for vm in cmd_result["stdout"].split("\n") if vm.strip()]


def get_vm_define_time(vm_name: str) -> Dict[str, Any]:
    """Documentation for this component."""
    result = {
        "vm_name": vm_name,
        "creation_time": "",
        "creation_time_ts": 0,
        "source": "",
        "success": False,
        "error": ""
    }

    xml_file = f"/etc/libvirt/qemu/{vm_name}.xml"
    if os.path.exists(xml_file):
        try:
            ts = os.path.getctime(xml_file)
            creation_time = datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")
            result["creation_time"] = creation_time
            result["creation_time_ts"] = ts
            result["source"] = "xml_file"
            result["success"] = True
            return json.dumps(result, ensure_ascii=False, indent=2)
        except Exception as e:
            result["error"] = f"读取XML文件时间失败: {str(e)}"
    else:
        result["error"] = "Operation message"

    return json.dumps(result, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    import sys

    vms = get_vm_list()
    if not vms:
         LOG.debug(json.dumps({"error": "No virtual machines found or virsh command failed"}, ensure_ascii=False, indent=2))
         sys.exit(1)

    results = []
    for vm in vms:
        vm_result = get_vm_define_time(vm)
        results.append(vm_result)

    # Output results for all virtual machines as JSON.
    LOG.debug(json.dumps(results, ensure_ascii=False, indent=2))
