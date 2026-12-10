
import unittest

from dht.dht import DHT


class TestDHTRouting(unittest.TestCase):

    def setUp(self):
        self.dht = DHT(local_id="000000000000")

    def test_xor_distance(self):
        peer_id = "000000000010"

        distance = self.dht.calculate_distance(peer_id)

        self.assertEqual(distance, int(peer_id, 16))

    def test_bucket_index(self):
        peer_id = "000000000010"

        bucket_index = self.dht.get_bucket_index(peer_id)

        self.assertEqual(bucket_index, 4)

    def test_routing_bucket_capacity(self):
        peer_ids = [
            f"{0x100000000000 + i:012x}"
            for i in range(21)
        ]

        bucket_indexes = [
            self.dht.get_bucket_index(peer_id)
            for peer_id in peer_ids
        ]

        self.assertEqual(len(set(bucket_indexes)), 1)

        for peer_id in peer_ids:
            self.dht.add_to_routing_table(peer_id)

        bucket = self.dht.routing_table[bucket_indexes[0]]

        self.assertEqual(len(bucket), 20)
        self.assertNotIn(peer_ids[0], bucket)
        self.assertIn(peer_ids[-1], bucket)

    def test_existing_peer_is_refreshed(self):
        peer_id_1 = "000000000010"
        peer_id_2 = "000000000011"

        self.dht.add_to_routing_table(peer_id_1)
        self.dht.add_to_routing_table(peer_id_2)

        self.dht.add_to_routing_table(peer_id_1)

        bucket_index = self.dht.get_bucket_index(peer_id_1)
        bucket = self.dht.routing_table[bucket_index]

        self.assertEqual(bucket[-1], peer_id_1)

    def test_peer_removal_from_routing_table(self):
        peer_id = self.dht.register_peer("192.168.1.10")

        self.assertIn(peer_id, self.dht.get_routing_peers())

        self.dht.remove_peer(peer_id)

        self.assertNotIn(peer_id, self.dht.get_routing_peers())

    def test_closest_peer_lookup_uses_routing_table(self):
        peer_ids = [
            self.dht.register_peer("192.168.1.10"),
            self.dht.register_peer("192.168.1.11"),
            self.dht.register_peer("192.168.1.12"),
        ]

        excluded_peer = peer_ids[1]

        self.dht.remove_from_routing_table(excluded_peer)

        target_id = "000000000000"

        expected = sorted(
            [peer_ids[0], peer_ids[2]],
            key=lambda peer_id: (
                int(peer_id, 16) ^ int(target_id, 16)
            )
        )

        result = self.dht.find_closest_peers(target_id, count=3)

        self.assertEqual(result, expected)
        self.assertNotIn(excluded_peer, result)

    def test_closest_peer_lookup_respects_count(self):
        self.dht.register_peer("192.168.1.10")
        self.dht.register_peer("192.168.1.11")
        self.dht.register_peer("192.168.1.12")

        result = self.dht.find_closest_peers(
            "000000000000",
            count=2
        )

        self.assertEqual(len(result), 2)

    def test_invalid_lookup_inputs(self):
        self.assertEqual(
            self.dht.find_closest_peers("invalid"),
            []
        )

        self.assertEqual(
            self.dht.find_closest_peers("000000000000", count=0),
            []
        )

        self.assertEqual(
            self.dht.find_closest_peers("000000000000", count=True),
            []
        )


if __name__ == "__main__":
    unittest.main()
