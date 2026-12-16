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
import unittest
from agent import collector
from agent import vm


class FakeDomain(object):
    def __init__(self, info_result=None, error=None):
        self._info_result = info_result
        self._error = error

    def info(self):
        if self._error is not None:
            raise self._error
        return self._info_result


class FakeConnection(object):
    def __init__(self, domains):
        self._domains = domains

    def lookupByUUIDString(self, uuid):
        return self._domains[uuid]


class FakeVMFactory(object):
    def __init__(self, vms, connection):
        self.vms = vms
        self.vc = connection


class FakeStorage(object):
    def __init__(self):
        self.saved = []

    def saveStatsInfo(self, stats):
        self.saved.append(stats)


class TestVMStatsCollectorInfoFailure(unittest.TestCase):
    def test_info_failure_does_not_skip_other_vms(self):
        vms = {
            0: {'uuid': 'uuid-bad', 'name': 'vm-bad'},
            1: {'uuid': 'uuid-good', 'name': 'vm-good'},
        }
        connection = FakeConnection({
            'uuid-bad': FakeDomain(error=RuntimeError('domain disappeared')),
            'uuid-good': FakeDomain(info_result=(1, 1024, 512, 4, 123456789)),
        })
        storage = FakeStorage()
        vm_collector = collector.VMStatsCollector(
            FakeVMFactory(vms, connection), storage)

        vm_collector.recordStats()

        self.assertEqual(len(storage.saved), 1)
        self.assertEqual(set(storage.saved[0].keys()), {1})
        saved = storage.saved[0][1]
        self.assertEqual(saved['uuid'], 'uuid-good')
        self.assertEqual(saved['vcpus'], 4)
        self.assertEqual(saved['cputime'], 123456789)


if __name__ == "__main__":
    unittest.main()
