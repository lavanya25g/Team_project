# MeshWeaver — P2P Async Task Broker

MeshWeaver is a Python UDP-based task broker prototype. Worker nodes register with a coordinator, report CPU/RAM availability, and advertise a task-worker endpoint. The coordinator uses the resource scheduler to select an eligible worker, forwards an authenticated task, and returns the worker's result or error to the requester. A lightweight browser dashboard displays peer and task state.

## Implemented features

### 1. UDP messaging
- Async UDP coordinator and clients using `asyncio`.
- JSON message envelopes with unique message IDs.
- `PING`/`PONG`, peer registration/list/lookup, resource updates, acknowledgements, and task submission.

### 2. Resource monitoring and heartbeats
- Worker nodes collect CPU utilization and total/used/available RAM with `psutil`.
- Reports include a node ID and UTC timestamp.
- Workers send periodic resource reports (default: every 5 seconds); these reports also act as heartbeats.
- The scheduler rejects invalid, future-dated, out-of-order, duplicate, and stale reports.

### 3. Resource-aware scheduling
- Eligible peers are ranked using CPU utilization (60%) and RAM usage (40%).
- Peers above 80% CPU, below 256 MB available RAM, or with reports older than 30 seconds are excluded by default.
- The coordinator selects the highest-ranked eligible worker for each task.

### 4. Peer registry
- SHA-256-derived peer IDs, registration, node association, lookup, listing, and removal.
- Worker nodes advertise their stable task endpoint so the coordinator does not mistake a one-shot UDP source port for the worker's listening port.
- The current DHT package remains an **in-memory peer registry**, not a fully distributed DHT routing implementation. Peer records are lost when the coordinator restarts
- Local `discover_peers()` and `join_peer()` helpers support peer discovery and registration, including duplicate handling. These are in-memory helpers, not a fully distributed discovery mechanism.

### 5. Remote task execution
- Callable tasks and arguments are serialized with `cloudpickle` and transported as Base64 data.
- Task payloads and results are authenticated with HMAC-SHA256 using a shared secret.
- The coordinator forwards tasks to the selected worker and relays `TASK_RESULT` or `TASK_ERROR` to the requester.
- Workers protect against duplicate task submissions and retain a bounded task-result history.
- The coordinator tracks `SUBMITTED`, `RUNNING`, `SUCCESS`, and `FAILED` states in memory.

### 6. Live web dashboard
- Browser dashboard at `http://127.0.0.1:8080` by default.
- Displays registered/online/eligible peers, CPU and available RAM, scheduler scores, task counts, and recent task outcomes.
- Dashboard data refreshes every two seconds and is served by the coordinator process without an additional web framework.

## End-to-end task workflow

1. A worker starts, registers its node ID and task-listening endpoint with the coordinator, and begins sending periodic CPU/RAM reports.
2. The coordinator validates each report and updates the worker's in-memory peer and resource records.
3. A client submits a callable task and its arguments to the coordinator.
4. The scheduler filters out workers whose resource reports are invalid, stale, or outside the configured CPU/RAM limits, then ranks the remaining workers.
5. The coordinator sends the task to the selected worker. The worker verifies the message authentication, checks its task history to avoid duplicate execution, and runs the callable.
6. The worker returns an authenticated success result or error. The coordinator updates the task state and sends the outcome back to the client; the dashboard reflects the latest in-memory peer and task state.

Task states progress through `SUBMITTED`, `RUNNING`, and either `SUCCESS` or `FAILED`. Peer registrations, task states, and cached results are held in memory, so they are cleared when the relevant process restarts.

## Project structure

```text
MeshWeaver/
├── dashboard/
│   ├── __init__.py
│   └── web_dashboard.py
├── dht/
│   ├── __init__.py
│   └── dht.py
├── execution/
│   ├── __init__.py
│   ├── peer_resolver.py
│   ├── remote_task.py
│   ├── task_codec.py
│   ├── task_executor.py
│   ├── task_handler.py
│   ├── task_results.py
│   └── task_udp_server.py
├── monitoring/
│   ├── __init__.py
│   └── resource_monitor.py
├── networking/
│   ├── __init__.py
│   ├── client.py
│   ├── node.py
│   ├── protocol.py
│   ├── server.py
│   └── worker_node.py
├── scheduling/
│   ├── __init__.py
│   └── resource_scheduler.py
├── tests/
│   ├── __init__.py
│   ├── test_broker_integration.py
│   ├── test_dashboard.py
│   ├── test_peer_resolver.py
│   ├── test_remote_task.py
│   ├── test_task_codec.py
│   ├── test_task_executor.py
│   ├── test_task_handler.py
│   ├── test_task_results.py
│   ├── test_task_udp_server.py
│   └── test_udp_end_to_end.py
├── demo_multiple_peers.py
├── demo_submit_task.py
├── test_dht_integration.py
├── test_protocol.py
├── test_resource_monitor.py
├── test_resource_scheduler.py
├── requirements.txt
└── README.md
```

