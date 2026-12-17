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
import random
import unittest
import copy
from agent import analyze
from agent import vm
from utils import config


class VMStatsAnalyze(unittest.TestCase):
    def setUp(self):
        self.vm_vcpus = 4
        self.base_stats = {
            'uuid': '6717da86-fc51-474d-92fe-a76380c27c62',
            'name': 'instance-000003f9',
            'vcpus': self.vm_vcpus,
            'cputime': 11709109249836,
            'timestamp': 1599971572
        }
        self.test_id = 168
        self.test_time = 60
        self.cpu_util = 0.2
        test_stats = copy.deepcopy(self.base_stats)
        vm_factroy = vm.VMFactory()
        vm_info = {
            'uuid': test_stats['uuid'],
            'name': test_stats['name'],
            'cpu_util': self.cpu_util
        }
        vm_factroy.addVM(self.test_id, vm_info)
        # Generate simulated VM stats in 60 seconds
        self.stats_list = []
        for i in range(self.test_time):
            test_stats['cputime'] = test_stats['cputime'] + 100000 * test_stats['vcpus'] * int(self.cpu_util * 100)
            test_stats['timestamp'] = test_stats['timestamp'] + 1
            self.stats_list.append(copy.deepcopy(test_stats))

    def test_analyze(self):
        vm_factory = vm.VMFactory()
        vm_analyze = analyze.VMStatsAnalyze(vm_factory)
        vm_uuid = self.base_stats['uuid']
        vm_analyzers = vm_analyze.analyzeStats(self.test_id, self.stats_list)
        for analyzers_info in vm_analyzers:
            self.assertAlmostEqual(analyzers_info[vm_uuid]['Current_cpu_utilization'], self.cpu_util, places=5)
        self.assertAlmostEqual(vm_factory.getVMAnalyzers(self.test_id), self.cpu_util, places=5)

    def test_analyze_skips_mismatched_uuid_stats(self):
        vm_factory = vm.VMFactory()
        vm_info = {
            'uuid': self.base_stats['uuid'],
            'name': self.base_stats['name'],
            'cpu_util': self.cpu_util
        }
        vm_factory.addVM(self.test_id, vm_info)
        vm_analyze = analyze.VMStatsAnalyze(vm_factory)

        bad_stats = copy.deepcopy(self.stats_list[:2])
        bad_stats[1]['uuid'] = 'different-vm-uuid'

        self.assertEqual(vm_analyze.analyzeStats(self.test_id, bad_stats), [])
        self.assertEqual(vm_factory.getVMAnalyzers(self.test_id), 0.0)

    def test_trend_rising(self):
        #Test that CPU utilization trend is marked as 'rising' when increase > 10%.
        vm_factory = vm.VMFactory()
        vm_uuid = 'trend-test-uuid'
        vm_info = {'uuid': vm_uuid, 'name': 'trend-vm', 'cpu_util': 0.0, 'vcpu_count': 1}
        test_id = 999
        vm_factory.addVM(test_id, vm_info)

        analyzer = analyze.VMStatsAnalyze(vm_factory)

        # 两个采样区间：20% → 25%，第二个区间相对第一个上升 >10%
        stats = [
            {'uuid': vm_uuid, 'timestamp': 1000, 'cputime': 0, 'vcpus': 1},
            {'uuid': vm_uuid, 'timestamp': 1001, 'cputime': int(0.2 * 1e9), 'vcpus': 1},
            {'uuid': vm_uuid, 'timestamp': 1002, 'cputime': int(0.45 * 1e9), 'vcpus': 1}
        ]
        result = analyzer.analyzeStats(test_id, stats)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0][vm_uuid]['trend'], 'stable')
        self.assertEqual(result[1][vm_uuid]['trend'], 'rising')

    def test_trend_falling(self):
        #Test that CPU utilization trend is marked as 'falling' when it drops > 10%.
        vm_factory = vm.VMFactory()
        vm_uuid = 'trend-falling-uuid'
        vm_info = {'uuid': vm_uuid, 'name': 'trend-vm2', 'cpu_util': 0.0, 'vcpu_count': 1}
        test_id = 1000
        vm_factory.addVM(test_id, vm_info)

        analyzer = analyze.VMStatsAnalyze(vm_factory)
        # 两个采样区间：40% → 20%
        stats = [
            {'uuid': vm_uuid, 'timestamp': 1000, 'cputime': 0, 'vcpus': 1},
            {'uuid': vm_uuid, 'timestamp': 1001, 'cputime': int(0.4 * 1e9), 'vcpus': 1},
            {'uuid': vm_uuid, 'timestamp': 1002, 'cputime': int(0.6 * 1e9), 'vcpus': 1}
        ]
        result = analyzer.analyzeStats(test_id, stats)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[1][vm_uuid]['trend'], 'falling')

    def test_analyze_skips_cputime_counter_reset(self):
        #VM 硬重启后 cputime 从 0 重新累计，同一 uuid 下会出现递减的采样对，
        #不能据此算出负数利用率。
        vm_factory = vm.VMFactory()
        vm_uuid = 'reboot-reset-uuid'
        vm_info = {'uuid': vm_uuid, 'name': 'reboot-vm', 'cpu_util': 0.0}
        test_id = 1001
        vm_factory.addVM(test_id, vm_info)
        analyzer = analyze.VMStatsAnalyze(vm_factory)

        stats = [
            {'uuid': vm_uuid, 'timestamp': 1000, 'cputime': 100 * 10 ** 9, 'vcpus': 1},
            {'uuid': vm_uuid, 'timestamp': 1060, 'cputime': 1 * 10 ** 9, 'vcpus': 1},
            {'uuid': vm_uuid, 'timestamp': 1120, 'cputime': 31 * 10 ** 9, 'vcpus': 1},
        ]
        result = analyzer.analyzeStats(test_id, stats)

        for entry in result:
            self.assertGreaterEqual(entry[vm_uuid]['Current_cpu_utilization'], 0.0)
        # 复位那一对（100e9 -> 1e9）被跳过，只剩 1e9 -> 31e9
        self.assertEqual(len(result), 1)
        self.assertAlmostEqual(result[0][vm_uuid]['Current_cpu_utilization'], 50.0, places=4)

    def test_analyze_continues_after_mismatched_uuid_pair(self):
        # 采样中混入一条 uuid 不一致的记录时，只跳过这一对采样，
        # 其余合法采样继续参与分析，不能中断整个流程。
        vm_factory = vm.VMFactory()
        vm_uuid = 'mixed-uuid-vm'
        test_id = 1002
        vm_factory.addVM(test_id, {'uuid': vm_uuid, 'name': 'mixed-vm', 'cpu_util': 0.0})
        analyzer = analyze.VMStatsAnalyze(vm_factory)

        stats = [
            {'uuid': vm_uuid, 'timestamp': 1000, 'cputime': 0, 'vcpus': 1},
            {'uuid': vm_uuid, 'timestamp': 1010, 'cputime': 2 * 10 ** 9, 'vcpus': 1},
            {'uuid': vm_uuid, 'timestamp': 1020, 'cputime': 5 * 10 ** 9, 'vcpus': 1},
            {'uuid': 'other-uuid', 'timestamp': 1030, 'cputime': 9 * 10 ** 9, 'vcpus': 1},
        ]
        with self.assertLogs(level='WARNING') as captured:
            result = analyzer.analyzeStats(test_id, stats)

        self.assertIn('mismatched UUID', '\n'.join(captured.output))
        # 只有最后一对 uuid 不一致被跳过，前两对仍然产出结果
        self.assertEqual(len(result), 2)
        self.assertAlmostEqual(result[0][vm_uuid]['Current_cpu_utilization'], 20.0, places=4)
        self.assertAlmostEqual(result[1][vm_uuid]['Current_cpu_utilization'], 30.0, places=4)
        self.assertEqual(result[1][vm_uuid]['TimeStamp'], 1020)
        self.assertAlmostEqual(vm_factory.getVMAnalyzers(test_id), 30.0, places=4)

if __name__ == "__main__":
        unittest.main()
