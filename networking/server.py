
"""MeshWeaver coordinator: peer registry, resource scheduler and task broker."""

import asyncio
import hashlib
import os

from dht.dht import DHT
from dashboard.web_dashboard import start_dashboard
from execution.task_codec import sign_payload, verify_payload
from execution.task_results import TaskResultTracker
from networking.client import send_message
from networking.protocol import decode_message, create_message, encode_message
from scheduling.resource_scheduler import ResourceScheduler


class UDPServer(asyncio.DatagramProtocol):
    def __init__(self, shared_secret=None):
        self.transport = None
        self.scheduler = ResourceScheduler()

        # Generate a stable ID for the MeshWeaver coordinator.
        coordinator_id = hashlib.sha256(
            b"meshweaver-coordinator"
        ).hexdigest()[:12]

        # Initialize DHT with the coordinator's local ID.
        self.dht = DHT(local_id=coordinator_id)

        self.peer_endpoints = {}
        self.result_tracker = TaskResultTracker()
        self.shared_secret = (
            shared_secret
            if shared_secret is not None
            else os.getenv("MESHWEAVER_SHARED_SECRET")
        )

    def connection_made(self, transport):
        self.transport = transport
        address = transport.get_extra_info("sockname")
        print(f"MeshWeaver coordinator running at {address}")

    @staticmethod
    def get_peer_address(addr):
        return f"{addr[0]}:{addr[1]}"

    def send_response(self, addr, message_type, payload):
        response = create_message(
            sender_id="meshweaver-coordinator",
            message_type=message_type,
            payload=payload
        )
        self.transport.sendto(encode_message(response), addr)

    def register_peer(self, addr, node_id, advertised_endpoint=None):
        """Register a peer while preserving its stable task-worker endpoint."""

        for peer in self.dht.get_all_peer_details():
            if peer["node_id"] == node_id:
                peer_id = peer["peer_id"]

                if advertised_endpoint:
                    updated = self.dht.update_peer_address(
                        peer_id,
                        advertised_endpoint
                    )

                    if not updated:
                        return None

                    self.peer_endpoints[node_id] = advertised_endpoint

                return peer_id

        address = advertised_endpoint or self.get_peer_address(addr)

        peer_id = self.dht.register_peer(address)

        if peer_id is None:
            peer_id = self.dht.get_peer_id_by_address(address)

        if peer_id:
            self.dht.associate_node(peer_id, node_id)

            if advertised_endpoint:
                self.peer_endpoints[node_id] = advertised_endpoint

        return peer_id

    def handle_ping(self, addr):
        self.send_response(addr, "PONG", {"status": "alive"})

    def handle_peer_register(self, message, addr):
        payload = message.get("payload", {})

        node_id = payload.get("node_id")
        host = payload.get("host")
        port = payload.get("task_port")

        endpoint = None

        if host is not None or port is not None:
            if (
                not isinstance(host, str)
                or not host.strip()
                or isinstance(port, bool)
                or not isinstance(port, int)
                or not 1 <= port <= 65535
            ):
                self.send_response(
                    addr,
                    "PEER_REGISTER_ACK",
                    {
                        "status": "rejected",
                        "reason": "Invalid advertised worker endpoint"
                    }
                )
                return

            endpoint = f"{host.strip()}:{port}"

        if not isinstance(node_id, str) or not node_id.strip():
            self.send_response(
                addr,
                "PEER_REGISTER_ACK",
                {
                    "status": "rejected",
                    "reason": "node_id is required"
                }
            )
            return

        peer_id = self.register_peer(
            addr,
            node_id.strip(),
            endpoint
        )

        self.send_response(
            addr,
            "PEER_REGISTER_ACK",
            {
                "status": "registered" if peer_id else "rejected",
                "peer_id": peer_id,
                "node_id": node_id.strip(),
                "worker_endpoint": endpoint,
            }
        )

    def handle_peer_list(self, addr):
        self.send_response(
            addr,
            "PEER_LIST_RESPONSE",
            {"peers": self.dht.get_all_peer_details()}
        )

    def handle_peer_lookup(self, message, addr):
        peer_id = message.get("payload", {}).get("peer_id")

        peer = self.dht.get_peer_details(peer_id)

        self.send_response(
            addr,
            "PEER_LOOKUP_RESPONSE",
            {
                "status": "found" if peer else "not_found",
                "peer": peer
            }
        )

    def handle_resource_update(self, message, addr):
        resource_report = message.get("payload", {})

        accepted = self.scheduler.update_resource_report(
            resource_report
        )

        peer_id = None

        if accepted:
            node_id = resource_report["node_id"]

            # Preserve the worker's advertised stable endpoint.
            peer_id = self.register_peer(addr, node_id)

            print(
                f"Resource report accepted from {node_id}; "
                f"current eligible peers: "
                f"{len(self.scheduler.rank_peers())}"
            )
        else:
            print("Invalid or stale resource report rejected.")

        self.send_response(
            addr,
            "RESOURCE_ACK",
            {
                "status": "received" if accepted else "rejected",
                "node_id": resource_report.get("node_id"),
                "peer_id": peer_id,
            }
        )

    def _task_error_response(self, task_id, error_type, error_message):
        payload = {
            "task_id": task_id,
            "status": "FAILED",
            "error_type": error_type,
            "error_message": error_message,
        }

        payload["signature"] = sign_payload(
            payload,
            self.shared_secret
        )

        return create_message(
            "meshweaver-coordinator",
            "TASK_ERROR",
            payload
        )

    async def forward_task(self, message, requester_addr):
        payload = message.get("payload", {})

        task_id = payload.get("task_id", "unknown")
        registered = False

        try:
            if not self.shared_secret or len(self.shared_secret) < 16:
                raise RuntimeError(
                    "Task broker is disabled: configure "
                    "MESHWEAVER_SHARED_SECRET (minimum 16 characters)."
                )

            if not verify_payload(payload, self.shared_secret):
                raise PermissionError(
                    "Task payload authentication failed at coordinator."
                )

            self.result_tracker.submit(task_id)
            registered = True

            self.result_tracker.mark_running(task_id)

            exclude = (
                [message.get("sender_id")]
                if message.get("sender_id")
                else None
            )

            ranked = self.scheduler.rank_peers(
                exclude_node_ids=exclude
            )

            # Select a ranked peer that has advertised a task port.
            selected_node = next(
                (
                    peer["node_id"]
                    for peer in ranked
                    if peer["node_id"] in self.peer_endpoints
                ),
                None,
            )

            if selected_node is None:
                raise RuntimeError(
                    "No eligible registered task worker is currently available."
                )

            endpoint = self.peer_endpoints[selected_node]

            host, port_text = endpoint.rsplit(":", 1)

            response = await send_message(
                peer_host=host,
                peer_port=int(port_text),
                sender_id=message.get("sender_id", "broker"),
                message_type="TASK_SUBMIT",
                payload=payload,
            )

            if (
                not isinstance(response, dict)
                or response.get("message_type")
                not in {"TASK_RESULT", "TASK_ERROR"}
            ):
                raise TimeoutError(
                    "Selected worker did not return a valid task response."
                )

            response_payload = response.get("payload")

            if (
                not isinstance(response_payload, dict)
                or response_payload.get("task_id") != task_id
            ):
                raise ValueError(
                    "Worker response did not match the submitted task."
                )

            if not verify_payload(
                response_payload,
                self.shared_secret
            ):
                raise PermissionError(
                    "Worker response authentication failed."
                )

            if response["message_type"] == "TASK_RESULT":
                if response_payload.get("status") != "SUCCESS":
                    raise ValueError(
                        "Worker returned an invalid success status."
                    )

                self.result_tracker.mark_success(
                    task_id,
                    response_payload.get("result_data")
                )

            else:
                self.result_tracker.mark_failed(
                    task_id,
                    response_payload.get(
                        "error_type",
                        "RemoteTaskError"
                    ),
                    response_payload.get(
                        "error_message",
                        "Worker reported failure"
                    ),
                )

            self.transport.sendto(
                encode_message(response),
                requester_addr
            )

        except Exception as error:
            if registered:
                try:
                    current = self.result_tracker.get(task_id)

                    if current["status"] in {"SUBMITTED", "RUNNING"}:
                        self.result_tracker.mark_failed(
                            task_id,
                            type(error).__name__,
                            str(error)
                        )

                except Exception:
                    pass

            if self.shared_secret and len(self.shared_secret) >= 16:
                response = self._task_error_response(
                    task_id,
                    type(error).__name__,
                    str(error)
                )

                self.transport.sendto(
                    encode_message(response),
                    requester_addr
                )

            else:
                self.send_response(
                    requester_addr,
                    "ERROR",
                    {"message": str(error)}
                )

    def datagram_received(self, data, addr):
        try:
            message = decode_message(data)

            if not isinstance(message, dict):
                raise ValueError("Message must be a JSON object")

            message_type = message.get("message_type")

            if message_type == "PING":
                self.handle_ping(addr)

            elif message_type == "PEER_REGISTER":
                self.handle_peer_register(message, addr)

            elif message_type == "PEER_LIST":
                self.handle_peer_list(addr)

            elif message_type == "PEER_LOOKUP":
                self.handle_peer_lookup(message, addr)

            elif message_type == "RESOURCE_UPDATE":
                self.handle_resource_update(message, addr)

            elif message_type == "TASK_SUBMIT":
                asyncio.create_task(
                    self.forward_task(message, addr)
                )

            else:
                self.send_response(
                    addr,
                    "ERROR",
                    {"message": "Unsupported message type"}
                )

        except Exception as error:
            print(
                f"Error processing message from {addr}: {error}"
            )

    def error_received(self, error):
        print(f"UDP coordinator error: {error}")


