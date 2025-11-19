"""Tests for the MetricsClient."""

import pytest

from firchy_metrics import Metric, MetricsClient, ValidationError
from firchy_metrics.constants import DEFAULT_HOST, DEFAULT_PORT, DEFAULT_SCHEME


class TestMetricsClient:
    """Tests for MetricsClient initialization and properties."""

    def test_init_default_values(self):
        """Test client initialization with default values."""
        client = MetricsClient(api_key="test-key")

        assert client.api_key == "test-key"
        assert client.host == DEFAULT_HOST
        assert client.port == DEFAULT_PORT
        assert client.scheme == DEFAULT_SCHEME
        assert client.auto_reconnect is True
        assert client.is_connected is False

    def test_init_custom_values(self):
        """Test client initialization with custom values."""
        client = MetricsClient(
            api_key="test-key",
            host="example.com",
            port=8080,
            scheme="wss",
            timeout=30.0,
            auto_reconnect=False,
        )

        assert client.host == "example.com"
        assert client.port == 8080
        assert client.scheme == "wss"
        assert client.timeout == 30.0
        assert client.auto_reconnect is False

    def test_url_property(self):
        """Test URL construction."""
        client = MetricsClient(api_key="test-key", host="example.com", port=8080, scheme="ws")
        expected_url = "ws://example.com:8080/api/v1/ws?api_key=test-key"
        assert client.url == expected_url

    def test_url_property_with_wss(self):
        """Test URL construction with wss scheme."""
        client = MetricsClient(api_key="test-key", host="example.com", port=443, scheme="wss")
        expected_url = "wss://example.com:443/api/v1/ws?api_key=test-key"
        assert client.url == expected_url


class TestMetric:
    """Tests for the Metric model."""

    def test_metric_basic(self):
        """Test basic metric creation."""
        metric = Metric(key="test.metric", value=42.5)

        assert metric.key == "test.metric"
        assert metric.value == 42.5
        assert metric.tags is None
        assert metric.timestamp is None

    def test_metric_with_tags(self):
        """Test metric creation with tags."""
        metric = Metric(key="test.metric", value=100, tags={"region": "us-west", "env": "prod"})

        assert metric.tags == {"region": "us-west", "env": "prod"}

    def test_metric_to_ingest_dict_basic(self):
        """Test conversion to ingest dictionary."""
        metric = Metric(key="test.metric", value=42.5)
        result = metric.to_ingest_dict()

        assert result == {"key": "test.metric", "value": 42.5}

    def test_metric_to_ingest_dict_with_tags(self):
        """Test conversion to ingest dictionary with tags."""
        metric = Metric(key="test.metric", value=42.5, tags={"env": "test"})
        result = metric.to_ingest_dict()

        assert result == {"key": "test.metric", "value": 42.5, "tags": {"env": "test"}}


class TestClientValidation:
    """Tests for client input validation."""

    @pytest.mark.asyncio
    async def test_send_metrics_empty_list(self):
        """Test that sending empty metrics list raises ValidationError."""
        client = MetricsClient(api_key="test-key")
        # Manually set connected state for testing validation
        client._connected = True
        client._ws = True  # Mock websocket

        with pytest.raises(ValidationError, match="No metrics provided"):
            await client.send_metrics([])

    @pytest.mark.asyncio
    async def test_send_metrics_not_connected(self):
        """Test that sending metrics when not connected raises ConnectionError."""
        from firchy_metrics import ConnectionError

        client = MetricsClient(api_key="test-key")

        with pytest.raises(ConnectionError, match="Not connected"):
            await client.send_metric("test", 42.0)
