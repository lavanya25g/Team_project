import unittest
from datetime import datetime, timezone

from networking.server import UDPServer
from dashboard.web_dashboard import DASHBOARD_HTML, build_dashboard_data


class TestDashboard(unittest.TestCase):
    def test_dashboard_snapshot_includes_peer_and_task_metrics(self):
        server = UDPServer(shared_secret="dashboard-test-secret-2026")
        report = {
            "node_id": "node-dashboard", "cpu_usage": 15,
            "total_ram": 4096, "used_ram": 1024, "available_ram": 3072,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self.assertTrue(server.scheduler.update_resource_report(report))
        server.register_peer(("127.0.0.1", 9998), "node-dashboard", "127.0.0.1:9998")
        task = server.result_tracker.submit("task-1")
        server.result_tracker.mark_running("task-1")
        server.result_tracker.mark_success("task-1", "encoded-result")

        data = build_dashboard_data(server)
        self.assertEqual(data["summary"]["registered_peers"], 1)
        self.assertEqual(data["summary"]["online_peers"], 1)
        self.assertEqual(data["summary"]["eligible_peers"], 1)
        self.assertEqual(data["tasks"]["by_status"]["SUCCESS"], 1)
        self.assertEqual(data["peers"][0]["node_id"], "node-dashboard")
        self.assertEqual(data["recent_tasks"][0]["task_id"], "task-1")

    def test_dashboard_page_contains_live_api_refresh(self):
        self.assertIn("/api/status", DASHBOARD_HTML)
        self.assertIn("MeshWeaver | Control Center", DASHBOARD_HTML)


if __name__ == "__main__":
    unittest.main()

class TestDashboardHTTP(unittest.IsolatedAsyncioTestCase):
    async def test_dashboard_serves_page_and_json_status(self):
        import asyncio
        import json
        from dashboard.web_dashboard import start_dashboard

        server = UDPServer(shared_secret="dashboard-test-secret-2026")
        http_server = await start_dashboard(server, "127.0.0.1", 0)
        port = http_server.sockets[0].getsockname()[1]
        try:
            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(b"GET / HTTP/1.1\r\nHost: localhost\r\n\r\n")
            await writer.drain()
            page = await reader.read()
            self.assertIn(b"200 OK", page)
            self.assertIn(b"MeshWeaver", page)
            writer.close()
            await writer.wait_closed()

            reader, writer = await asyncio.open_connection("127.0.0.1", port)
            writer.write(b"GET /api/status HTTP/1.1\r\nHost: localhost\r\n\r\n")
            await writer.drain()
            response = await reader.read()
            body = response.split(b"\r\n\r\n", 1)[1]
            data = json.loads(body.decode("utf-8"))
            self.assertIn("registered_peers", data["summary"])
            self.assertIn("recent_tasks", data)
            writer.close()
            await writer.wait_closed()
        finally:
            http_server.close()
            await http_server.wait_closed()
