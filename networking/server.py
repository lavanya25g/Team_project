
import asyncio

from networking.protocol import (
    decode_message,
    create_message,
    encode_message
)
from scheduling.resource_scheduler import ResourceScheduler
from dht.dht import DHT


class UDPServer(asyncio.DatagramProtocol):

    def __init__(self):
        self.transport = None
        self.scheduler = ResourceScheduler()
        self.dht = DHT()

    def connection_made(self, transport):
        self.transport = transport
        address = transport.get_extra_info("sockname")
        print(f"MeshWeaver UDP Server running at {address}")

    def get_peer_address(self, addr):
        return f"{addr[0]}:{addr[1]}"

    def send_response(self, addr, message_type, payload):
        response = create_message(
            sender_id="server",
            message_type=message_type,
            payload=payload
        )

        self.transport.sendto(
            encode_message(response),
            addr
        )

    def register_peer(self, addr, node_id):
        address = self.get_peer_address(addr)

        # Reuse an existing peer identity for the same node.
        for peer in self.dht.get_all_peer_details():
            if peer["node_id"] == node_id:
                peer_id = peer["peer_id"]
                self.dht.peers[peer_id] = address
                return peer_id

        peer_id = self.dht.register_peer(address)

        if peer_id is not None:
            self.dht.associate_node(peer_id, node_id)

        return peer_id

    def handle_ping(self, addr):
        self.send_response(
            addr,
            "PONG",
            {"status": "alive"}
        )

    def handle_peer_register(self, message, addr):
        payload = message.get("payload", {})
        node_id = payload.get("node_id")

        if not isinstance(node_id, str) or not node_id.strip():
            self.send_response(
                addr,
                "PEER_REGISTER_ACK",
                {"status": "rejected"}
            )
            return

        peer_id = self.register_peer(addr, node_id)

        self.send_response(
            addr,
            "PEER_REGISTER_ACK",
            {
                "status": "registered" if peer_id else "rejected",
                "peer_id": peer_id,
                "node_id": node_id
            }
        )

    def handle_peer_list(self, addr):
        self.send_response(
            addr,
            "PEER_LIST_RESPONSE",
            {"peers": self.dht.get_all_peer_details()}
        )

    def handle_peer_lookup(self, message, addr):
        payload = message.get("payload", {})
        peer_id = payload.get("peer_id")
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
            peer_id = self.register_peer(addr, node_id)

            print("\nResource Update Stored Successfully:")

            for key, value in resource_report.items():
                print(f"{key}: {value}")

            print("\nRegistered Peers:")

            for peer in self.dht.get_all_peer_details():
                print(peer)

            print("\nCurrent Peer Ranking:")

            ranked_peers = self.scheduler.rank_peers()

            if ranked_peers:
                for peer in ranked_peers:
                    print(
                        f"Peer: {peer['node_id']} | "
                        f"CPU: {peer['cpu_usage']}% | "
                        f"Available RAM: {peer['available_ram']} MB | "
                        f"Score: {peer['score']}"
                    )
            else:
                print("No eligible peers currently available.")

        else:
            print("\nInvalid resource report rejected.")

        self.send_response(
            addr,
            "RESOURCE_ACK",
            {
                "status": "received" if accepted else "rejected",
                "node_id": resource_report.get("node_id"),
                "peer_id": peer_id
            }
        )

    def datagram_received(self, data, addr):
        try:
            message = decode_message(data)

            if not isinstance(message, dict):
                raise ValueError("Message must be a JSON object")

            print(f"\nReceived from {addr}: {message}")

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

            else:
                self.send_response(
                    addr,
                    "ERROR",
                    {"message": "Unsupported message type"}
                )

        except Exception as error:
            print(f"Error processing message: {error}")

    def error_received(self, error):
        print(f"UDP server error: {error}")


async def start_server(host="127.0.0.1", port=9999):
    loop = asyncio.get_running_loop()

    transport, protocol = await loop.create_datagram_endpoint(
        UDPServer,
        local_addr=(host, port)
    )

    try:
        await asyncio.Future()
    finally:
        transport.close()


if __name__ == "__main__":
    try:
        asyncio.run(start_server())
    except KeyboardInterrupt:
        print("\nMeshWeaver UDP Server stopped")
