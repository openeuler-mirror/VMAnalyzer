#!/usr/bin/env python3
# Copyright (c) 2025 China Mobile (SuZhou). VMAnalyzer Mulan PSL v2.

"""Gather module for get vm vhost net queue info."""

import shlex

"""Collect vhost-net queue info."""
import subprocess as sp
import json
import glob
import time as t
import logging
LOG = logging.getLogger(__name__)
d={"time":t.strftime("%Y-%m-%dT%H:%M:%SZ",t.gmtime()),"vms":{}}
for vm in (sp.run("virsh list --name|grep -v ^$|grep -v ^-$",shell=True,capture_output=True,text=True,timeout=30).stdout.strip().split()):
    ps=sp.run(f"ps aux|grep qemu.*{shlex.quote(str(vm))}|grep -v grep",shell=True,capture_output=True,text=True).stdout
    for ln in ps.split("\n"):
        p=ln.split()
        if len(p)>=2:
            try:
                pid=int(p[1])
                d["vms"][vm]={"pid":pid,"threads":len(glob.glob(f"/proc/{shlex.quote(str(pid))}/task/*")),"fds":len(glob.glob(f"/proc/{shlex.quote(str(pid))}/fd/*"))}
                break
            except Exception: pass
LOG.debug(json.dumps(d,indent=2))
