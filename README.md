# MeshWeaver – P2P Async Task Broker

MeshWeaver is a Peer-to-Peer (P2P) task broker designed to allow multiple computers (nodes) to communicate and distribute tasks across available resources.

## Features Implemented in Lavanya Branch

### 1. UDP Networking

- Asynchronous UDP server and client using Python `asyncio`.
- JSON-based message encoding and decoding.
- Unique message IDs for message identification.
- PING/PONG communication between peers.
- Configurable server host and port.
- UDP-based asynchronous message transmission and reception.

### 2. CPU and RAM Resource Monitoring

Implemented in `monitoring/resource_monitor.py` using `psutil`.

Features:
- CPU usage monitoring.
- RAM usage monitoring.
- Reports total, used, and available RAM in MB.
- Identifies the reporting node using its node ID.
- Includes UTC timestamps in resource reports.
- Configurable monitoring interval (default: 5 seconds).

### 3. Resource Monitoring and UDP Integration

- Collects CPU and RAM usage from the local node.
- Sends resource reports using `RESOURCE_UPDATE` messages.
- Receives and displays resource reports through the UDP server.
- Sends `RESOURCE_ACK` responses to confirm receipt or rejection.
- Supports resource information exchange through the JSON-based message protocol.
- Successfully tested resource-report transmission and acknowledgement using local UDP communication.

### 4. Resource-Aware Peer Scheduling

Implemented in `scheduling/resource_scheduler.py`.

Features:
- Stores validated resource reports received from peers.
- Evaluates peer availability using CPU utilization and available RAM.
- Ranks eligible peers based on a weighted resource score.
- Selects the most suitable peer for task allocation.
- Supports excluding specific peers during peer selection.
- Filters out stale resource reports during peer ranking.

**Scheduling criteria:**

| Parameter | Configuration |
|---|---|
| Maximum CPU usage | 80% |
| Minimum available RAM | 256 MB |
| Resource report freshness | 30 seconds |
| CPU score weight | 60% |
| RAM score weight | 40% |

A lower scheduling score indicates a more suitable peer.

### 5. Resource Report Validation

The scheduler validates incoming resource information and rejects:

- Invalid resource reports.
- CPU usage outside the 0–100% range.
- Invalid RAM values.
- Missing or invalid timestamps.
- Stale resource reports.
- Future-dated resource reports.
- Duplicate resource reports.
- Older reports that could overwrite newer resource information.

### 6. Multiple-Peer Demonstration

Implemented in `demo_multiple_peers.py` to demonstrate resource updates from multiple simulated peers.

| Peer | CPU Usage | Available RAM |
|---|---:|---:|
| node_02 | 20% | 6144 MB |
| node_03 | 55% | 4096 MB |
| node_04 | 92% | 6144 MB |

**Observed results:**

- `node_02` ranked first with a score of 22.0.
- `node_03` ranked second with a score of 53.0.
- `node_04` was excluded because its CPU usage exceeded the configured threshold.
- Stale resource reports were excluded from peer ranking.

### 7. DHT Peer Registry

Implemented in `dht/dht.py`.

MeshWeaver includes an in-memory peer registry that manages peer identities and their associated network information.

Features:
- Generates unique peer IDs using SHA-256 hashing of network addresses.
- Registers peers and prevents duplicate address registration.
- Looks up peers using their peer IDs.
- Associates peer IDs with node IDs.
- Retrieves individual peer details and registered peer lists.
- Removes peers and their associated node information.
- Updates a registered node's network address when it sends a resource update from a different UDP endpoint.

**Peer information structure:**

```text
Peer ID
   |
   v
Network Address
   |
   v
Node ID
   |
   v
Resource Report
   |
   v
Resource-Aware Scheduler
```

**Current implementation note:** The DHT is currently an in-memory peer registry maintained by the UDP server. It is not yet a fully distributed DHT with network-wide routing or persistent peer storage. Peer information is lost when the server restarts.

### 8. DHT and UDP Server Integration

Integrated `DHT` and `ResourceScheduler` into `networking/server.py`.

The UDP server supports the following message types:

| Message Type | Purpose |
|---|---|
| `PING` | Checks whether the server responds |
| `PEER_REGISTER` | Registers a peer |
| `PEER_LIST` | Retrieves registered peers |
| `PEER_LOOKUP` | Looks up a peer by peer ID |
| `RESOURCE_UPDATE` | Sends CPU and RAM resource information |
| `RESOURCE_ACK` | Acknowledges resource report acceptance or rejection |
| `PONG` | Responds to a PING message |
| `PEER_REGISTER_ACK` | Returns peer registration status |
| `PEER_LIST_RESPONSE` | Returns the registered peer list |
| `PEER_LOOKUP_RESPONSE` | Returns peer lookup results |

The integration:
- Registers peers using their network addresses.
- Associates registered peers with node IDs.
- Connects incoming