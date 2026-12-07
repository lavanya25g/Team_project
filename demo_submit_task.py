"""Submit a small authenticated demo task through the resource-aware broker."""

import asyncio
import os

from execution.remote_task import submit_task


def calculate_total(price: float, quantity: int, discount: float = 0.0) -> float:
    return round(price * quantity * (1 - discount), 2)


async def main():
    secret = os.getenv("MESHWEAVER_SHARED_SECRET")
    if not secret:
        raise RuntimeError("Set MESHWEAVER_SHARED_SECRET in this terminal first.")
    result = await submit_task(
        peer_host=os.getenv("MESHWEAVER_COORDINATOR_HOST", "127.0.0.1"),
        peer_port=int(os.getenv("MESHWEAVER_COORDINATOR_PORT", "9999")),
        sender_id="demo-client",
        function=calculate_total,
        args=(125.50, 3),
        kwargs={"discount": 0.10},
        shared_secret=secret,
    )
    print("Broker returned result:", result)


if __name__ == "__main__":
    asyncio.run(main())
