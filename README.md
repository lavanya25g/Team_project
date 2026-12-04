# MeshWeaver – P2P Async Task Broker

MeshWeaver is a Peer-to-Peer (P2P) asynchronous task broker designed to allow multiple computers (nodes) to communicate and eventually distribute tasks based on available system resources.

## Features Implemented

### 1. UDP Networking
- Asynchronous UDP server and client using Python's `asyncio`.
- JSON-based message encoding and decoding.
- Unique message IDs for message identification.
- Configurable server and client communication.

### 2. CPU and RAM Monitoring
- Monitors CPU utilization using `psutil`.
- Collects total, used, and available RAM.
- Includes node ID and UTC timestamp in resource reports.
- Supports periodic resource monitoring.

### 3. Resource Monitoring and UDP Integration
- Sends CPU and RAM information from clients to the UDP server.
- Uses `RESOURCE_UPDATE` messages to transmit resource reports.
- Server processes incoming resource updates.
- Sends `RESOURCE_ACK` responses to clients.

### 4. Resource-Aware Peer Scheduling
- Evaluates peers based on CPU utilization and available RAM.
- Uses a weighted scoring system:
  - CPU utilization: 60%
  - Available RAM: 40%
- Lower scores indicate better resource availability.
- Excludes peers that exceed resource limits or have stale reports.

### 5. Resource Report Validation
- Validates incoming resource information.
- Rejects invalid or incomplete reports.
- Checks CPU and RAM values before scheduling.
- Uses report timestamps to identify stale resource information.

### 6. Multiple-Peer Scheduling Demo
A demonstration using multiple simulated peers:

| Node | CPU Usage | Available RAM | Result |
|---|---:|---:|---|
| node_02 | 20% | 6144 MB | Eligible |
| node_03 | 55% | 4096 MB | Eligible |
| node_04 | 92% | — | Excluded |

The scheduler evaluates eligible peers and ranks them according to their resource availability.

### 7. DHT Peer Registry
- Introduced a DHT package for peer registration and lookup.
- Generates peer IDs using SHA-256 hashing of peer network addresses.
- Registers peers and stores their network addresses.
- Associates peer IDs with node IDs.
- Supports peer lookup and peer removal.
- Provides methods to retrieve registered peer information.
- Tested empty DHT registry handling when no peers are registered.

**Note:** The current implementation is an in-memory peer registry. It provides basic peer registration and lookup functionality but is not yet a fully distributed DHT. Registered information is lost when the server restarts.

### 8. DHT and UDP Server Integration
The UDP server integrates the DHT peer registry with network communication.

The integration:
- Registers peers using their network addresses.
- Associates registered peers with node IDs.
- Connects incoming resource updates with peer registration.
- Supports peer registration, listing, and lookup requests.
- Updates peer information when a registered node communicates from a new UDP endpoint.
- Integrates registered peer information with resource-aware scheduling.

### 9. Supported Message Types

| Message Type | Purpose |
|---|---|
| `PING` | Checks whether the server responds |
| `PONG` | Responds to a PING message |
| `PEER_REGISTER` | Registers a peer |
| `PEER_REGISTER_ACK` | Returns peer registration status |
| `PEER_LIST` | Retrieves registered peers |
| `PEER_LIST_RESPONSE` | Returns the registered peer list |
| `PEER_LOOKUP` | Looks up a peer by peer ID |
| `PEER_LOOKUP_RESPONSE` | Returns peer lookup results |
| `RESOURCE_UPDATE` | Sends CPU and RAM resource information |
| `RESOURCE_ACK` | Acknowledges resource report acceptance or rejection |
| `ERROR` | Reports unsupported or invalid messages |

## Project Structure

```text
MeshWeaver/
│
├── dht/
│   ├── __init__.py
│   └── dht.py
│
├── monitoring/
│   └── resource_monitor.py
│
├── networking/
│   ├── __init__.py
│   ├── client.py
│   ├── node.py
│   ├── protocol.py
│   └── server.py
│
├── scheduling/
│   └── resource_scheduler.py
│
├── test_dht_integration.py
├── test_resource_monitor.py
├── test_resource_scheduler.py
├── demo_multiple_peers.py
└── README.md
```

## Technologies Used

- Python
- asyncio
- UDP networking
- JSON
- psutil
- SHA-256 hashing
- Git and GitHub
- unittest

## Running the Project

### Start the UDP Server

```bash
py -m networking.server
```

### Start the UDP Client

Open another terminal:

```bash
py -m networking.client
```

### Run the Multiple-Peer Scheduling Demo

```bash
py demo_multiple_peers.py
```

### Run the Tests

Run all tests:

```bash
py -m unittest discover -v
```

Run DHT integration tests:

```bash
py -m unittest test_dht_integration -v
```

Run resource scheduler tests:

```bash
py -m unittest test_resource_scheduler -v
```

Run resource monitor tests:

```bash
py -m unittest test_resource_monitor -v
```

## Testing and Verification

The implemented functionality was verified through unit testing and runtime testing.

- 21 unittest cases passed.
- DHT peer registration and lookup were tested.
- Added a test to verify retrieval of all registered DHT peer details and their associated node IDs.
- Peer removal and duplicate registration were tested.
- Resource scheduling with registered peers was tested.
- UDP client-server communication was verified.
- Resource updates and acknowledgements were tested.

## Current Development Status

Implemented:
- UDP client-server communication.
- CPU and RAM monitoring.
- Resource-aware scheduling.
- Multiple-peer scheduling demonstration.
- DHT-based peer registry.
- DHT and UDP server integration.
- Unit tests for monitoring, scheduling, and DHT integration.

Upcoming work:
- Distributed DHT routing and peer discovery.
- Heartbeat-based peer health monitoring.
- Remote task execution and result handling.
- Further integration and multi-machine testing.

## Contributors

- Lavanya Galagali
- Sanjana
- Himanshu Kumar
