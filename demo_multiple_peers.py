
import asyncio
from datetime import datetime, timezone

from networking.client import send_message


async def main():

    peers = [
        {
            "node_id": "node_02",
            "cpu_usage": 20,
            "total_ram": 8192,
            "used_ram": 2048,
            "available_ram": 6144
        },
        {
            "node_id": "node_03",
            "cpu_usage": 55,
            "total_ram": 8192,
            "used_ram": 4096,
            "available_ram": 4096
        },
        {
            "node_id": "node_04",
            "cpu_usage": 92,
            "total_ram": 8192,
            "used_ram": 2048,
            "available_ram": 6144
        }
    ]

    for peer in peers:

        peer["timestamp"] = datetime.now(
            timezone.utc
        ).isoformat()

        print(f"\nSending report for {peer['node_id']}")

        response = await send_message(
            peer_host="127.0.0.1",
            peer_port=9999,
            sender_id=peer["node_id"],
            message_type="RESOURCE_UPDATE",
            payload=peer
        )

        print("Acknowledgement:", response)


if __name__ == "__main__":
    asyncio.run(main())
