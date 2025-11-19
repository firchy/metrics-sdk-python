"""Data models for the Metrics SDK."""

from datetime import datetime

from pydantic import BaseModel, Field

from .constants import MESSAGE_TYPE_ACK, MESSAGE_TYPE_ERROR, MESSAGE_TYPE_INGEST


class Metric(BaseModel):
    """A single metric to be sent to the server."""

    key: str = Field(..., description="Metric key/name")
    value: float = Field(..., description="Metric value")
    tags: dict[str, str] | None = Field(default=None, description="Optional tags")
    timestamp: datetime | None = Field(
        default=None, description="Optional timestamp (server uses current time if not provided)"
    )

    def to_ingest_dict(self) -> dict:
        """Convert to dictionary format for ingestion."""
        data: dict = {
            "key": self.key,
            "value": self.value,
        }
        if self.tags:
            data["tags"] = self.tags
        if self.timestamp:
            data["timestamp"] = self.timestamp.isoformat()
        return data


class IngestMessage(BaseModel):
    """Message sent to server for metric ingestion."""

    type: str = Field(default=MESSAGE_TYPE_INGEST)
    id: str = Field(..., description="Unique message ID for ACK correlation")
    metrics: list[dict] = Field(..., description="List of metrics to ingest")


class AckMessage(BaseModel):
    """Acknowledgment message from server."""

    type: str = Field(default=MESSAGE_TYPE_ACK)
    id: str = Field(..., description="Correlates to IngestMessage.id")
    success: bool = Field(..., description="Whether ingestion was successful")
    count: int = Field(..., description="Number of metrics successfully ingested")


class ErrorMessage(BaseModel):
    """Error message from server."""

    type: str = Field(default=MESSAGE_TYPE_ERROR)
    id: str = Field(default="", description="Correlates to IngestMessage.id (if applicable)")
    error: str = Field(..., description="Human-readable error message")
    code: str = Field(..., description="Machine-readable error code")
