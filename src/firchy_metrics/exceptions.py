"""Custom exceptions for the Metrics SDK."""


class MetricsSDKError(Exception):
    """Base exception for Metrics SDK errors."""

    pass


class ConnectionError(MetricsSDKError):
    """Raised when connection to the server fails."""

    pass


class AuthenticationError(MetricsSDKError):
    """Raised when authentication fails (invalid API key)."""

    pass


class ValidationError(MetricsSDKError):
    """Raised when metric validation fails."""

    pass


class TimeoutError(MetricsSDKError):
    """Raised when an operation times out."""

    pass


class ServerError(MetricsSDKError):
    """Raised when the server returns an error."""

    def __init__(self, message: str, code: str | None = None):
        super().__init__(message)
        self.code = code
