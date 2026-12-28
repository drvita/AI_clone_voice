"""Framework-agnostic domain exceptions for the services layer."""

from __future__ import annotations


class ServiceError(Exception):
    """Base error for business logic failures."""


class ValidationError(ServiceError):
    """Raised when caller input violates domain or format rules."""


class NotFoundError(ServiceError):
    """Raised when a requested voice or generated audio asset does not exist."""


class ConflictError(ServiceError):
    """Raised when attempting to create a resource that already exists."""
