"""Real UDP integration tests for coordinator -> selected worker -> requester."""

import asyncio
import unittest
from datetime import datetime, timezone

from execution.remote_task import submit_task, RemoteTaskError
from execution.task_results import TaskResultTracker
from execution.task_udp_server import UDPTaskServer
from networking.client import send_message
from networking.protocol import create_message, encode_message
from networking.server import UDPServer

SECRET = "meshweaver-test-secret-2026"


def multiply(a, b):
    return a * b


def fail_task():
    raise ValueError("deliberate test failure")


class TestBrokerIntegration(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        loop = asyncio.get_running_loop()
        self.coordinator_transport, self.coordinator = await loop.create_datagram_endpoint(
            lambda: UDPServer(shared_secret=SECRET), local_addr=("127.0.0.1", 0)
        )
        self.coordinator_port = self.coordinator_transport.get_extra_info("sockname")[1]
        self.worker_tracker = TaskResultTracker()
        self.worker_transport, self.worker = await loop.create_datagram_endpoint(
            lambda: UDPTaskServer(SECRET, receiver_id="worker-test", result_tracker=self.worker_tracker),
            local_addr=("127.0.0.1", 0),
        )
        self.worker_port = self.worker_transport.get_extra_info("sockname")[1]
        registration = await send_message(
            "127.0.0.1", self.coordinator_port, "worker-test", "PEER_REGISTER",
            {"node_id": "worker-test", "host": "127.0.0.1", "task_port": self.worker_port},
        )
        self.assertEqual(registration["payload"]["status"], "registered")
        report = {
            "node_id": "worker-test", "cpu_usage": 10.0,
            "total_ram": 8192, "used_ram": 2048, "available_ram": 6144,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        ack = await send_message(
            "127.0.0.1", self.coordinator_port, "worker-test", "RESOURCE_UPDATE", report
        )
        self.assertEqual(ack["payload"]["status"], "received")

    async def asyncTearDown(self):
        self.worker_transport.close()
        self.coordinator_transport.close()
        await asyncio.sleep(0)

    async def test_broker_selects_worker_executes_and_returns_result(self):
        result = await submit_task(
            "127.0.0.1", self.coordinator_port, "demo-client", multiply,
            args=(6, 7), shared_secret=SECRET,
        )
        self.assertEqual(result, 42)
        summary = self.coordinator.result_tracker.get_summary()
        self.assertEqual(summary["by_status"]["SUCCESS"], 1)
        self.assertEqual(self.worker_tracker.get_summary()["by_status"]["SUCCESS"], 1)

    async def test_scheduler_routes_task_to_best_available_worker(self):
        # This peer has excellent resources but has not advertised a task port;
        # it must not block scheduling to a real worker.
        await send_message(
            "127.0.0.1", self.coordinator_port, "peer-only", "PEER_REGISTER",
            {"node_id": "peer-only"},
        )
        report_without_worker = {
            "node_id": "peer-only", "cpu_usage": 1,
            "total_ram": 8192, "used_ram": 256, "available_ram": 7936,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        await send_message(
            "127.0.0.1", self.coordinator_port, "peer-only", "RESOURCE_UPDATE", report_without_worker
        )
        loop = asyncio.get_running_loop()
        better_tracker = TaskResultTracker()
        better_transport, _better_worker = await loop.create_datagram_endpoint(
            lambda: UDPTaskServer(SECRET, receiver_id="worker-better", result_tracker=better_tracker),
            local_addr=("127.0.0.1", 0),
        )
        better_port = better_transport.get_extra_info("sockname")[1]
        try:
            registration = await send_message(
                "127.0.0.1", self.coordinator_port, "worker-better", "PEER_REGISTER",
                {"node_id": "worker-better", "host": "127.0.0.1", "task_port": better_port},
            )
            self.assertEqual(registration["payload"]["status"], "registered")
            report = {
                "node_id": "worker-better", "cpu_usage": 5,
                "total_ram": 8192, "used_ram": 1024, "available_ram": 7168,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            await send_message(
                "127.0.0.1", self.coordinator_port, "worker-better", "RESOURCE_UPDATE", report
            )
            result = await submit_task(
                "127.0.0.1", self.coordinator_port, "demo-client", multiply,
                args=(9, 9), shared_secret=SECRET,
            )
            self.assertEqual(result, 81)
            self.assertEqual(better_tracker.get_summary()["by_status"]["SUCCESS"], 1)
            self.assertEqual(self.worker_tracker.get_summary()["by_status"]["SUCCESS"], 0)
        finally:
            better_transport.close()

    async def test_worker_failure_is_returned_to_requester_and_tracked(self):
        with self.assertRaises(RemoteTaskError) as context:
            await submit_task(
                "127.0.0.1", self.coordinator_port, "demo-client", fail_task,
                shared_secret=SECRET,
            )
        self.assertIn("deliberate test failure", str(context.exception))
        self.assertEqual(self.coordinator.result_tracker.get_summary()["by_status"]["FAILED"], 1)

    async def test_task_is_rejected_when_no_worker_is_registered(self):
        self.coordinator.scheduler.peer_resources.clear()
        self.coordinator.peer_endpoints.clear()
        with self.assertRaises(RemoteTaskError):
            await submit_task(
                "127.0.0.1", self.coordinator_port, "demo-client", multiply,
                args=(2, 3), shared_secret=SECRET,
            )


if __name__ == "__main__":
    unittest.main()
