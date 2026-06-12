"""Utility functions for MakeContextSimple."""

import mimetypes
import os
from typing import Optional, BinaryIO
from urllib.parse import urlparse


def guess_mimetype(
    file_stream: Optional[BinaryIO] = None,
    filename: Optional[str] = None,
    extension: Optional[str] = None,
) -> Optional[str]:
    """Guess MIME type from available information.
    
    Args:
        file_stream: File-like object to read from.
        filename: Original filename.
        extension: File extension.
    
    Returns:
        Guessed MIME type or None.
    """
    # Try extension first
    if extension:
        if not extension.startswith("."):
            extension = f".{extension}"
        mime, _ = mimetypes.guess_type(f"file{extension}", strict=False)
        if mime:
            return mime
    
    # Try filename
    if filename:
        mime, _ = mimetypes.guess_type(filename, strict=False)
        if mime:
            return mime
    
    return None


def get_extension(
    path: Optional[str] = None,
    filename: Optional[str] = None,
    mimetype: Optional[str] = None,
) -> Optional[str]:
    """Extract file extension from available information.
    
    Args:
        path: File path.
        filename: Original filename.
        mimetype: MIME type.
    
    Returns:
        File extension with dot (e.g., '.pdf') or None.
    """
    # Try path
    if path:
        ext = os.path.splitext(path)[1]
        if ext:
            return ext.lower()
    
    # Try filename
    if filename:
        ext = os.path.splitext(filename)[1]
        if ext:
            return ext.lower()
    
    # Guess from mimetype
    if mimetype:
        extensions = mimetypes.guess_all_extensions(mimetype, strict=False)
        if extensions:
            return extensions[0].lower()
    
    return None


def extract_filename_from_url(url: str) -> Optional[str]:
    """Extract filename from URL path.
    
    Args:
        url: URL string.
    
    Returns:
        Filename or None.
    """
    try:
        parsed = urlparse(url)
        path = parsed.path
        if path:
            filename = os.path.basename(path)
            if filename:
                return filename
    except Exception:
        pass
    return None


def normalize_path(path: str) -> str:
    """Normalize file path for consistent handling.
    
    Args:
        path: File path string.
    
    Returns:
        Normalized absolute path.
    """
    return os.path.abspath(os.path.normpath(path))


def read_stream_bytes(stream: BinaryIO, max_bytes: Optional[int] = None) -> bytes:
    """Read bytes from stream, optionally limiting size.
    
    Args:
        stream: Binary stream to read.
        max_bytes: Maximum bytes to read. None for entire stream.
    
    Returns:
        Bytes read from stream.
    """
    current_pos = stream.tell()
    try:
        if max_bytes:
            return stream.read(max_bytes)
        else:
            return stream.read()
    finally:
        stream.seek(current_pos)


def truncate_text(text: str, max_length: int = 1000, suffix: str = "...") -> str:
    """Truncate text to maximum length with suffix.
    
    Args:
        text: Text to truncate.
        max_length: Maximum character length.
        suffix: Suffix to append if truncated.
    
    Returns:
        Truncated text.
    """
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix
