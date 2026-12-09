from dht.dht import DHT

network = DHT()

# Register existing peers
network.register_peer("192.168.1.10")
network.register_peer("192.168.1.11")

print("\nExisting peers:")
print(network.get_all_peers())

# Join a new peer
print("\nJoining a new peer:")
network.join_peer("192.168.1.12")

# Display updated peer list
print("\nUpdated peer list:")
print(network.get_all_peers())

# Try joining the same peer again
print("\nTrying to join the same peer again:")
network.join_peer("192.168.1.12")

# Final peer count
print("\nTotal peers:", len(network.get_all_peers()))