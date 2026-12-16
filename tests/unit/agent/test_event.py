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
import mock
from agent import event
from agent import vm
from utils import constants as const
try:
    import libvirt
except ImportError:
    pass

class FakeDomain(object):
    """Minimal libvirt domain stub for lifecycle callback tests."""

    def __init__(self, domain_id, uuid, name):
        self.__domain_id = domain_id
        self.__uuid = uuid
        self.__name = name

    def ID(self):
        return self.__domain_id

    def UUIDString(self):
        return self.__uuid

    def name(self):
        return self.__name


class TestDomEventCallback(unittest.TestCase):
    def setUp(self):
        self.factory = vm.VMFactory()
        self.factory.vms.clear()

    def tearDown(self):
        self.factory.vms.clear()

    def test_defined_event_registers_vm(self):
        dom = FakeDomain(9, 'uuid-defined', 'vm-defined')
        event.domEventCallback(None, dom, 0, 0, None)
        self.assertIn(9, self.factory.vms)
        self.assertEqual('uuid-defined', self.factory.vms[9]['uuid'])

    def test_crashed_event_removes_vm(self):
        self.factory.addVM(7, {'uuid': 'uuid-crashed', 'name': 'vm-crashed'})
        dom = FakeDomain(7, 'uuid-crashed', 'vm-crashed')
        event.domEventCallback(None, dom, 8, 0, None)
        self.assertNotIn(7, self.factory.vms)

    def test_undefined_event_with_invalid_id_removes_by_uuid(self):
        self.factory.addVM(4, {'uuid': 'uuid-gone', 'name': 'vm-gone'})
        # libvirt 对已销毁的域返回 ID -1，不能按 ID 删除
        dom = FakeDomain(-1, 'uuid-gone', 'vm-gone')
        event.domEventCallback(None, dom, 1, 0, None)
        self.assertNotIn(4, self.factory.vms)

    def test_string_event_name_is_accepted(self):
        self.factory.addVM(5, {'uuid': 'uuid-str', 'name': 'vm-str'})
        dom = FakeDomain(5, 'uuid-str', 'vm-str')
        event.domEventCallback(None, dom, const.VM_DOMAIN_EVENT_CRASHED, 0, None)
        self.assertNotIn(5, self.factory.vms)

    def test_inactive_defined_waits_for_started_event(self):
        inactive = FakeDomain(-1, 'uuid-start', 'vm-start')
        event.domEventCallback(None, inactive, 0, 0, None)
        self.assertEqual({}, self.factory.vms)

        running = FakeDomain(6, 'uuid-start', 'vm-start')
        event.domEventCallback(None, running, 2, 0, None)
        self.assertIn(6, self.factory.vms)
        self.assertEqual('uuid-start', self.factory.vms[6]['uuid'])

    def test_stopped_event_removes_vm(self):
        self.factory.addVM(6, {'uuid': 'uuid-stop', 'name': 'vm-stop'})
        dom = FakeDomain(6, 'uuid-stop', 'vm-stop')
        event.domEventCallback(None, dom, 5, 0, None)
        self.assertNotIn(6, self.factory.vms)

    def test_shutdown_event_removes_by_uuid_when_id_is_invalid(self):
        self.factory.addVM(6, {'uuid': 'uuid-shutdown', 'name': 'vm-shutdown'})
        dom = FakeDomain(-1, 'uuid-shutdown', 'vm-shutdown')
        event.domEventCallback(None, dom, 6, 0, None)
        self.assertNotIn(6, self.factory.vms)

    def test_id_reuse_replaces_stale_vm(self):
        self.factory.addVM(6, {'uuid': 'uuid-old', 'name': 'vm-old'})
        dom = FakeDomain(6, 'uuid-new', 'vm-new')
        event.domEventCallback(None, dom, 0, 0, None)
        self.assertEqual('uuid-new', self.factory.vms[6]['uuid'])
        self.assertEqual('vm-new', self.factory.vms[6]['name'])


class TestVMEventLoopNative(unittest.TestCase):
    def test_start(self):
        with mock.patch.object(
                libvirt, 'virEventRegisterDefaultImpl'
        ) as mock_register:
            ev = event.VMEventLoopNative("qemu:///system")
            ev.start()
            self.assertTrue(mock_register.called)

if __name__ == "__main__":
        unittest.main()
