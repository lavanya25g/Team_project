
import hashlib


class DHT:
    """
    In-memory peer registry for MeshWeaver.

    Features:
    - SHA-256 peer ID generation
    - Fast peer and address lookup
    - Peer registration and discovery
    - XOR-distance routing buckets
    - Limited routing bucket capacity
    - Closest-peer lookup using routing-table entries
    """

    BUCKET_SIZE = 20

    def __init__(self, local_id=None):
        self.peers = {}
        self.peer_nodes = {}
        self.address_index = {}
        self.local_id = local_id
        self.routing_table = {}

    # Generate peer ID
    def generate_peer_id(self, address):
        peer_id = hashlib.sha256(address.encode()).hexdigest()
        return peer_id[:12]

    # Calculate XOR distance
    def calculate_distance(self, peer_id):
        if self.local_id is None:
            return None

        try:
            return int(self.local_id, 16) ^ int(peer_id, 16)
        except (ValueError, TypeError):
            return None

    # Find routing bucket
    def get_bucket_index(self, peer_id):
        distance = self.calculate_distance(peer_id)

        if distance is None or distance == 0:
            return None

        return distance.bit_length() - 1

    # Add peer to routing table
    def add_to_routing_table(self, peer_id):
        bucket_index = self.get_bucket_index(peer_id)

        if bucket_index is None:
            return False

        bucket = self.routing_table.setdefault(bucket_index, [])

        # Refresh an existing peer's position
        if peer_id in bucket:
            bucket.remove(peer_id)
            bucket.append(peer_id)
            return True

        # Keep the bucket within its capacity
        if len(bucket) >= self.BUCKET_SIZE:
            bucket.pop(0)

        bucket.append(peer_id)
        return True

    # Remove peer from routing table
    def remove_from_routing_table(self, peer_id):
        for bucket_index in list(self.routing_table):
            bucket = self.routing_table[bucket_index]

            if peer_id in bucket:
                bucket.remove(peer_id)

            if not bucket:
                del self.routing_table[bucket_index]

    # Register a peer
    def register_peer(self, address):
        if not isinstance(address, str) or not address.strip():
            return None

        if address in self.address_index:
            print("Peer already registered!")
            return None

        peer_id = self.generate_peer_id(address)

        self.peers[peer_id] = address
        self.address_index[address] = peer_id

        self.add_to_routing_table(peer_id)

        print("Peer registered:", peer_id)
        return peer_id

    # Find a peer using peer ID
    def find_peer(self, peer_id):
        return self.peers.get(peer_id)

    # Find peer ID using address
    def get_peer_id_by_address(self, address):
        return self.address_index.get(address)

    # Update a peer's address
    def update_peer_address(self, peer_id, new_address):
        if peer_id not in self.peers:
            return False

        if not isinstance(new_address, str) or not new_address.strip():
            return False

        existing_peer = self.address_index.get(new_address)

        if existing_peer is not None and existing_peer != peer_id:
            return False

        old_address = self.peers[peer_id]

        if self.address_index.get(old_address) == peer_id:
            del self.address_index[old_address]

        self.peers[peer_id] = new_address
        self.address_index[new_address] = peer_id

        return True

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

    # Get valid peer IDs from routing table
    def get_routing_peers(self):
        routing_peers = []

        for bucket in self.routing_table.values():
            for peer_id in bucket:
                if peer_id in self.peers and peer_id not in routing_peers:
                    routing_peers.append(peer_id)

        return routing_peers

    # Find closest peers using XOR distance
    def find_closest_peers(self, target_id, count=3):
        if not isinstance(target_id, str):
            return []

        if not isinstance(count, int) or isinstance(count, bool) or count <= 0:
            return []

        try:
            target_value = int(target_id, 16)
        except ValueError:
            return []

        # Use routing-table entries when a local ID is configured.
        # Preserve compatibility with DHT instances without a local ID.
        if self.local_id is not None:
            candidates = self.get_routing_peers()
        else:
            candidates = list(self.peers.keys())

        valid_candidates = []

        for peer_id in candidates:
            try:
                int(peer_id, 16)
                valid_candidates.append(peer_id)
            except (ValueError, TypeError):
                continue

        sorted_peers = sorted(
            valid_candidates,
            key=lambda peer_id: int(peer_id, 16) ^ target_value
        )

        return sorted_peers[:count]

    # Remove a peer
    def remove_peer(self, peer_id):
        if peer_id in self.peers:
            address = self.peers.pop(peer_id)

            if self.address_index.get(address) == peer_id:
                del self.address_index[address]

            self.peer_nodes.pop(peer_id, None)
            self.remove_from_routing_table(peer_id)

            print("Peer removed successfully!")
            return True

        print("Peer not found!")
        return False

    # Peer Discovery
    def discover_peers(self, discovered_peers):
        new_peers = {}

        if not isinstance(discovered_peers, dict):
            return new_peers

        for peer_id, address in discovered_peers.items():
            if (
                not isinstance(peer_id, str)
                or not peer_id.strip()
                or not isinstance(address, str)
                or not address.strip()
            ):
                continue

            if peer_id in self.peers:
                continue

            if address in self.address_index:
                continue

            self.peers[peer_id] = address
            self.address_index[address] = peer_id

            self.add_to_routing_table(peer_id)

            new_peers[peer_id] = address

        print("New peers discovered:", new_peers)
        return new_peers

    # Dynamic Peer Joining
    def join_peer(self, address):
        peer_id = self.register_peer(address)

        if peer_id is not None:
            print("New peer joined:", peer_id)
            return peer_id

        print("Peer could not join.")
        return None
