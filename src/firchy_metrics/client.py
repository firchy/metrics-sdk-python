"""Main client for the Metrics SDK."""

import asyncio
import contextlib
import json
import logging
import uuid
from datetime import datetime
from typing import Any

import websockets
from websockets.asyncio.client import ClientConnection

from .constants import (
    DEFAULT_HOST,
    DEFAULT_MAX_RECONNECT_ATTEMPTS,
    DEFAULT_PORT,
    DEFAULT_RECONNECT_DELAY,
    DEFAULT_SCHEME,
    DEFAULT_TIMEOUT,
    MESSAGE_TYPE_ACK,
    MESSAGE_TYPE_ERROR,
)
from .exceptions import (
    AuthenticationError,
    ConnectionError,
    ServerError,
    ValidationError,
)
from .exceptions import (
    TimeoutError as SDKTimeoutError,
)
from .models import AckMessage, ErrorMessage, IngestMessage, Metric

logger = logging.getLogger(__name__)


class MetricsClient:
    """Async client for sending metrics via WebSocket."""

    def __init__(
        self,
        api_key: str,
        host: str = DEFAULT_HOST,
        port: int = DEFAULT_PORT,
        scheme: str = DEFAULT_SCHEME,
        timeout: float = DEFAULT_TIMEOUT,
        auto_reconnect: bool = True,
        max_reconnect_attempts: int = DEFAULT_MAX_RECONNECT_ATTEMPTS,
        reconnect_delay: float = DEFAULT_RECONNECT_DELAY,
    ):
        """
        Initialize the metrics client.

        Args:
            api_key: API key for authentication
            host: Server host (default: localhost)
            port: Server port (default: 7777)
            scheme: WebSocket scheme (ws or wss, default: ws)
            timeout: Timeout for operations in seconds (default: 10)
            auto_reconnect: Whether to automatically reconnect on connection loss
            max_reconnect_attempts: Maximum number of reconnection attempts
            reconnect_delay: Delay between reconnection attempts in seconds
        """
        self.api_key = api_key
        self.host = host
        self.port = port
        self.scheme = scheme
        self.timeout = timeout
        self.auto_reconnect = auto_reconnect
        self.max_reconnect_attempts = max_reconnect_attempts
        self.reconnect_delay = reconnect_delay

        self._ws: ClientConnection | None = None
        self._pending_acks: dict[str, asyncio.Future] = {}
        self._receive_task: asyncio.Task | None = None
        self._connected = False
        self._reconnect_attempts = 0

    @property
    def url(self) -> str:
        """Get the WebSocket URL."""
        return f"{self.scheme}://{self.host}:{self.port}/api/v1/ws?api_key={self.api_key}"

    @property
    def is_connected(self) -> bool:
        """Check if the client is connected."""
        return self._connected and self._ws is not None

    async def connect(self) -> None:
        """
        Connect to the WebSocket server.

        Raises:
            ConnectionError: If connection fails
            AuthenticationError: If API key is invalid
        """
        try:
            self._ws = await asyncio.wait_for(
                websockets.connect(self.url),
                timeout=self.timeout,
            )
            self._connected = True
            self._reconnect_attempts = 0

            # Start receiving messages
            self._receive_task = asyncio.create_task(self._receive_messages())

            logger.info(f"Connected to {self.host}:{self.port}")

        except TimeoutError as e:
            raise ConnectionError(f"Connection timed out: {e}") from e  # noqa: N818
        except websockets.exceptions.InvalidStatusCode as e:
            if e.status_code == 401:
                raise AuthenticationError("Invalid API key") from e
            raise ConnectionError(f"Connection failed with status {e.status_code}") from e
        except Exception as e:
            raise ConnectionError(f"Failed to connect: {e}") from e

    async def disconnect(self) -> None:
        """Disconnect from the WebSocket server."""
        self._connected = False

        if self._receive_task:
            self._receive_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._receive_task
            self._receive_task = None

        if self._ws:
            await self._ws.close()
            self._ws = None

        # Cancel all pending acks
        for future in self._pending_acks.values():
            if not future.done():
                future.cancel()
        self._pending_acks.clear()

        logger.info("Disconnected")

    async def _receive_messages(self) -> None:
        """Background task to receive and process messages."""
        if not self._ws:
            return

        try:
            async for message in self._ws:
                # Handle JSONL format (multiple JSON objects separated by newlines)
                lines = message.strip().split("\n") if isinstance(message, str) else [message]

                for line in lines:
                    if not line.strip():
                        continue

                    try:
                        data = json.loads(line)
                        self._process_message(data)
                    except json.JSONDecodeError as e:
                        logger.error(f"Failed to parse message: {e}")
                    except Exception as e:
                        logger.error(f"Error processing message: {e}")

        except websockets.exceptions.ConnectionClosed:
            self._connected = False
            if self.auto_reconnect:
                await self._handle_reconnect()

    def _process_message(self, data: dict) -> None:
        """Process a single parsed message."""
        msg_type = data.get("type")

        if msg_type == MESSAGE_TYPE_ACK:
            ack = AckMessage(**data)
            if ack.id in self._pending_acks:
                self._pending_acks[ack.id].set_result(ack)
        elif msg_type == MESSAGE_TYPE_ERROR:
            error = ErrorMessage(**data)
            if error.id in self._pending_acks:
                self._pending_acks[error.id].set_exception(ServerError(error.error, error.code))
            else:
                logger.error(f"Server error: {error.error} (code: {error.code})")
        else:
            logger.debug(f"Received message: {data}")

    async def _handle_reconnect(self) -> None:
        """Handle reconnection logic."""
        while self._reconnect_attempts < self.max_reconnect_attempts:
            self._reconnect_attempts += 1
            attempts = self._reconnect_attempts
            max_attempts = self.max_reconnect_attempts
            logger.info(f"Attempting to reconnect ({attempts}/{max_attempts})")

            await asyncio.sleep(self.reconnect_delay * self._reconnect_attempts)

            try:
                await self.connect()
                return
            except Exception as e:
                logger.error(f"Reconnection failed: {e}")

        logger.error("Max reconnection attempts reached")

    async def send_metric(
        self,
        key: str,
        value: float,
        tags: dict[str, str] | None = None,
        timestamp: datetime | None = None,
    ) -> int:
        """
        Send a single metric to the server.

        Args:
            key: Metric key/name
            value: Metric value
            tags: Optional tags
            timestamp: Optional timestamp

        Returns:
            Number of metrics successfully ingested (1)

        Raises:
            ConnectionError: If not connected
            ValidationError: If metric validation fails
            ServerError: If server returns an error
            TimeoutError: If operation times out
        """
        metric = Metric(key=key, value=value, tags=tags, timestamp=timestamp)
        return await self.send_metrics([metric])

    async def send_metrics(self, metrics: list[Metric | dict[str, Any]]) -> int:
        """
        Send multiple metrics to the server.

        Args:
            metrics: List of Metric objects or dictionaries

        Returns:
            Number of metrics successfully ingested

        Raises:
            ConnectionError: If not connected
            ValidationError: If metric validation fails
            ServerError: If server returns an error
            TimeoutError: If operation times out
        """
        if not self.is_connected:
            raise ConnectionError("Not connected to server")

        if not metrics:
            raise ValidationError("No metrics provided")

        # Convert to Metric objects if necessary
        metric_objects = []
        for m in metrics:
            if isinstance(m, dict):
                metric_objects.append(Metric(**m))
            else:
                metric_objects.append(m)

        # Create message
        msg_id = str(uuid.uuid4())
        message = IngestMessage(
            id=msg_id,
            metrics=[m.to_ingest_dict() for m in metric_objects],
        )

        # Create future for ack
        future: asyncio.Future = asyncio.Future()
        self._pending_acks[msg_id] = future

        try:
            # Send message
            await self._ws.send(message.model_dump_json())

            # Wait for ack
            try:
                ack = await asyncio.wait_for(future, timeout=self.timeout)
                return ack.count
            except TimeoutError as e:
                raise SDKTimeoutError(f"Timeout waiting for acknowledgment: {e}") from e

        finally:
            self._pending_acks.pop(msg_id, None)

    async def __aenter__(self) -> "MetricsClient":
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        await self.disconnect()
