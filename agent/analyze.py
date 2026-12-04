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
from utils import config


class VMStatsAnalyze(object):
    def __init__(self, vmFactory):
        self.__vmFactory = vmFactory

    def analyzeStats(self, vmID, vmStatsInfo):

        vm_factory = self.__vmFactory
        if vmID not in vm_factory.vms:
            return []
        vm_info = vm_factory.getVM(vmID)
        if len(vmStatsInfo) < 2:
            logging.warning("There are too less stats of VM: %s", vm_info['name'])
            return []

        analyzers_list = []
        logging.debug('Length of VM stats: %d', len(vmStatsInfo))
        
        last_cpu_util = 0.0

        for i in range(len(vmStatsInfo) - 1):
            if vmStatsInfo[i]['uuid'] != vmStatsInfo[i+1]['uuid']:
                logging.warning("We got mismatched UUID stats of VM: %s", vm_info['name'])
                continue
            vcpu_count = vmStatsInfo[i]['vcpus']
            if vcpu_count <= 0:
                logging.warning("We got invalid vcpu count of VM: %s", vm_info['name'])
                continue
            logging.debug('VM %s: previous cputime: %ld, latter cputime: %ld, '
                          'previous timestamp: %d, latter timestamp: %d',
                          vm_info['name'], vmStatsInfo[i]['cputime'], vmStatsInfo[i+1]['cputime'],
                          vmStatsInfo[i]['timestamp'], vmStatsInfo[i+1]['timestamp'])

            delta_cputime = int(vmStatsInfo[i+1]['cputime']) - int(vmStatsInfo[i]['cputime'])
            delta_timestamp = vmStatsInfo[i+1]['timestamp'] - vmStatsInfo[i]['timestamp']
            if delta_timestamp <= 0:
                logging.warning("We got wrong timestamp of VM: %s", vm_info['name'])
                continue
            # cputime 是 libvirt 的累计值。VM 被销毁后重新拉起（硬重启）时
            # 该计数器会从 0 重新累计，而 libvirt 会复用相同的 domain id，
            # 于是同一个 uuid 下会出现「后一条 cputime 比前一条小」的采样对。
            # 直接按差值计算会把利用率算成负数（例如 -165.00%），并写进
            # vm['analyzers'] 被后续报表沿用，这里按无效采样对跳过。
            if delta_cputime < 0:
                logging.warning("We got decreased cputime of VM: %s "
                                "(counter reset after reboot)", vm_info['name'])
                continue
            if vcpu_count <= 0:
                logging.warning("We got invalid vcpu count of VM: %s", vm_info['name'])
                continue

            cpu_util = delta_cputime * 100.0 / (delta_timestamp * vcpu_count * 1e9)

            last_cpu_util = cpu_util

            logging.debug('VM %s: vcpu count: %d, cpu utilization: %.2f%%',
                          vm_info['name'], vcpu_count, cpu_util)

            analyzers_info = {
                'Current_cpu_utilization': round(cpu_util, 4),
                'TimeStamp': vmStatsInfo[i + 1]['timestamp'],
                'name': vm_info['name']
            }
            trend = "stable"
            if len(analyzers_list) > 0:
                # analyzers_list 的元素是 {uuid: analyzers_info}，上一次利用率
                # 必须按 uuid 取出来，之前直接 .get('cpu_util') 永远取不到，
                # 退化成本次值自比，trend 恒为 stable。
                prev_info = analyzers_list[-1].get(vm_info['uuid'], {})
                prev_util = prev_info.get('Current_cpu_utilization', cpu_util)
                if cpu_util > prev_util * 1.1:
                    trend = "rising"
                elif cpu_util < prev_util * 0.9:
                    trend = "falling"
            analyzers_info['trend'] = trend

            analyzers_list.append({vm_info['uuid']: analyzers_info})

        vm_factory.setVMAnalyzers(vmID, round(last_cpu_util, 4))
        return analyzers_list
