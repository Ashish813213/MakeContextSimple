"""MakeContextSimple - Convert documents to semantic HTML for LLM context.

A lightweight Python utility for converting various file formats into
semantic HTML optimized for large language model consumption.
"""

from .base import HTMLConverter, HTMLResult, DEFAULT_FULL_STYLES, DEFAULT_MINIMAL_STYLES
from .builder import HTMLBuilder
from .core import MakeContextSimple
from .exceptions import (
    ConversionError,
    MakeContextError,
    MissingDependencyError,
    UnsupportedFormatError,
)

__version__ = "0.1.2"
__all__ = [
    "HTMLConverter",
    "HTMLResult",
    "HTMLBuilder",
    "MakeContextSimple",
    "ConversionError",
    "MakeContextError",
    "MissingDependencyError",
    "UnsupportedFormatError",
    "DEFAULT_FULL_STYLES",
    "DEFAULT_MINIMAL_STYLES",
]
