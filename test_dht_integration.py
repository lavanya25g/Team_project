

import unittest
from datetime import datetime, timezone

from dht.dht import DHT
from scheduling.resource_scheduler import ResourceScheduler


class TestDHTIntegration(unittest.TestCase):

    def setUp(self):
        self.dht = DHT()
        self.scheduler = ResourceScheduler()

    def create_report(self, node_id, cpu, total_ram, available_ram):
        return {
            "node_id": node_id,
            "cpu_usage": cpu,
            "total_ram": total_ram,
            "used_ram": total_ram - available_ram,
            "available_ram": available_ram,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    def test_peer_registration_and_node_association(self):
        address = "127.0.0.1:5001"

        peer_id = self.dht.register_peer(address)

        self.assertIsNotNone(peer_id)
        self.assertTrue(
            self.dht.associate_node(peer_id, "node_01")
        )
        self.assertEqual(self.dht.find_peer(peer_id), address)
        self.assertEqual(self.dht.get_node_id(peer_id), "node_01")

    def test_duplicate_peer_registration(self):
        address = "127.0.0.1:5001"

        first_id = self.dht.register_peer(address)
        second_id = self.dht.register_peer(address)

        self.assertIsNotNone(first_id)
        self.assertIsNone(second_id)
        self.assertEqual(len(self.dht.get_all_peers()), 1)

    def test_peer_lookup(self):
        address = "127.0.0.1:5001"

        peer_id = self.dht.register_peer(address)
        self.dht.associate_node(peer_id, "node_01")

        details = self.dht.get_peer_details(peer_id)

        self.assertEqual(details["node_id"], "node_01")
        self.assertEqual(details["address"], address)

    def test_remove_peer(self):
        peer_id = self.dht.register_peer("127.0.0.1:5001")
        self.dht.associate_node(peer_id, "node_01")

        self.assertTrue(self.dht.remove_peer(peer_id))
        self.assertIsNone(self.dht.find_peer(peer_id))
        self.assertIsNone(self.dht.get_node_id(peer_id))

    def test_resource_scheduler_with_registered_peers(self):
        peer_1 = self.dht.register_peer("127.0.0.1:5001")
        peer_2 = self.dht.register_peer("127.0.0.1:5002")

        self.dht.associate_node(peer_1, "node_01")
        self.dht.associate_node(peer_2, "node_02")

        report_1 = self.create_report("node_01", 20, 8192, 6144)
        report_2 = self.create_report("node_02", 55, 8192, 4096)

        self.assertTrue(
            self.scheduler.update_resource_report(report_1)
        )
        self.assertTrue(
            self.scheduler.update_resource_report(report_2)
        )

        ranked_peers = self.scheduler.rank_peers()

        self.assertEqual(ranked_peers[0]["node_id"], "node_01")
        self.assertEqual(self.scheduler.select_peer(), "node_01")

    def test_unregistered_peer_has_no_dht_identity(self):
        self.assertIsNone(
            self.dht.get_peer_id_by_address("127.0.0.1:5009")
        )

    def test_get_all_peer_details_when_empty(self):
        details = self.dht.get_all_peer_details()

        self.assertEqual(details, [])

    def test_get_all_peer_details(self):
        peer_1 = self.dht.register_peer("127.0.0.1:5001")
        peer_2 = self.dht.register_peer("127.0.0.1:5002")

        self.dht.associate_node(peer_1, "node_01")
        self.dht.associate_node(peer_2, "node_02")

        details = self.dht.get_all_peer_details()

        self.assertEqual(len(details), 2)

        node_ids = [peer["node_id"] for peer in details]

        self.assertIn("node_01", node_ids)
        self.assertIn("node_02", node_ids)


if __name__ == "__main__":
    unittest.main()
