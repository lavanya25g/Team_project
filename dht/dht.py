
import hashlib


class DHT:
    """
    In-memory peer registry for MeshWeaver.
    Maps peer IDs to network addresses and node IDs.
    """

    def __init__(self):
        self.peers = {}
        self.peer_nodes = {}

    # Generate peer ID
    def generate_peer_id(self, address):
        peer_id = hashlib.sha256(address.encode()).hexdigest()
        return peer_id[:12]

    # Register a peer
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

    # Find a peer
    def find_peer(self, peer_id):
        return self.peers.get(peer_id)

    # Find peer ID using address
    def get_peer_id_by_address(self, address):
        for peer_id, peer_address in self.peers.items():
            if peer_address == address:
                return peer_id

        return None

    # Associate node ID with peer
    def associate_node(self, peer_id, node_id):
        if peer_id not in self.peers:
            return False

        if not isinstance(node_id, str) or not node_id.strip():
            return False

        self.peer_nodes[peer_id] = node_id
        return True

    # Get node ID
    def get_node_id(self, peer_id):
        return self.peer_nodes.get(peer_id)

    # Get all peers
    def get_all_peers(self):
        return self.peers.copy()

    # Get details of one peer
    def get_peer_details(self, peer_id):
        address = self.find_peer(peer_id)

        if address is None:
            return None

        return {
            "peer_id": peer_id,
            "address": address,
            "node_id": self.get_node_id(peer_id)
        }

    # Get details of all peers
    def get_all_peer_details(self):
        return [
            self.get_peer_details(peer_id)
            for peer_id in self.peers
        ]

    # Remove a peer
    def remove_peer(self, peer_id):
        if peer_id in self.peers:
            del self.peers[peer_id]
            self.peer_nodes.pop(peer_id, None)

            print("Peer removed successfully!")
            return True

        print("Peer not found!")
        return False

    # Week 2: Peer Discovery
    def discover_peers(self, discovered_peers):
        new_peers = {}

        for peer_id, address in discovered_peers.items():
            if peer_id not in self.peers:
                self.peers[peer_id] = address
                new_peers[peer_id] = address

        print("New peers discovered:", new_peers)
        return new_peers

    # Week 2: Dynamic Peer Joining
    def join_peer(self, address):
        peer_id = self.register_peer(address)

        if peer_id is not None:
            print("New peer joined:", peer_id)
            return peer_id

        print("Peer could not join.")
        return None
