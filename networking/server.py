
import asyncio

from networking.protocol import (
    decode_message,
    create_message,
    encode_message
)
from scheduling.resource_scheduler import ResourceScheduler


class UDPServer(asyncio.DatagramProtocol):

    def __init__(self):
        self.transport = None
        self.scheduler = ResourceScheduler()

    def connection_made(self, transport):
        self.transport = transport
        address = transport.get_extra_info("sockname")

        print(f"MeshWeaver UDP Server running at {address}")

    def datagram_received(self, data, addr):

        try:
            message = decode_message(data)

            print(f"Received from {addr}: {message}")

            message_type = message.get("message_type")

            if message_type == "PING":

                response = create_message(
                    sender_id="server",
                    message_type="PONG",
                    payload={"status": "alive"}
                )

                self.transport.sendto(
                    encode_message(response), addr
                )

            elif message_type == "RESOURCE_UPDATE":

                resource_report = message.get("payload", {})

                accepted = self.scheduler.update_resource_report(
                    resource_report
                )

                if accepted:

                    print("\nResource Update Stored Successfully:")

                    for key, value in resource_report.items():
                        print(f"{key}: {value}")

                    print("\nCurrent Peer Ranking:")

                    ranked_peers = self.scheduler.rank_peers()

                    if ranked_peers:
                        for peer in ranked_peers:
                            print(
                                f"Peer: {peer['node_id']} | "
                                f"CPU: {peer['cpu_usage']}% | "
                                f"Available RAM: "
                                f"{peer['available_ram']} MB | "
                                f"Score: {peer['score']}"
                            )
                    else:
                        print("No eligible peers currently available.")

                else:
                    print("\nInvalid resource report rejected.")

                response = create_message(
                    sender_id="server",
                    message_type="RESOURCE_ACK",
                    payload={
                        "status": (
                            "received" if accepted else "rejected"
                        ),
                        "node_id": resource_report.get("node_id")
                    }
                )

                self.transport.sendto(
                    encode_message(response), addr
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
