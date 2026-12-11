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
import time
import unittest

from utils import timer


class RepeatedTimerShutdownTest(unittest.TestCase):
    def test_stop_is_final_when_callback_already_fired(self):
        """stop() must win over a Timer callback that has already started."""
        calls = []
        repeated = timer.RepeatedTimer(600, lambda: calls.append(1))
        repeated.stop()
        # Same code path the already-fired threading.Timer thread executes.
        repeated._run()
        try:
            self.assertFalse(repeated.is_running)
            self.assertTrue(repeated._timer is None or repeated._timer.finished.is_set())
            self.assertEqual(calls, [])
        finally:
            if repeated._timer:
                repeated._timer.cancel()

    def test_start_after_stop_does_not_resurrect(self):
        repeated = timer.RepeatedTimer(600, lambda: None)
        repeated.stop()
        repeated.start()
        try:
            self.assertFalse(repeated.is_running)
            self.assertTrue(repeated._timer is None or repeated._timer.finished.is_set())
        finally:
            if repeated._timer:
                repeated._timer.cancel()

    def test_periodic_firing_still_works(self):
        ticks = []
        repeated = timer.RepeatedTimer(0.05, lambda: ticks.append(time.time()))
        try:
            time.sleep(0.32)
            self.assertGreaterEqual(len(ticks), 3)
        finally:
            repeated.stop()


if __name__ == "__main__":
    unittest.main()
