"""Example showing manual connection management."""

import asyncio
import logging

from firchy_metrics import ConnectionError, MetricsClient, ServerError

# Enable logging to see connection events
logging.basicConfig(level=logging.INFO)


async def main():
    api_key = "your-api-key-here"

    # Create client
    client = MetricsClient(
        api_key=api_key,
        host="localhost",
        port=7777,
        timeout=10.0,
        auto_reconnect=True,
        max_reconnect_attempts=3,
    )

    try:
        # Manually connect
        await client.connect()
        print(f"Connected: {client.is_connected}")

        # Send metrics
        count = await client.send_metric("manual.test", 42.0)
        print(f"Sent metric, count: {count}")

    except ConnectionError as e:
        print(f"Connection failed: {e}")
    except ServerError as e:
        print(f"Server error: {e} (code: {e.code})")
    finally:
        # Always disconnect
        await client.disconnect()
        print(f"Disconnected: {not client.is_connected}")


if __name__ == "__main__":
    asyncio.run(main())
