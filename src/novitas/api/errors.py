"""Standardized error classes for the Novitas API.

All API errors should inherit from NovitasError for consistent error handling
and structured error responses.
"""

from typing import Any


class NovitasError(Exception):
    """Base exception for all Novitas API errors."""

    def __init__(
        self,
        message: str,
        status_code: int = 500,
        error_code: str = "INTERNAL_ERROR",
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details or {}
        super().__init__(message)


class AuthenticationError(NovitasError):
    """Raised when authentication fails."""

    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(message, 401, "AUTH_ERROR")


class AuthorizationError(NovitasError):
    """Raised when user lacks permission for an action."""

    def __init__(self, message: str = "Permission denied") -> None:
        super().__init__(message, 403, "FORBIDDEN")


class NotFoundError(NovitasError):
    """Raised when a requested resource is not found."""

    def __init__(self, resource: str, identifier: str) -> None:
        super().__init__(
            f"{resource} not found: {identifier}",
            404,
            "NOT_FOUND",
            {"resource": resource, "identifier": identifier}
        )


class ValidationError(NovitasError):
    """Raised when input validation fails."""

    def __init__(self, message: str, field: str | None = None) -> None:
        details = {"field": field} if field else {}
        super().__init__(message, 422, "VALIDATION_ERROR", details)


class DatabaseError(NovitasError):
    """Raised when a database operation fails."""

    def __init__(self, message: str = "Database operation failed") -> None:
        super().__init__(message, 500, "DATABASE_ERROR")


class LLMError(NovitasError):
    """Raised when the LLM service is unavailable or fails."""

    def __init__(self, message: str = "LLM service unavailable") -> None:
        super().__init__(message, 503, "LLM_ERROR")


class RateLimitError(NovitasError):
    """Raised when rate limits are exceeded."""

    def __init__(self, message: str = "Rate limit exceeded") -> None:
        super().__init__(message, 429, "RATE_LIMIT_ERROR")


class ExternalServiceError(NovitasError):
    """Raised when an external service (NPI registry, etc.) fails."""

    def __init__(
        self,
        service: str,
        message: str = "External service unavailable"
    ) -> None:
        super().__init__(
            message,
            502,
            "EXTERNAL_SERVICE_ERROR",
            {"service": service}
        )
