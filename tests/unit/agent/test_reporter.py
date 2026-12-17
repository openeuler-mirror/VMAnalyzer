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
import mock
from agent import reporter
from agent import vm


class TestVMAnalyzersReporter(unittest.TestCase):
    def setUp(self):
        self.test_vm = {
            'uuid': '6717da86-fc51-474d-92fe-a76380c27c62',
            'name': 'instance-000003f9'
        }
        self.test_id = 168

    def test_startReport(self):
        vm_factory = vm.VMFactory()
        # VMFactory 是单例，先清掉其它用例遗留的 VM，保证断言可预期
        vm_factory.vms.clear()
        vm_factory.addVM(self.test_id, self.test_vm)

        # Create mock dependencies in a more compact and readable way
        vm_storage = mock.MagicMock()
        vm_storage.getStatsInfo.return_value = [self.test_vm, self.test_vm]
        vm_analyzer = mock.MagicMock()
        vm_viewer = mock.MagicMock()

        vm_reporter = reporter.VMAnalyzersReporter(vm_factory, vm_storage, vm_viewer, vm_analyzer)
        vm_reporter.startReport()

        # Assert that all key methods were called during reporting
        vm_storage.getStatsInfo.assert_called_once()
        vm_analyzer.analyzeStats.assert_called_once()
        vm_viewer.output.assert_called_once()

    def test_startReport_skips_view_when_analyzer_result_empty(self):
        vm_factory = vm.VMFactory()
        vm_factory.vms.clear()
        vm_factory.addVM(self.test_id, self.test_vm)
        vm_storage = mock.MagicMock()
        vm_storage.getStatsInfo.return_value = [self.test_vm, self.test_vm]
        vm_analyzer = mock.MagicMock()
        vm_analyzer.analyzeStats.return_value = []
        vm_viewer = mock.MagicMock()

        reporter.VMAnalyzersReporter(
            vm_factory, vm_storage, vm_viewer, vm_analyzer).startReport()

        vm_analyzer.analyzeStats.assert_called_once()
        vm_viewer.output.assert_not_called()

    def test_startReport_continues_after_missing_analyzers(self):
        vm_factory = vm.VMFactory()
        vm_factory.vms.clear()
        vm_factory.addVM(self.test_id, self.test_vm)
        vm_factory.addVM(self.test_id + 1, dict(self.test_vm, uuid='second-uuid',
                                                name='instance-000003fa'))
        vm_storage = mock.MagicMock()
        vm_storage.getStatsInfo.return_value = [self.test_vm, self.test_vm]
        expected = [{self.test_vm['uuid']: {'name': self.test_vm['name']}}]
        vm_analyzer = mock.MagicMock()
        vm_analyzer.analyzeStats.side_effect = [None, expected]
        vm_viewer = mock.MagicMock()

        reporter.VMAnalyzersReporter(
            vm_factory, vm_storage, vm_viewer, vm_analyzer).startReport()

        # 第一个 VM 分析结果为 None 被跳过，第二个 VM 仍然正常输出
        self.assertEqual(2, vm_analyzer.analyzeStats.call_count)
        vm_viewer.output.assert_called_once_with(expected)

    def test_startReport_skips_vm_with_insufficient_stats(self):
        vm_factory = vm.VMFactory()
        vm_factory.vms.clear()
        vm_factory.addVM(self.test_id, self.test_vm)
        vm_storage = mock.MagicMock()
        vm_storage.getStatsInfo.return_value = [self.test_vm]
        vm_analyzer = mock.MagicMock()
        vm_viewer = mock.MagicMock()

        reporter.VMAnalyzersReporter(
            vm_factory, vm_storage, vm_viewer, vm_analyzer).startReport()

        vm_analyzer.analyzeStats.assert_not_called()
        vm_viewer.output.assert_not_called()


if __name__ == "__main__":
    unittest.main()