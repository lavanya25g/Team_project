
import unittest
from datetime import datetime, timezone, timedelta

from scheduling.resource_scheduler import ResourceScheduler


class TestResourceScheduler(unittest.TestCase):

    def setUp(self):
        self.scheduler = ResourceScheduler()

    def create_report(
        self,
        node_id,
        cpu_usage,
        total_ram,
        available_ram,
        timestamp=None
    ):
        if timestamp is None:
            timestamp = datetime.now(timezone.utc).isoformat()

        return {
            "node_id": node_id,
            "cpu_usage": cpu_usage,
            "total_ram": total_ram,
            "used_ram": total_ram - available_ram,
            "available_ram": available_ram,
            "timestamp": timestamp
        }

    def test_update_resource_report(self):
        report = self.create_report("node_01", 30, 8192, 4096)

        result = self.scheduler.update_resource_report(report)

        self.assertTrue(result)
        self.assertIn("node_01", self.scheduler.peer_resources)

    def test_invalid_resource_report(self):
        report = self.create_report("node_01", 120, 8192, 4096)

        result = self.scheduler.update_resource_report(report)

        self.assertFalse(result)

    def test_select_best_peer(self):
        self.scheduler.update_resource_report(
            self.create_report("node_01", 70, 8192, 2048)
        )

        self.scheduler.update_resource_report(
            self.create_report("node_02", 20, 8192, 6144)
        )

        selected = self.scheduler.select_peer()

        self.assertEqual(selected, "node_02")

    def test_exclude_high_cpu_peer(self):
        self.scheduler.update_resource_report(
            self.create_report("node_01", 95, 8192, 6144)
        )

        selected = self.scheduler.select_peer()

        self.assertIsNone(selected)

    def test_exclude_low_ram_peer(self):
        self.scheduler.update_resource_report(
            self.create_report("node_01", 20, 8192, 128)
        )

        selected = self.scheduler.select_peer()

        self.assertIsNone(selected)

    def test_exclude_specific_peer(self):
        self.scheduler.update_resource_report(
            self.create_report("node_01", 20, 8192, 6144)
        )

        self.scheduler.update_resource_report(
            self.create_report("node_02", 40, 8192, 4096)
        )

        selected = self.scheduler.select_peer(
            exclude_node_ids=["node_01"]
        )

        self.assertEqual(selected, "node_02")

    def test_rank_peers(self):
        self.scheduler.update_resource_report(
            self.create_report("node_01", 60, 8192, 2048)
        )

        self.scheduler.update_resource_report(
            self.create_report("node_02", 20, 8192, 6144)
        )

        ranked = self.scheduler.rank_peers()

        self.assertEqual(ranked[0]["node_id"], "node_02")

    def test_reject_stale_report(self):
        old_time = (
            datetime.now(timezone.utc) - timedelta(seconds=60)
        ).isoformat()

        report = self.create_report(
            "node_01", 30, 8192, 4096, old_time
        )

        self.assertFalse(
            self.scheduler.update_resource_report(report)
        )

    def test_reject_future_report(self):
        future_time = (
            datetime.now(timezone.utc) + timedelta(seconds=60)
        ).isoformat()

        report = self.create_report(
            "node_01", 30, 8192, 4096, future_time
        )

        self.assertFalse(
            self.scheduler.update_resource_report(report)
        )

    def test_reject_out_of_order_report(self):
        newer_time = datetime.now(timezone.utc)
        older_time = newer_time - timedelta(seconds=5)

        newer_report = self.create_report(
            "node_01", 20, 8192, 6144,
            newer_time.isoformat()
        )

        older_report = self.create_report(
            "node_01", 80, 8192, 1024,
            older_time.isoformat()
        )

        self.assertTrue(
            self.scheduler.update_resource_report(newer_report)
        )

        self.assertFalse(
            self.scheduler.update_resource_report(older_report)
        )

        stored = self.scheduler.get_peer_resources()["node_01"]

        self.assertEqual(stored["cpu_usage"], 20)

    def test_reject_duplicate_timestamp(self):
        timestamp = datetime.now(timezone.utc).isoformat()

        first_report = self.create_report(
            "node_01", 20, 8192, 6144, timestamp
        )

        duplicate_report = self.create_report(
            "node_01", 70, 8192, 2048, timestamp
        )

        self.assertTrue(
            self.scheduler.update_resource_report(first_report)
        )

        self.assertFalse(
            self.scheduler.update_resource_report(duplicate_report)
        )


if __name__ == "__main__":
    unittest.main()
