"""Custom error classes for the application."""
from __future__ import annotations


class AppError(Exception):
    """Base application error."""
    pass


class ValidationError(AppError):
    """Validation error for input data."""
    pass


class DataNotFound(AppError):
    """Data not found error."""
    pass


class ModelNotReady(AppError):
    """Model is not ready for inference."""
    pass


class OptionalDependencyMissing(AppError):
    """Optional dependency is not installed."""
    
    def __init__(self, package_name: str, install_command: str):
        self.package_name = package_name
        self.install_command = install_command
        super().__init__(
            f"Optional dependency '{package_name}' is not installed. "
            f"Install it with: {install_command}"
        )


class ComputeTimeout(AppError):
    """Computation timed out."""
    pass


class CacheError(AppError):
    """Cache operation error."""
    pass
