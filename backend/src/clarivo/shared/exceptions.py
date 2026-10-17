class ApplicationError(Exception):
    """Base exception for expected application failures."""


class ResourceNotFoundError(ApplicationError):
    """Raised when a requested resource does not exist."""


class ResourceConflictError(ApplicationError):
    """Raised when a requested state transition is invalid."""

