import hashlib


class DHT:

    def __init__(self):
        self.peers = {}

    # Generate peer ID
    def generate_peer_id(self, address):
        peer_id = hashlib.sha256(address.encode()).hexdigest()
        return peer_id[:12]

    # Register a peer
    def register_peer(self, address):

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

    # Get all peers
    def get_all_peers(self):
        return self.peers

    # Remove a peer
    def remove_peer(self, peer_id):

        if peer_id in self.peers:
            del self.peers[peer_id]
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