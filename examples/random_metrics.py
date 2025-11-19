"""Example that sends random metrics every second."""

import asyncio
import contextlib
import os
import random
import signal
import sys

from firchy_metrics import MetricsClient


async def main():
    # Load configuration from environment variables
    api_key = os.environ.get("METRICS_API_KEY")
    if not api_key:
        print("Error: METRICS_API_KEY environment variable is required")
        sys.exit(1)

    host = os.environ.get("METRICS_HOST")
    port = os.environ.get("METRICS_PORT")
    scheme = os.environ.get("METRICS_SCHEME")

    # Build client kwargs (only include if specified)
    client_kwargs = {"api_key": api_key}
    if host:
        client_kwargs["host"] = host
    if port:
        client_kwargs["port"] = int(port)
    if scheme:
        client_kwargs["scheme"] = scheme

    # Handle Ctrl+C gracefully
    stop_event = asyncio.Event()

    def signal_handler():
        print("\nStopping...")
        stop_event.set()

    loop = asyncio.get_event_loop()
    loop.add_signal_handler(signal.SIGINT, signal_handler)
    loop.add_signal_handler(signal.SIGTERM, signal_handler)

    async with MetricsClient(**client_kwargs) as client:
        print("Connected! Sending random metrics every second. Press Ctrl+C to stop.")

        counter = 0
        while not stop_event.is_set():
            counter += 1

            # Generate random metrics
            metrics = [
                {
                    "key": "random.cpu_usage",
                    "value": random.uniform(0, 100),
                    "tags": {"host": "demo-server", "core": "0"},
                },
                {
                    "key": "random.memory_usage",
                    "value": random.uniform(0, 100),
                    "tags": {"host": "demo-server"},
                },
                {
                    "key": "random.request_latency",
                    "value": random.uniform(10, 500),
                    "tags": {"endpoint": "/api/users", "method": "GET"},
                },
                {
                    "key": "random.counter",
                    "value": counter,
                    "tags": {"type": "increment"},
                },
            ]

            try:
                count = await client.send_metrics(metrics)
                print(f"[{counter}] Sent {count} metrics")
            except Exception as e:
                print(f"Error sending metrics: {e}")

            # Wait 1 second or until stop signal
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop_event.wait(), timeout=1.0)

    print(f"Done! Sent {counter} batches of metrics.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)
