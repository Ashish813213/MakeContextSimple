"""Core orchestrator for MakeContextSimple."""

import io
from pathlib import Path
from typing import Any, BinaryIO, Optional, Union

import requests

from .base import HTMLConverter, HTMLResult
from .exceptions import ConversionError, UnsupportedFormatError
from .utils import get_extension, guess_mimetype


class MakeContextSimple:
    """Main converter class that orchestrates document to HTML conversion.
    
    Usage:
        converter = MakeContextSimple()
        result = converter.convert("document.pdf")
        print(result.to_full_document())
        
        # Or save directly
        converter.convert_to_file("document.pdf", "output.html")
    """
    
    def __init__(self, *, enable_plugins: bool = False):
        """Initialize the converter.
        
        Args:
            enable_plugins: Whether to load third-party plugins.
        """
        self._converters: list[tuple[float, HTMLConverter]] = []
        self._register_builtins()
        
        if enable_plugins:
            self._load_plugins()
    
    def _register_builtins(self) -> None:
        """Register built-in format converters."""
        from .converters import (
            CSVConverter,
            HTMLConverter_Builtin,
            ImageConverter,
            JSONConverter,
            MarkdownConverter,
            PDFConverter,
            PlainTextConverter,
            PPTXConverter,
            DOCXConverter,
            XLSXConverter,
            XMLConverter,
        )
        
        # Register with priorities (lower = higher priority, tried first)
        # Specific formats get priority 0, generic get 10
        self._converters = [
            (0, PDFConverter()),
            (0, DOCXConverter()),
            (0, PPTXConverter()),
            (0, XLSXConverter()),
            (0, ImageConverter()),
            (0, CSVConverter()),
            (0, JSONConverter()),
            (0, XMLConverter()),
            (10, HTMLConverter_Builtin()),
            (10, MarkdownConverter()),
            (10, PlainTextConverter()),
        ]
    
    def _load_plugins(self) -> None:
        """Load third-party plugins via entry points."""
        try:
            from importlib.metadata import entry_points
            
            for entry_point in entry_points(group="makecontextsimple.plugin"):
                try:
                    plugin = entry_point.load()
                    if hasattr(plugin, "register"):
                        plugin.register(self)
                except Exception as e:
                    import warnings
                    warnings.warn(f"Failed to load plugin {entry_point.name}: {e}")
        except Exception:
            pass
    
    def register_converter(
        self,
        converter: HTMLConverter,
        priority: float = 0,
    ) -> None:
        """Register a custom converter.
        
        Args:
            converter: The converter instance.
            priority: Priority (lower = higher priority).
        """
        self._converters.insert(0, (priority, converter))
    
    def convert(
        self,
        source: Union[str, Path, BinaryIO, requests.Response],
        *,
        filename: Optional[str] = None,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> HTMLResult:
        """Convert a document to HTML.
        
        Args:
            source: Input source - file path, URL, stream, or Response object.
            filename: Optional filename hint.
            mimetype: Optional MIME type hint.
            extension: Optional file extension hint.
            **kwargs: Additional arguments passed to converters.
        
        Returns:
            HTMLResult with converted content.
        
        Raises:
            UnsupportedFormatError: If no converter can handle the input.
            ConversionError: If conversion fails.
        """
        # Prepare stream and metadata
        if isinstance(source, (str, Path)):
            return self._convert_path(source, mimetype=mimetype, extension=extension, **kwargs)
        elif isinstance(source, requests.Response):
            return self._convert_response(source, mimetype=mimetype, extension=extension, **kwargs)
        elif hasattr(source, "read") and callable(source.read):
            return self._convert_stream(
                source, filename=filename, mimetype=mimetype, extension=extension, **kwargs
            )
        else:
            raise UnsupportedFormatError(f"Unsupported source type: {type(source)}")
    
    def _convert_path(
        self,
        path: Union[str, Path],
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> HTMLResult:
        """Convert a local file."""
        path = Path(path)
        if not path.exists():
            raise ConversionError(f"File not found: {path}")
        
        # Get metadata from path
        if extension is None:
            extension = path.suffix
        if mimetype is None:
            mimetype = guess_mimetype(extension=extension)
        
        with open(path, "rb") as f:
            result = self._convert_stream(
                f,
                filename=path.name,
                mimetype=mimetype,
                extension=extension,
                source_path=str(path),
                **kwargs,
            )
        
        return result
    
    def _convert_response(
        self,
        response: requests.Response,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> HTMLResult:
        """Convert a requests.Response object."""
        # Extract metadata from response
        if mimetype is None:
            content_type = response.headers.get("Content-Type", "")
            mimetype = content_type.split(";")[0].strip() or None
        
        filename = None
        content_disposition = response.headers.get("Content-Disposition", "")
        if "filename=" in content_disposition:
            filename = content_disposition.split("filename=")[-1].strip("\"'")
        
        if extension is None and filename:
            extension = get_extension(filename=filename)
        
        # Create stream from response content
        stream = io.BytesIO(response.content)
        
        return self._convert_stream(
            stream,
            filename=filename,
            mimetype=mimetype,
            extension=extension,
            source_path=response.url,
            **kwargs,
        )
    
    def _convert_stream(
        self,
        stream: BinaryIO,
        filename: Optional[str] = None,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        source_path: Optional[str] = None,
        **kwargs: Any,
    ) -> HTMLResult:
        """Convert a binary stream."""
        # Try to find a converter
        for priority, converter in sorted(self._converters, key=lambda x: x[0]):
            try:
                if converter.accepts(stream, mimetype=mimetype, extension=extension, **kwargs):
                    # Reset stream position before conversion
                    stream.seek(0)
                    result = converter.convert(
                        stream, mimetype=mimetype, extension=extension, **kwargs
                    )
                    
                    # Add source info if not already set
                    if result.source_type is None and extension:
                        result.source_type = extension.lstrip(".")
                    if result.source_path is None:
                        result.source_path = source_path
                    
                    return result
            except Exception as e:
                # Log but continue to next converter
                import warnings
                warnings.warn(f"Converter {type(converter).__name__} failed: {e}")
                stream.seek(0)
                continue
        
        raise UnsupportedFormatError(
            f"No converter found for: mimetype={mimetype}, extension={extension}",
            mimetype=mimetype,
            extension=extension,
        )
    
    def convert_to_file(
        self,
        source: Union[str, Path, BinaryIO, requests.Response],
        output_path: Union[str, Path],
        *,
        styles: Optional[str] = None,
        **kwargs: Any,
    ) -> HTMLResult:
        """Convert a document and save to HTML file.
        
        Args:
            source: Input source.
            output_path: Path for output HTML file.
            styles: Optional custom CSS styles.
            **kwargs: Additional arguments passed to convert().
        
        Returns:
            HTMLResult with converted content.
        """
        result = self.convert(source, **kwargs)
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(result.to_full_document(styles=styles))
        
        return result
    
    def convert_to_llm_context(
        self,
        source: Union[str, Path, BinaryIO, requests.Response],
        *,
        include_metadata: bool = True,
        **kwargs: Any,
    ) -> str:
        """Convert a document to minimal HTML for LLM context.
        
        Args:
            source: Input source.
            include_metadata: Whether to include metadata.
            **kwargs: Additional arguments passed to convert().
        
        Returns:
            Minimal HTML string optimized for LLM tokens.
        """
        result = self.convert(source, **kwargs)
        return result.to_llm_context(include_metadata=include_metadata)
