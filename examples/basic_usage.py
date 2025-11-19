"""Basic usage example for the Metrics SDK."""

import asyncio
from datetime import datetime

from firchy_metrics import Metric, MetricsClient


async def main():
    # Create client with API key
    api_key = "your-api-key-here"

    # Using context manager (recommended)
    async with MetricsClient(api_key=api_key, host="localhost", port=7777) as client:
        # Send a single metric
        count = await client.send_metric(
            key="user.signups",
            value=1,
            tags={"region": "asia", "plan": "pro"},
        )
        print(f"Sent 1 metric, server acknowledged {count}")

        # Send multiple metrics at once (batch)
        metrics = [
            {"key": "cpu.usage", "value": 65.5, "tags": {"host": "server-1"}},
            {"key": "memory.usage", "value": 78.2, "tags": {"host": "server-1"}},
            {"key": "disk.usage", "value": 45.0, "tags": {"host": "server-1"}},
        ]
        count = await client.send_metrics(metrics)
        print(f"Sent 3 metrics, server acknowledged {count}")

        # Send metric with timestamp
        count = await client.send_metric(
            key="api.latency",
            value=123.45,
            tags={"endpoint": "/api/users"},
            timestamp=datetime.now(),
        )
        print(f"Sent 1 metric with timestamp, server acknowledged {count}")

        # Using Metric objects
        metric = Metric(
            key="orders.total",
            value=99.99,
            tags={"currency": "USD"},
        )
        count = await client.send_metrics([metric])
        print(f"Sent Metric object, server acknowledged {count}")


if __name__ == "__main__":
    asyncio.run(main())
