"""Custom exceptions for MakeContextSimple."""

from typing import Optional


class MakeContextError(Exception):
    """Base exception for MakeContextSimple errors."""
    pass


class ConversionError(MakeContextError):
    """Raised when document conversion fails."""
    
    def __init__(
        self,
        message: str = "Failed to convert document",
        source_type: Optional[str] = None,
        original_exception: Optional[Exception] = None,
    ):
        self.source_type = source_type
        self.original_exception = original_exception
        super().__init__(message)


class UnsupportedFormatError(MakeContextError):
    """Raised when the file format is not supported."""
    
    def __init__(
        self,
        message: str = "Unsupported file format",
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
    ):
        self.mimetype = mimetype
        self.extension = extension
        super().__init__(message)


class MissingDependencyError(MakeContextError):
    """Raised when a required dependency is not installed."""
    
    def __init__(
        self,
        message: str = "Missing required dependency",
        package: Optional[str] = None,
        converter: Optional[str] = None,
    ):
        self.package = package
        self.converter = converter
        super().__init__(message)
