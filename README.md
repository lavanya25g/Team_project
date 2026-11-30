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
- CPU usage monitoring using `psutil`.
- RAM usage monitoring.
- Reports total, used, and available RAM in MB.
- Identifies the reporting node using its node ID.
- Includes UTC timestamps in resource reports.
- Configurable monitoring interval (default: 5 seconds).

### 3. Resource Monitoring and UDP Integration
- Collects CPU and RAM usage from the local node.
- Sends resource reports using `RESOURCE_UPDATE` messages.
- Receives and displays resource reports through the UDP server.
- Sends `RESOURCE_ACK` responses to confirm receipt or rejection of resource reports.
- Supports resource information exchange through the existing JSON-based message protocol.
- Successfully tested resource-report transmission and acknowledgement using local UDP communication.

### 4. Resource-Aware Peer Scheduling
Implemented a resource-aware scheduling module in `scheduling/resource_scheduler.py`.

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
Implemented validation to improve the reliability of resource information received from peers.

The scheduler rejects:
- Invalid resource reports.
- CPU usage outside the 0–100% range.
- Invalid RAM values.
- Missing or invalid timestamps.
- Stale resource reports.
- Future-dated resource reports.
- Duplicate resource reports.
- Older reports that could overwrite newer resource information.

### 6. UDP Server and Scheduler Integration
Integrated `ResourceScheduler` into `networking/server.py`.

The UDP server:
- Receives `RESOURCE_UPDATE` messages.
- Validates incoming resource reports.
- Stores accepted peer resource information.
- Ranks eligible peers based on CPU and RAM availability.
- Displays peer resource information and scheduling scores.
- Sends `RESOURCE_ACK` responses indicating whether a report was accepted or rejected.

### 7. Multiple-Peer Demonstration
Created `demo_multiple_peers.py` to demonstrate resource updates from multiple simulated peers.

Demonstration scenarios:

| Peer | CPU Usage | Available RAM |
|---|---:|---:|
| node_02 | 20% | 6144 MB |
| node_03 | 55% | 4096 MB |
| node_04 | 92% | 6144 MB |

**Observed results:**
- `node_02` ranked first with a score of 22.0.
- `node_03` ranked second with a score of 53.0.
- `node_04` was excluded from scheduling because its CPU usage exceeded the configured threshold.
- Stale resource reports were excluded from peer ranking.

These tests demonstrate resource-aware peer ranking using simulated peer reports over local UDP communication.

### 8. Testing
Implemented unit tests and manual testing for the project components.

Testing includes:
- Resource monitoring tests.
- Validation of resource report fields and values.
- Tests for node identification.
- Networking protocol tests.
- Resource-aware peer ranking and selection tests.
- High CPU and low RAM peer exclusion.
- Stale and future timestamp rejection.
- Duplicate and out-of-order report rejection.
- Manual testing of UDP resource-report transmission and acknowledgement.
- Multiple-peer resource scheduling demonstration.

**Latest test results:**
- Resource monitor tests: 2 passed.
- Resource scheduler tests: 11 passed.
- Total discovered unittest cases: 13 passed.
- No test failures.

---

## CPU and RAM Resource Monitoring

MeshWeaver includes a resource monitoring module that collects system resource usage using Python's `psutil` library.

**Monitored information:**
- CPU usage percentage.
- Total RAM.
- Used RAM.
- Available RAM.
- Node ID.
- UTC timestamp.

**Run resource monitoring:**

```bash
py -m monitoring.resource_monitor
```

**Test resource monitoring:**

```bash
py -m unittest test_resource_monitor -v
```

## Resource-Aware Scheduling

The scheduler evaluates peer resource reports and selects suitable peers based on their available resources.

**Scheduling implementation:**

```text
scheduling/
├── __init__.py
└── resource_scheduler.py
```

**Run scheduler tests:**

```bash
py -m unittest test_resource_scheduler -v
```

**Run the multiple-peer demonstration:**

First, start the UDP server:

```bash
py -m networking.server
```

Open another terminal and execute:

```bash
py demo_multiple_peers.py
```

The server receives simulated peer resource reports, validates them, and displays the ranking of eligible peers.

## UDP Communication

**Start the UDP server:**

```bash
py -m networking.server
```

**Run the UDP client in another terminal:**

```bash
py -m networking.client
```

The client collects local CPU and RAM usage, sends a `RESOURCE_UPDATE` message to the UDP server, and receives a `RESOURCE_ACK` response.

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
├── requirements.txt
├── test_protocol.py
├── test_resource_monitor.py
├── test_resource_scheduler.py
├── demo_multiple_peers.py
└── README.md
```

## Installation

Clone the repository and install the dependencies:

```bash
git clone https://github.com/lavanya25g/Team_project.git
cd Team_project
pip install -r requirements.txt
```

## Running Tests

**Resource monitoring tests:**

```bash
py -m unittest test_resource_monitor -v
```

**Resource scheduler tests:**

```bash
py -m unittest test_resource_scheduler -v
```

**Networking protocol tests:**

```bash
py -m unittest test_protocol -v
```

**Run all discovered unit tests:**

```bash
py -m unittest discover -v
```

## Technologies Used

- Python
- Asyncio
- UDP
- JSON
- psutil
- unittest
- Git and GitHub

## Development Status

The following components have been implemented in the `Lavanya` branch:

- Asynchronous UDP networking.
- JSON-based message protocol.
- PING/PONG communication.
- CPU and RAM resource monitoring.
- Resource-report transmission using `RESOURCE_UPDATE`.
- Resource-report reception through the UDP server.
- Acknowledgement handling using `RESOURCE_ACK`.
- Resource-aware peer ranking and selection.
- CPU and RAM-based scheduling score calculation.
- Resource report validation and freshness checking.
- UDP server integration with the resource scheduler.
- Multiple-peer scheduling demonstration.
- Unit testing for resource monitoring and scheduling.

### Upcoming Work
- Integration with DHT-based peer discovery.
- Integration with remote task execution.
- Connecting peer discovery with resource-aware task scheduling.
- Multi-machine communication and end-to-end testing.

---

**Repository:** https://github.com/lavanya25g/Team_project

**Active development branch:** `Lavanya`
