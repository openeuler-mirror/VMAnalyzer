"""Threshold alerts should identify the sample that triggered them."""

import unittest
from unittest.mock import Mock, patch

from agent.analyze import VMStatsAnalyze
from utils import config


class TestAlertSampleTime(unittest.TestCase):
    def test_trailing_mismatched_sample(self):
        factory = Mock(vms={1: {'name': 'guest'}})
        factory.get_vm.return_value = factory.vms[1]
        samples = [
            dict(uuid=uuid, timestamp=timestamp, cputime=cpu, vcpus=1,
                 totalMemory=100, usedMemory=95)
            for uuid, timestamp, cpu in [
                ('guest', 100, 0), ('guest', 101, 950000000), ('other', 102, 0)
            ]
        ]
        for label, metric in [('cpuUsage', 'cpu_usage'), ('memoryUsage', 'memory_usage')]:
            with self.subTest(label=label), patch.dict(config.ALERT_THRESHOLDS, {metric: 90}):
                analyzer = VMStatsAnalyze(factory, label)
                _, alerts = analyzer.analyze_stats(1, samples)
                self.assertEqual([(a['metric'], a['value'], a['timestamp']) for a in alerts],
                                 [(metric, 95.0, 101)])
