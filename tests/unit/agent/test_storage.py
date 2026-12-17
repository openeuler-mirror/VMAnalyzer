#!/usr/bin/env python
# -*- coding: utf-8 -*-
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

import unittest
import random
import copy
import mock
from agent import storage
from agent import vm


class TestVMStatsRedisStorage(unittest.TestCase):
    def setUp(self):
        self.test_vm = {
            'uuid': '6717da86-fc51-474d-92fe-a76380c27c62',
            'name': 'instance-000003f9',
            'cpu_util': 0.2
        }
        self.test_id = 168
        vm_factory = vm.VMFactory()
        vm_factory.addVM(self.test_id, self.test_vm)
        self.vm_factory = vm_factory
        self.base_stats = {
            'uuid': self.test_vm['uuid'],
            'name': self.test_vm['name'],
            'vcpus': 4,
            'cputime': 11709109249836,
            'timestamp': 1599971572
        }
        test_stats = copy.deepcopy(self.base_stats)
        self.start_time = test_stats['timestamp']
        # Generate simulated VM stats in 60 seconds
        self.stats_list = []
        self.test_time = 60
        for i in range(self.test_time):
            test_stats['cputime'] = test_stats['cputime'] + random.randint(1, 50)
            test_stats['timestamp'] = test_stats['timestamp'] + 1
            self.stats_list.append(copy.deepcopy(test_stats))
        self.end_time = test_stats['timestamp']

    def test_saveStatsInfo(self):
        vm_storage = storage.VMStatsRedisStorage(self.vm_factory)
        for stats in self.stats_list:
            vm_storage.saveStatsInfo({self.test_id: stats})
        self.assertEqual(vm_storage.sr.zcount(self.test_vm['uuid'], self.start_time, self.end_time), self.test_time)
        vm_storage.sr.zremrangebyscore(self.test_vm['uuid'], self.start_time, self.end_time)

    def test_getStatsInfo(self):
        vm_storage = storage.VMStatsRedisStorage(self.vm_factory)
        for vm_stats in self.stats_list:
            vm_storage.saveStatsInfo({self.test_id: vm_stats})
        vm_stats = vm_storage.getStatsInfo(self.test_id, self.start_time, self.end_time)
        self.assertEqual(len(vm_stats), self.test_time)
        # Use zip to iterates over expected and actuall stats in parallel —  avoids manual indexing.
        for expected, actual in zip(self.stats_list, vm_stats):
            self.assertDictEqual(actual, expected)
        vm_storage.sr.zremrangebyscore(self.test_vm['uuid'], self.start_time, self.end_time)

    def test_getStatsInfo_returns_empty_list_for_unknown_vm(self):
        vm_storage = storage.VMStatsRedisStorage(self.vm_factory)
        vm_stats = vm_storage.getStatsInfo(self.test_id + 1, self.start_time, self.end_time)
        self.assertIsInstance(vm_stats, list)
        self.assertEqual([], vm_stats)

    def test_getStatsInfo_unknown_vm_keeps_list_contract(self):
        # 未知 VM 必须返回 list 且直接短路，避免调用方按序列使用时出现类型错配
        vm_storage = storage.VMStatsRedisStorage(self.vm_factory)
        unknown_id = self.test_id + 12345
        self.assertNotIn(unknown_id, self.vm_factory.vms)
        sr = mock.MagicMock()
        with mock.patch.object(vm_storage, '_VMStatsRedisStorage__sr', sr):
            vm_stats = vm_storage.getStatsInfo(unknown_id, self.start_time, self.end_time)

        self.assertIs(list, type(vm_stats))
        self.assertEqual(0, len(vm_stats))
        self.assertEqual([], [entry for entry in vm_stats])
        # 未知 VM 在查询 redis 之前就返回
        sr.zrangebyscore.assert_not_called()

    def test_saveStatsInfo_logs_exception_object(self):
        # 异常处理只记录 err 本身，不能访问 Python 3 异常上不存在的 err.message
        vm_storage = storage.VMStatsRedisStorage(self.vm_factory)
        pipe = mock.MagicMock()
        pipe.zadd.side_effect = RuntimeError('save failed')
        sr = mock.MagicMock()
        sr.pipeline.return_value = pipe
        with mock.patch.object(vm_storage, '_VMStatsRedisStorage__sr', sr):
            with self.assertLogs(level='WARNING') as captured:
                vm_storage.saveStatsInfo({self.test_id: self.stats_list[0]})
        self.assertIn('save failed', '\n'.join(captured.output))

    def test_getStatsInfo_logs_exception_object(self):
        vm_storage = storage.VMStatsRedisStorage(self.vm_factory)
        sr = mock.MagicMock()
        sr.zrangebyscore.side_effect = RuntimeError('stats fetch failed')
        with mock.patch.object(vm_storage, '_VMStatsRedisStorage__sr', sr):
            with self.assertLogs(level='WARNING') as captured:
                vm_stats = vm_storage.getStatsInfo(self.test_id, self.start_time, self.end_time)
        self.assertEqual([], vm_stats)
        self.assertIn('stats fetch failed', '\n'.join(captured.output))

    def test_saveStatsInfo_skips_sample_without_name(self):
        # 缺少 name 的样例只跳过该条并记录警告，日志本身不能再抛 KeyError
        vm_storage = storage.VMStatsRedisStorage(self.vm_factory)
        sr = mock.MagicMock()
        malformed_id = self.test_id + 1
        with mock.patch.object(vm_storage, '_VMStatsRedisStorage__sr', sr):
            with self.assertLogs(level='WARNING') as captured:
                vm_storage.saveStatsInfo({
                    malformed_id: {'uuid': self.test_vm['uuid'], 'vcpus': 2,
                                   'cputime': 1, 'timestamp': 1},
                    self.test_id: self.stats_list[0],
                })
        self.assertIn(str(malformed_id), '\n'.join(captured.output))
        # 合法样例仍然写入
        self.assertEqual(1, sr.pipeline.return_value.zadd.call_count)

    def test_saveStatsInfo_skips_non_dict_sample(self):
        vm_storage = storage.VMStatsRedisStorage(self.vm_factory)
        sr = mock.MagicMock()
        malformed_id = self.test_id + 2
        with mock.patch.object(vm_storage, '_VMStatsRedisStorage__sr', sr):
            with self.assertLogs(level='WARNING') as captured:
                vm_storage.saveStatsInfo({
                    malformed_id: None,
                    self.test_id: self.stats_list[0],
                })
        self.assertIn(str(malformed_id), '\n'.join(captured.output))
        self.assertEqual(1, sr.pipeline.return_value.zadd.call_count)


if __name__ == "__main__":
    unittest.main()