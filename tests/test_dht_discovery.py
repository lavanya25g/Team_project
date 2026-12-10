import unittest

from dht.dht import DHT


class TestDHTDiscovery(unittest.TestCase):

    def setUp(self):
        self.dht = DHT(local_id="000000000000")

    def test_discover_new_peers(self):
        discovered = {
            "000000000001": "127.0.0.1:5001",
            "000000000002": "127.0.0.1:5002"
        }

        result = self.dht.discover_peers(discovered)

        self.assertEqual(result, discovered)
        self.assertEqual(len(self.dht.get_all_peers()), 2)

    def test_duplicate_discovery(self):
        peer = {"000000000001": "127.0.0.1:5001"}

        self.dht.discover_peers(peer)
        result = self.dht.discover_peers(peer)

        self.assertEqual(result, {})
        self.assertEqual(len(self.dht.get_all_peers()), 1)

    def test_duplicate_address(self):
        self.dht.register_peer("127.0.0.1:5001")

        discovered = {
            "000000000002": "127.0.0.1:5001"
        }

        result = self.dht.discover_peers(discovered)

        self.assertEqual(result, {})
        self.assertEqual(len(self.dht.get_all_peers()), 1)

    def test_invalid_discovery_input(self):
        self.assertEqual(self.dht.discover_peers(None), {})
        self.assertEqual(self.dht.discover_peers([]), {})

    def test_invalid_peer_entries(self):
        discovered = {
            "": "127.0.0.1:5001",
            "000000000001": "",
            None: "127.0.0.1:5002",
            "000000000003": None
        }

        result = self.dht.discover_peers(discovered)

        self.assertEqual(result, {})
        self.assertEqual(len(self.dht.get_all_peers()), 0)

    def test_discovered_peer_added_to_routing_table(self):
        peer_id = "000000000001"

        self.dht.discover_peers({
            peer_id: "127.0.0.1:5001"
        })

        self.assertIn(peer_id, self.dht.get_routing_peers())

    def test_discovered_peer_can_be_removed(self):
        peer_id = "000000000001"

        self.dht.discover_peers({
            peer_id: "127.0.0.1:5001"
        })

        self.assertTrue(self.dht.remove_peer(peer_id))
        self.assertIsNone(self.dht.find_peer(peer_id))
        self.assertNotIn(peer_id, self.dht.get_routing_peers())


if __name__ == "__main__":
    unittest.main()