"""Firchy Metrics - Python SDK for Firchy Metrics."""

from .client import MetricsClient
from .exceptions import (
    AuthenticationError,
    ConnectionError,
    MetricsSDKError,
    ServerError,
    TimeoutError,
    ValidationError,
)
from .models import Metric

__version__ = "0.1.0"

__all__ = [
    "MetricsClient",
    "Metric",
    "MetricsSDKError",
    "ConnectionError",
    "AuthenticationError",
    "ValidationError",
    "TimeoutError",
    "ServerError",
]
