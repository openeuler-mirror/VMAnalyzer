#!/usr/bin/env python3
# Copyright (c) 2025 China Mobile (SuZhou). VMAnalyzer Mulan PSL v2.
"""Check disk I/O scheduler."""
import json
import glob
import time as t
import shlex
import logging
LOG = logging.getLogger(__name__)
d={"time":t.strftime("%Y-%m-%dT%H:%M:%SZ",t.gmtime()),"devices":{}}
for dev in glob.glob("/sys/block/*/queue/scheduler"):
    try:
        with open(dev) as f: d["devices"][dev.split("/")[3]]=f.read().strip()
    except Exception: pass
LOG.debug(json.dumps(d,indent=2))
