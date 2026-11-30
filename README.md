# MeshWeaver – P2P Async Task Broker

## Project Overview

MeshWeaver is a Peer-to-Peer (P2P) asynchronous task broker designed to connect multiple nodes, share system resources, distribute computational tasks, and support remote Python function execution.

The project aims to provide decentralized task scheduling, peer discovery, resource monitoring, fault detection, and distributed execution without depending on a centralized task broker.

## Key Features

### 1. Asynchronous UDP Communication
- Asynchronous UDP server and client using Python `asyncio`.
- JSON-based message encoding and decoding.
- Unique message IDs and sender identification.
- Structured communication between MeshWeaver nodes.

### 2. Message Protocol
- Standardized JSON message format.
- Supports message IDs, sender IDs, message types, and payloads.
- Supports PING–PONG communication and resource update messages.

### 3. CPU and RAM Resource Monitoring
- Monitors CPU utilization using `psutil`.
- Collects total, used, and available RAM.
- Generates resource reports with node identification and UTC timestamps.
- Supports periodic resource monitoring.

### 4. Resource-Aware Peer Scheduling
- Evaluates available peers based on CPU utilization and available RAM.
- Filters peers that exceed configured CPU thresholds or have insufficient available RAM.
- Ranks eligible peers using a weighted resource score.
- Selects the most suitable peer for task allocation.

**Default scheduling configuration:**
- Maximum CPU utilization: 80%.
- Minimum available RAM: 256 MB.
- Resource report freshness: 30 seconds.
- CPU weight: 60%.
- RAM weight: 40%.

A lower scheduling score indicates a more suitable peer.

### 5. Resource Report Validation
- Validates incoming resource reports.
- Rejects invalid CPU and RAM values.
- Rejects stale and future-dated reports.
- Prevents duplicate and out-of-order resource updates.

### 6. UDP Server and Scheduler Integration
- Receives resource updates from peers.
- Validates and stores resource reports.
- Maintains peer resource information in memory.
- Displays eligible peers and their scheduling rankings.
- Sends acknowledgements for accepted or rejected resource updates.

### 7. Multiple-Peer Demonstration
- Simulates multiple peers sending resource reports to the UDP server.
- Demonstrates resource-based peer ranking.
- Shows how peers with high CPU utilization are excluded from scheduling.

## Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python |
| Asynchronous Communication | asyncio |
| Networking | UDP |
| Message Format | JSON |
| Resource Monitoring | psutil |
| Peer Discovery | Distributed Hash Table (DHT) – integration in progress |
| Serialization | Python serialization – further integration in progress |
| Version Control | Git and GitHub |

## Project Structure

```text
MeshWeaver/
│
├── networking/
│   ├── __init__.py
│   ├── node.py
│   ├── protocol.py
│   ├── server.py
│   └── client.py
│
├── monitoring/
│   ├── __init__.py
│   └── resource_monitor.py
│
├── scheduling/
│   ├── __init__.py
│   └── resource_scheduler.py
│
├── test_protocol.py
├── test_resource_monitor.py
├── test_resource_scheduler.py
├── demo_multiple_peers.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Current Implementation Status

| Component | Status |
|---|---|
| JSON Message Protocol | Implemented |
| Asynchronous UDP Server | Implemented |
| Asynchronous UDP Client | Implemented |
| PING–PONG Communication | Tested |
| CPU/RAM Resource Monitoring | Implemented |
| Resource Monitoring and UDP Integration | Implemented |
| Resource Report Validation | Implemented |
| Resource-Aware Peer Scheduling | Implemented |
| Multiple-Peer Resource Demonstration | Tested |
| UDP Server and Scheduler Integration | Implemented |
| Peer Discovery and DHT Integration | In Progress |
| Function Serialization | In Progress |
| Remote Function Execution | In Progress |
| Heartbeat and Gossip Mechanisms | In Progress |
| Complete Decentralized System Integration | Pending |

**Implementation note:** Resource reports and scheduling information are currently maintained in the UDP server's in-memory scheduler. Full decentralized peer discovery and multi-machine task distribution are still under development.

## Getting Started

### Prerequisites

- Python 3.10 or later
- Git

### Clone the Repository

```bash
git clone https://github.com/lavanya25g/Team_project.git
cd Team_project
```

### Install Dependencies

```bash
py -m pip install -r requirements.txt
```

### Start the UDP Server

Open a terminal and run:

```bash
py -m networking.server
```

The server starts on the default address:

```text
127.0.0.1:9999
```

### Start the UDP Client

Open another terminal and run:

```bash
py -m networking.client
```

The client collects local CPU and RAM information, sends a `RESOURCE_UPDATE` message to the server, and waits for a response.

### Run Resource Monitoring

```bash
py -m monitoring.resource_monitor
```

The resource monitor displays local CPU and RAM utilization at approximately five-second intervals.

Press `Ctrl + C` to stop monitoring.

### Run the Multiple-Peer Demonstration

Start the UDP server in one terminal. Then, in another terminal, run:

```bash
py demo_multiple_peers.py
```

This simulates multiple peers sending their resource reports to the server and demonstrates resource-aware peer ranking.

### Run Scheduler Tests

```bash
py -m unittest test_resource_scheduler -v
```

### Run All Unit Tests

```bash
py -m unittest discover -v
```

The current test suite contains 13 discovered unit tests covering resource monitoring and resource scheduling.

**Note:** The default networking configuration is intended for local testing. Communication between different machines requires appropriate network host, port, and firewall configuration.

## Message Protocol

MeshWeaver uses a structured JSON message format.

### Example Message

```json
{
    "message_id": "unique-uuid",
    "sender_id": "peer_1",
    "message_type": "PING",
    "payload": {
        "status": "checking"
    }
}
```

### Supported Message Types

| Message Type | Purpose |
|---|---|
| `PING` | Checks peer or server availability |
| `PONG` | Responds to a PING message |
| `RESOURCE_UPDATE` | Sends CPU and RAM resource information |
| `RESOURCE_ACK` | Acknowledges acceptance or rejection of a resource update |

Additional message types will be introduced as peer discovery and distributed execution are integrated.

## Team Contributions

| Team Member | Responsibility |
|---|---|
| Lavanya | UDP networking, asynchronous communication, CPU/RAM resource monitoring, resource-aware task scheduling, and integration |
| Sanjana | DHT implementation and peer discovery |
| Himanshu | Serialization and remote function execution |

## Future Development

The following capabilities are planned as development continues:

- Integrating DHT-based peer discovery with resource-aware scheduling.
- Connecting peer registration and lookup with the networking layer.
- Integrating remote Python function serialization and execution.
- Implementing heartbeat and gossip mechanisms for fault detection.
- Improving task allocation and handling unavailable peers.
- Testing communication and task execution across multiple machines.

## Project Goal

The ultimate goal of MeshWeaver is to build a decentralized, resource-aware task execution system in which multiple nodes can discover each other, communicate asynchronously, monitor available resources, and distribute computational workloads efficiently.

---

**Project:** MeshWeaver

**Repository:** https://github.com/lavanya25g/Team_project
