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
try:
    import libvirt
except ImportError:
    pass
import logging
import threading
import abc
import six
from . import vm
from utils import constants as const

run = True


@six.add_metaclass(abc.ABCMeta)
class VMEventLoop(object):
    def __init__(self, uri):
        self.__uri = uri

    @abc.abstractmethod
    def start(self):
        pass


class VMEventLoopNative(VMEventLoop):

    @staticmethod
    def run_loop():
        while True:
            libvirt.virEventRunDefaultImpl()

    def start(self):
        libvirt.virEventRegisterDefaultImpl()
        thread = threading.Thread(target=self.run_loop, name="libvirtEventLoop")
        thread.setDaemon(True)
        thread.start()



def _domain_event_name(event):
    """把 libvirt 生命周期事件统一成常量里的字符串名。

    libvirt 的 domainEventRegister 回调传入的是 virDomainEventType 的整型值
    （0..8，顺序与 VM_DOMAIN_SUPPORTED_EVENTS 一致），而本模块的判断用的是
    字符串常量；这里统一转换一次，避免整型值与字符串比较恒为 False，或直接
    用字符串去索引元组抛 TypeError（回调里抛异常会让后续的增删逻辑全部跳过）。
    """
    try:
        return const.VM_DOMAIN_SUPPORTED_EVENTS[event]
    except (TypeError, IndexError):
        return str(event)


def _register_active_vm(vm_factory, vm_id, vm_uuid, vm_info):
    """Register a domain only when libvirt assigned a real domain ID.

    Inactive (only defined) domains return ID -1.  They must not occupy that
    synthetic key: otherwise a second inactive domain is silently discarded,
    and the domain never appears under its real ID when it starts.
    """
    if vm_id is None or vm_id < 0:
        return
    existing = vm_factory.vms.get(vm_id)
    if existing is not None:
        if existing.get('uuid') == vm_uuid:
            return
        # libvirt reuses IDs after a domain stops.  The old entry would block
        # addVM() and the new domain would silently never be collected.
        vm_factory.delVM(vm_id)
    vm_factory.addVM(vm_id, vm_info)


def _remove_vm(vm_factory, vm_id, vm_uuid):
    """Remove by the current ID when valid, otherwise fall back to UUID.

    A stopped/crashed/undefined domain may already report ID -1, while the
    registry still holds it under the old positive ID.
    """
    if vm_id in vm_factory.vms:
        vm_factory.delVM(vm_id)
        return
    for stale_id, stale_info in list(vm_factory.vms.items()):
        if stale_info.get('uuid') == vm_uuid:
            vm_factory.delVM(stale_id)
            return


def domEventCallback(conn, dom, event, detail, opaque):
    event_name = _domain_event_name(event)
    logging.debug("domEventCallback: Domain %s(%s) %s, UUID %s" %
                  (dom.name(), dom.ID(),
                   event_name,
                   dom.UUIDString()))
    vm_id = dom.ID()
    vm_uuid = dom.UUIDString()
    # FIXME, We need get analyzers info by libvirt api
    vm_info = {
        'uuid': vm_uuid,
        'name': dom.name(),
        'analyzers': 30
    }
    vm_factory = vm.VMFactory()
    if event_name in (const.VM_DOMAIN_EVENT_DEFINED,
                      const.VM_DOMAIN_EVENT_STARTED):
        _register_active_vm(vm_factory, vm_id, vm_uuid, vm_info)
    elif event_name in (const.VM_DOMAIN_EVENT_CRASHED,
                        const.VM_DOMAIN_EVENT_UNDEFINED,
                        const.VM_DOMAIN_EVENT_STOPPED,
                        const.VM_DOMAIN_EVENT_SHUTDOWN):
        _remove_vm(vm_factory, vm_id, vm_uuid)



def connCloseCallback(conn, reason, opaque):
    logging.debug("connCloseCallback: %s: %s" % (conn.getURI(),
                                                 const.CONNECTION_CLOSE_REASON_STRINGS[reason]))
    global run
    run = False