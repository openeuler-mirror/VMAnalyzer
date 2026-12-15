#!/usr/bin/env python
# _*_coding: utf-8 _*_
#######################################################################################
# Copyright (c) 2023. China Mobile (SuZhou) Software Technology Co.,Ltd.
# VMAnalyzer is licensed under Mulan PSL v2.
# You can use this software according to the terms and conditions of the Mulan PSL v2.
# You may obtain a copy of Mulan PSL v2 at:
#          http://license.coscl.org.cn/MulanPSL2
# THIS SOFTWARE IS PROVIDED ON AN "AS IS" BASIS, WITHOUT WARRANTIES OF ANY KIND,
# EITHER EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO NON-INFRINGEMENT,
# MERCHANTABILITY OR FIT FOR A PARTICULAR PURPOSE.
# See the Mulan PSL v2 for more details.
#######################################################################################
import logging
import time


class VMStatsCollector:
    """Collects virtual machine statistics from libvirt.

    This class is responsible for periodically gathering performance
    statistics (e.g., CPU time) for all active VMs and storing them
    via the provided storage backend.

    Attributes:
        __vmFactory: The VMFactory instance used to access VMs.
        __statsStorage: The storage backend for saving statistics.
    """
    def __init__(self, vmFactory, statsStorage):
        self.__vmFactory = vmFactory
        self.__statsStorage = statsStorage

    def recordStats(self):
        vm_factory = self.__vmFactory
        if vm_factory is None:
            return

        vc = vm_factory.vc
        stats_info = {}
        for id, vm in list(vm_factory.vms.items()):
            try:
                dom = vc.lookupByUUIDString(vm['uuid'])
            except Exception as err:
                logging.debug('Unable to find VM: %s %s' % (vm['name'], err))
                continue
            timestamp = time.time()
            try:
                dom_info = dom.info()
            except Exception as err:
                logging.debug('Unable to get VM info: %s %s' % (vm['name'], err))
                continue
            stats_info[id] = {
                'uuid': vm['uuid'],
                'name': vm['name'],
                'vcpus': dom_info[3],
                'cputime': dom_info[4],
                'timestamp': int(timestamp)
            }
            logging.debug("recordStats: Name %s, UUID %s, vcpus %d, cputime %d, timestamp: %d"
                          % (vm['name'], vm['uuid'], dom_info[3], dom_info[4], timestamp))
        self.__statsStorage.saveStatsInfo(stats_info)
