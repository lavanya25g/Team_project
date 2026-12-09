from dht.dht import DHT

# Create DHT network
network = DHT()

# Register existing peers
peer1 = network.register_peer("192.168.1.10")
peer2 = network.register_peer("192.168.1.11")

print("\nExisting peers:")
print(network.get_all_peers())

# Simulate receiving peer information from another node
discovered_peers = {
    "peer_3": "192.168.1.12",
    "peer_4": "192.168.1.13"
}

# Discover new peers
print("\nDiscovering peers:")
network.discover_peers(discovered_peers)

# Display updated peer list
print("\nUpdated peer list:")
print(network.get_all_peers())

# Search for a discovered peer
print("\nSearching for peer_3:")
print(network.find_peer("peer_3"))

# Try discovering the same peers again
print("\nTesting duplicate discovery:")
network.discover_peers(discovered_peers)

# Display final peer list
print("\nFinal peer list:")
print(network.get_all_peers())