async def start_server(
    host="127.0.0.1",
    port=9999,
    dashboard_host="127.0.0.1",
    dashboard_port=8080
):
    loop = asyncio.get_running_loop()

    transport, protocol = await loop.create_datagram_endpoint(
        UDPServer,
        local_addr=(host, port)
    )

    dashboard = await start_dashboard(
        protocol,
        dashboard_host,
        dashboard_port
    )

    dashboard_address = (
        dashboard.sockets[0].getsockname()
        if dashboard.sockets
        else (dashboard_host, dashboard_port)
    )

    print(
        f"MeshWeaver dashboard available at "
        f"http://{dashboard_address[0]}:{dashboard_address[1]}"
    )

    try:
        await asyncio.Future()

    finally:
        dashboard.close()
        await dashboard.wait_closed()
        transport.close()


if __name__ == "__main__":
    try:
        asyncio.run(
            start_server(
                host=os.getenv(
                    "MESHWEAVER_SERVER_HOST",
                    "127.0.0.1"
                ),
                port=int(
                    os.getenv(
                        "MESHWEAVER_SERVER_PORT",
                        "9999"
                    )
                ),
                dashboard_host=os.getenv(
                    "MESHWEAVER_DASHBOARD_HOST",
                    "127.0.0.1"
                ),
                dashboard_port=int(
                    os.getenv(
                        "MESHWEAVER_DASHBOARD_PORT",
                        "8080"
                    )
                ),
            )
        )

    except KeyboardInterrupt:
        print("\nMeshWeaver coordinator stopped")
