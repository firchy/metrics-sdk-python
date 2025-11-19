# Firchy Metrics SDK for Python

Python SDK for Firchy Metrics.

## Installation

```bash
# Using uv
uv add firchy-metrics

# Using pip
pip install firchy-metrics
```

## Quick Start

```python
import asyncio
from firchy_metrics import MetricsClient

async def main():
    async with MetricsClient(api_key="your-api-key") as client:
        # Send a single metric
        await client.send_metric(
            key="user.signups",
            value=1,
            tags={"region": "asia"}
        )

        # Send multiple metrics (batch)
        await client.send_metrics([
            {"key": "cpu.usage", "value": 65.5},
            {"key": "memory.usage", "value": 78.2},
        ])

asyncio.run(main())
```

## Features

- Async/await support
- Automatic reconnection
- Batch metric sending
- Type hints with Pydantic models
- Comprehensive error handling

## API Reference

### MetricsClient

```python
client = MetricsClient(
    api_key: str,              # Required: API key for authentication
    host: str = "api.firchy.com",  # Server host
    port: int = 443,           # Server port
    scheme: str = "wss",       # WebSocket scheme (ws or wss)
    timeout: float = 10.0,     # Operation timeout in seconds
    auto_reconnect: bool = True,  # Auto reconnect on disconnect
    max_reconnect_attempts: int = 5,  # Max reconnection attempts
    reconnect_delay: float = 1.0,     # Delay between reconnections
)
```

#### Methods

- `await connect()` - Connect to server
- `await disconnect()` - Disconnect from server
- `await send_metric(key, value, tags=None, timestamp=None)` - Send single metric
- `await send_metrics(metrics)` - Send multiple metrics

### Metric

```python
from firchy_metrics import Metric

metric = Metric(
    key="test.metric",      # Metric name
    value=42.5,             # Metric value
    tags={"env": "prod"},   # Optional tags
    timestamp=datetime.now(), # Optional timestamp
)
```

## Error Handling

```python
from firchy_metrics import (
    MetricsClient,
    ConnectionError,
    AuthenticationError,
    ValidationError,
    ServerError,
    TimeoutError,
)

try:
    async with MetricsClient(api_key="invalid") as client:
        await client.send_metric("test", 1.0)
except AuthenticationError:
    print("Invalid API key")
except ConnectionError:
    print("Connection failed")
except ValidationError:
    print("Invalid metric data")
except ServerError as e:
    print(f"Server error: {e} (code: {e.code})")
except TimeoutError:
    print("Operation timed out")
```

## Development

```bash
# Install dependencies
uv sync

# Run tests
uv run pytest

# Run linter
uv run ruff check src tests

# Format code
uv run ruff format src tests
```

## License

MIT
