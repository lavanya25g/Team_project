import hashlib


class DHT:
    """
    In-memory peer registry for MeshWeaver.
    Maps peer IDs to network addresses and node IDs.
    """

    def __init__(self):
        self.peers = {}
        self.peer_nodes = {}

    def generate_peer_id(self, address):
        peer_id = hashlib.sha256(address.encode()).hexdigest()
        return peer_id[:12]

    def register_peer(self, address):
        if not isinstance(address, str) or not address.strip():
            return None

        if address in self.peers.values():
            print("Peer already registered!")
            return None

        peer_id = self.generate_peer_id(address)
        self.peers[peer_id] = address

        print("Peer registered:", peer_id)
        return peer_id

    def find_peer(self, peer_id):
        return self.peers.get(peer_id)

    def get_peer_id_by_address(self, address):
        for peer_id, peer_address in self.peers.items():
            if peer_address == address:
                return peer_id
        return None

    def associate_node(self, peer_id, node_id):
        if peer_id not in self.peers:
            return False

        if not isinstance(node_id, str) or not node_id.strip():
            return False

        self.peer_nodes[peer_id] = node_id
        return True

    def get_node_id(self, peer_id):
        return self.peer_nodes.get(peer_id)

    def get_all_peers(self):
        return self.peers.copy()

    def get_peer_details(self, peer_id):
        address = self.find_peer(peer_id)

        if address is None:
            return None

        return {
            "peer_id": peer_id,
            "address": address,
            "node_id": self.get_node_id(peer_id)
        }

    def get_all_peer_details(self):
        return [
            self.get_peer_details(peer_id)
            for peer_id in self.peers
        ]

    def remove_peer(self, peer_id):
        if peer_id in self.peers:
            del self.peers[peer_id]
            self.peer_nodes.pop(peer_id, None)
            print("Peer removed successfully!")
            return True

        print("Peer not found!")
        return False
