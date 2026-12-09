"""Run a MeshWeaver worker: task UDP endpoint, peer registration and heartbeats."""

import asyncio
import os
import socket

from execution.task_results import TaskResultTracker
from execution.task_udp_server import UDPTaskServer
from monitoring.resource_monitor import ResourceMonitor
from networking.client import send_message


def _guess_local_ip(coordinator_host: str) -> str:
    if coordinator_host in {"127.0.0.1", "localhost"}:
        return "127.0.0.1"
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect((coordinator_host, 9999))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


async def run_worker_node():
    coordinator_host = os.getenv("MESHWEAVER_COORDINATOR_HOST", "127.0.0.1")
    coordinator_port = int(os.getenv("MESHWEAVER_COORDINATOR_PORT", "9999"))
    bind_host = os.getenv("MESHWEAVER_WORKER_BIND_HOST", "0.0.0.0")
    worker_port = int(os.getenv("MESHWEAVER_WORKER_PORT", "9998"))
    advertise_host = os.getenv("MESHWEAVER_ADVERTISE_HOST") or _guess_local_ip(coordinator_host)
    node_id = os.getenv("MESHWEAVER_NODE_ID") or f"node_{socket.gethostname()}"
    secret = os.getenv("MESHWEAVER_SHARED_SECRET")
    interval = float(os.getenv("MESHWEAVER_HEARTBEAT_SECONDS", "5"))
    if not secret or len(secret) < 16:
        raise RuntimeError("Set MESHWEAVER_SHARED_SECRET to a secret of at least 16 characters.")
    if interval <= 0:
        raise ValueError("MESHWEAVER_HEARTBEAT_SECONDS must be positive.")

    loop = asyncio.get_running_loop()
    tracker = TaskResultTracker()
    transport, worker = await loop.create_datagram_endpoint(
        lambda: UDPTaskServer(secret, receiver_id=node_id, result_tracker=tracker),
        local_addr=(bind_host, worker_port),
    )
    actual_port = transport.get_extra_info("sockname")[1]
    monitor = ResourceMonitor(node_id=node_id)
    print(f"Worker {node_id} listening on {bind_host}:{actual_port}; advertised as {advertise_host}:{actual_port}")
    try:
        while True:
            registration = await send_message(
                coordinator_host, coordinator_port, node_id, "PEER_REGISTER",
                {"node_id": node_id, "host": advertise_host, "task_port": actual_port},
            )
            if not registration or registration.get("payload", {}).get("status") != "registered":
                print("Coordinator registration failed; retrying on next heartbeat.")
            report = monitor.get_resource_usage()
            await send_message(
                coordinator_host, coordinator_port, node_id, "RESOURCE_UPDATE", report
            )
            await asyncio.sleep(interval)
    finally:
        transport.close()


if __name__ == "__main__":
    try:
        asyncio.run(run_worker_node())
    except KeyboardInterrupt:
        print("\nMeshWeaver worker stopped")