## Setup (Windows PowerShell)

From the project directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

Set the same shared secret in **each terminal**. Use a private value of at least 16 characters:

```powershell
$env:MESHWEAVER_SHARED_SECRET = "replace-this-with-your-own-long-random-secret"
```

### Terminal 1 — start the coordinator and dashboard

```powershell
py -m networking.server
```

The coordinator listens on UDP `127.0.0.1:9999`; the dashboard is available at `http://127.0.0.1:8080`.

### Terminal 2 — start a worker node

```powershell
$env:MESHWEAVER_SHARED_SECRET = "replace-this-with-your-own-long-random-secret"
$env:MESHWEAVER_NODE_ID = "worker-01"
py -m networking.worker_node
```

The worker listens for tasks on UDP port `9998`, registers with the coordinator, and sends resource reports every five seconds.

### Terminal 3 — submit a task through the broker

```powershell
$env:MESHWEAVER_SHARED_SECRET = "replace-this-with-your-own-long-random-secret"
py demo_submit_task.py
```

Expected demo result: `338.85` (125.50 × 3 with a 10% discount). The dashboard should show the worker and a successful task record.

### Run the multiple-peer scheduler demonstration

```powershell
py demo_multiple_peers.py
```

## Multi-machine LAN setup

The defaults bind the coordinator and dashboard to localhost for safe local development. For a trusted LAN test, configure the coordinator host and worker advertisement explicitly. Example coordinator terminal:

```powershell
$env:MESHWEAVER_SHARED_SECRET = "same-long-secret-on-every-node"
$env:MESHWEAVER_SERVER_HOST = "0.0.0.0"
py -m networking.server
```

On each worker, set the reachable coordinator IP and a reachable worker IP before starting it:

```powershell
$env:MESHWEAVER_SHARED_SECRET = "same-long-secret-on-every-node"
$env:MESHWEAVER_COORDINATOR_HOST = "192.168.1.10"
$env:MESHWEAVER_ADVERTISE_HOST = "192.168.1.21"
$env:MESHWEAVER_NODE_ID = "worker-01"
py -m networking.worker_node
```

Allow the configured UDP coordinator/worker ports through the host firewall. Use unique node IDs and worker ports for multiple workers. Do not expose the dashboard publicly; it has no login/authentication layer.

## Tests

Run the complete test suite:

```powershell
py -m unittest discover -v
```

The suite covers protocol, DHT, monitoring, scheduling, serialization/authentication, task lifecycle, duplicate handling, dashboard snapshots and HTTP routes, and real UDP broker-to-worker execution including success, failure, no-worker, and best-worker-selection paths. The integrated project was verified with **76 passing tests** under Python 3.13.

## Security and known limitations

- **Remote Python execution is powerful and unsafe for untrusted peers.** `cloudpickle` deserialization can execute arbitrary code. HMAC authentication proves possession of the shared secret; it does not sandbox submitted code. Only run this prototype on a trusted network with peers you control. Do not expose the worker UDP port to the public internet.
- The DHT is currently a central, in-memory peer registry; distributed routing, replication, persistence, and automatic recovery are not implemented.
- Peer liveness is inferred from periodic resource reports and scheduler freshness; there is no separate gossip protocol or replicated failure detector.
- Task status/results and peer registrations are held in memory and are lost on process restart. There is no durable queue, retry policy, or persistent database.
- The dashboard is read-only and unauthenticated; keep it bound to localhost unless you add access control.
- UDP is connectionless and does not guarantee delivery. This prototype uses request timeouts and task-response caching, but it is not a production-grade reliable transport.

## Contributors

- Lavanya Galagali
- Sanjana
- Himanshu Kumar

## Credits

Remote task serialization, worker execution, result tracking, and related unit tests incorporate the team's earlier task-execution implementation from the Himanshu development branch, integrated with the Lavanya coordinator, DHT, and resource scheduler work.
