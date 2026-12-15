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
import sys
import unittest
from unittest import mock

from agent import event
from agent import main as agent_main


class FakeVC(object):
    """Minimal libvirt connection double that records callback registration."""

    def __init__(self):
        self.registered = []
        self.deregistered = []
        self.closed = 0

    def getURI(self):
        return "qemu:///system"

    def close(self):
        self.closed += 1

    def registerCloseCallback(self, callback, opaque):
        self.close_callback = callback

    def unregisterCloseCallback(self):
        pass

    def domainEventRegister(self, callback, opaque):
        self.registered.append(callback)

    def domainEventDeregister(self, callback):
        self.deregistered.append(callback)

    def setKeepAlive(self, interval, count):
        pass


class FakeEventLoop(object):
    """Event loop double without a ``domain_event_callback`` attribute."""

    def __init__(self, uri):
        self.uri = uri

    def start(self):
        pass


class FakeVMFactory(object):
    def __init__(self, vc):
        self.vc = vc
        self.vms = {}


class FakeTimer(object):
    instances = []

    def __init__(self, interval, function, *args, **kwargs):
        self.stopped = False
        FakeTimer.instances.append(self)

    def stop(self):
        self.stopped = True


class MainShutdownTest(unittest.TestCase):
    def test_timeout_exit_deregisters_registered_domain_callback(self):
        vc = FakeVC()
        factory = FakeVMFactory(vc)
        FakeTimer.instances = []
        argv = ["vm-analyzer-agent", "--timeout=0"]
        with mock.patch.object(agent_main.event, "VMEventLoopNative", FakeEventLoop), \
                mock.patch.object(agent_main.vm, "VMFactory", lambda uri="qemu:///system": factory), \
                mock.patch.object(agent_main.vm, "scanActiveVMs", lambda: None), \
                mock.patch.object(agent_main.storage, "VMStatsRedisStorage", lambda f: mock.Mock()), \
                mock.patch.object(agent_main.collector, "VMStatsCollector", lambda f, s: mock.Mock()), \
                mock.patch.object(agent_main.analyze, "VMStatsAnalyze", lambda f: mock.Mock()), \
                mock.patch.object(agent_main.view, "VMAnalyzersConsoleView", lambda: mock.Mock()), \
                mock.patch.object(agent_main.reporter, "VMAnalyzersReporter", lambda *a: mock.Mock()), \
                mock.patch.object(agent_main.timer, "RepeatedTimer", FakeTimer), \
                mock.patch.object(sys, "argv", argv):
            agent_main.main()

        # 关闭时必须用注册时的同一个回调注销，否则 libvirt 侧回调和注销所用对象不一致。
        self.assertEqual(vc.deregistered, vc.registered)
        self.assertEqual(vc.deregistered, [event.domEventCallback])
        # 退出路径必须真正停掉两个周期任务，否则非 daemon 线程让进程无法退出。
        self.assertEqual(len(FakeTimer.instances), 2)
        self.assertTrue(all(timer.stopped for timer in FakeTimer.instances))

    def test_invalid_interval_is_rejected(self):
        for value in ("0", "-1", "abc"):
            with self.subTest(interval=value):
                vc = FakeVC()
                factory = FakeVMFactory(vc)
                FakeTimer.instances = []
                argv = ["vm-analyzer-agent", "--interval=" + value, "--timeout=0"]
                with mock.patch.object(agent_main.event, "VMEventLoopNative", FakeEventLoop), \
                        mock.patch.object(agent_main.vm, "VMFactory", lambda uri="qemu:///system": factory), \
                        mock.patch.object(agent_main.vm, "scanActiveVMs", lambda: None), \
                        mock.patch.object(agent_main.storage, "VMStatsRedisStorage", lambda f: mock.Mock()), \
                        mock.patch.object(agent_main.collector, "VMStatsCollector", lambda f, s: mock.Mock()), \
                        mock.patch.object(agent_main.analyze, "VMStatsAnalyze", lambda f: mock.Mock()), \
                        mock.patch.object(agent_main.view, "VMAnalyzersConsoleView", lambda: mock.Mock()), \
                        mock.patch.object(agent_main.reporter, "VMAnalyzersReporter", lambda *a: mock.Mock()), \
                        mock.patch.object(agent_main.timer, "RepeatedTimer", FakeTimer), \
                        mock.patch.object(sys, "argv", argv):
                    with self.assertRaises(SystemExit) as cm:
                        agent_main.main()
                self.assertEqual(cm.exception.code, 2)
                self.assertEqual(FakeTimer.instances, [])


if __name__ == "__main__":
    unittest.main()
