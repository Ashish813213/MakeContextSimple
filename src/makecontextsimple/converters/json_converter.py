"""JSON to HTML converter."""

import json
from typing import Any, BinaryIO, Optional

from ..base import HTMLConverter, HTMLResult
from ..builder import HTMLBuilder
from ..exceptions import ConversionError


class JSONConverter(HTMLConverter):
    """Converts JSON files to semantic HTML.
    
    Renders JSON data as nested tables and lists for clear structure.
    """
    
    ACCEPTED_MIME_TYPES = ["application/json", "text/json"]
    ACCEPTED_EXTENSIONS = [".json", ".jsonl", ".ndjson"]
    
    def accepts(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> bool:
        """Check if this converter handles the file."""
        ext = (extension or "").lower()
        mime = (mimetype or "").lower()
        
        if ext in self.ACCEPTED_EXTENSIONS:
            return True
        
        for accepted_mime in self.ACCEPTED_MIME_TYPES:
            if mime.startswith(accepted_mime):
                return True
        
        return False
    
    def convert(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> HTMLResult:
        """Convert JSON to HTML."""
        try:
            content = file_stream.read().decode("utf-8")
            data = json.loads(content)
            
            # Convert to HTML
            html_content = self._render_json(data)
            
            # Calculate metadata
            metadata = self._extract_metadata(data)
            
            return HTMLResult(
                html=html_content,
                title="JSON Document",
                metadata=metadata,
                source_type="json",
            )
        
        except json.JSONDecodeError as e:
            raise ConversionError(
                f"Invalid JSON: {e}",
                source_type="json",
                original_exception=e,
            )
        except Exception as e:
            raise ConversionError(
                f"Failed to convert JSON: {e}",
                source_type="json",
                original_exception=e,
            )
    
    def _render_json(self, data: Any, indent: int = 0) -> str:
        """Recursively render JSON data as HTML."""
        if data is None:
            return '<span class="json-null">null</span>'
        
        if isinstance(data, bool):
            return f'<span class="json-boolean">{str(data).lower()}</span>'
        
        if isinstance(data, (int, float)):
            return f'<span class="json-number">{data}</span>'
        
        if isinstance(data, str):
            escaped = self._escape(data)
            return f'<span class="json-string">"{escaped}"</span>'
        
        if isinstance(data, list):
            return self._render_array(data, indent)
        
        if isinstance(data, dict):
            return self._render_object(data, indent)
        
        return f"<span>{str(data)}</span>"
    
    def _escape(self, text: str) -> str:
        """Escape HTML special characters."""
        from html import escape
        return escape(text)
    
    def _render_array(self, data: list, indent: int) -> str:
        """Render JSON array as HTML list."""
        if not data:
            return "<span class='json-empty'>[]</span>"
        
        items = []
        for item in data:
            rendered = self._render_json(item, indent + 1)
            items.append(f"<li>{rendered}</li>")
        
        return f"<ul class='json-array'>\n{''.join(items)}\n</ul>"
    
    def _render_object(self, data: dict, indent: int) -> str:
        """Render JSON object as HTML table."""
        if not data:
            return "<span class='json-empty'>{}</span>"
        
        rows = []
        for key, value in data.items():
            rendered_value = self._render_json(value, indent + 1)
            rows.append([
                f'<span class="json-key">{self._escape(str(key))}</span>',
                rendered_value,
            ])
        
        return HTMLBuilder.table(
            rows, has_header=False, class_name="json-object", escape_cells=False
        )
    
    def _extract_metadata(self, data: Any) -> dict:
        """Extract metadata from JSON data."""
        metadata = {}
        
        if isinstance(data, dict):
            metadata["Type"] = "Object"
            metadata["Keys"] = len(data)
        elif isinstance(data, list):
            metadata["Type"] = "Array"
            metadata["Items"] = len(data)
        else:
            metadata["Type"] = type(data).__name__
        
        return metadata
