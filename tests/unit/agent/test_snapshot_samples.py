"""Check that report snapshots describe the sample at the displayed time."""

import unittest
from unittest.mock import Mock

from agent.analyze import VMStatsAnalyze


class TestSnapshotSamples(unittest.TestCase):
    def check_snapshots(self, label, snapshots):
        """Compare every output field with its source observation."""
        factory = Mock(vms={1: {'name': 'guest'}})
        factory.get_vm.return_value = factory.vms[1]
        samples = [
            dict(snapshot, uuid='guest-uuid', timestamp=100 + i)
            for i, snapshot in enumerate(snapshots)
        ]
        analyzer = VMStatsAnalyze(factory, label)
        rows, alerts = analyzer.analyze_stats(1, samples)
        expected = [
            {'guest': dict(snapshot, TimeStamp=100 + i)}
            for i, snapshot in enumerate(snapshots[1:], start=1)
        ]
        self.assertEqual(rows, expected)
        self.assertEqual(alerts, [])

    def test_process_rankings(self):
        self.check_snapshots('processInfo', [
            {'cpu_top5': [{'pid': pid}], 'mem_top5': [{'pid': pid + 10}]}
            for pid in (1, 2, 3)
        ])

    def test_vm_state_changes(self):
        self.check_snapshots('log_vm', [
            {'current_state': state, 'latest_event': event, 'state_log': 'state_line:' + event}
            for state, event in (
                (1, 'BOOT'), (3, 'stop'), (1, 'RESUME')
            )
        ])
