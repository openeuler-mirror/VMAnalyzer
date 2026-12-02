#!/usr/bin/env python3
# Copyright (c) 2025 China Mobile (SuZhou). VMAnalyzer Mulan PSL v2.
"""Monitor CPU frequency scaling."""
import json
import os
import glob
import time as t
import shlex
import logging
LOG = logging.getLogger(__name__)
d={"time":t.strftime("%Y-%m-%dT%H:%M:%SZ",t.gmtime()),"cpus":{}}
for cd in glob.glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq"):
    cpu=cd.split("/cpu")[1].split("/")[0]; info={}
    for f in ["scaling_cur_freq","scaling_governor","scaling_max_freq"]:
        try:
            with open(os.path.join(cd,f)) as fh: info[f]=fh.read().strip()
        except Exception: info[f]=None
    d["cpus"][cpu]=info
LOG.debug(json.dumps(d,indent=2))
