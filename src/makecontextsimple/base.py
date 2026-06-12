"""Base classes for MakeContextSimple converters."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from html import escape
from typing import Any, BinaryIO, Optional


DEFAULT_MINIMAL_STYLES = """
:root {
    --text: #1a1a1a;
    --bg: #ffffff;
    --border: #e0e0e0;
    --accent: #0066cc;
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    line-height: 1.6;
    color: var(--text);
    background: var(--bg);
    max-width: 900px;
    margin: 0 auto;
    padding: 2rem;
}
h1, h2, h3, h4, h5, h6 { margin: 1.5rem 0 0.5rem; line-height: 1.3; }
h1 { font-size: 2rem; border-bottom: 2px solid var(--border); padding-bottom: 0.5rem; }
h2 { font-size: 1.5rem; border-bottom: 1px solid var(--border); padding-bottom: 0.3rem; }
p { margin: 0.5rem 0; }
table {
    border-collapse: collapse;
    width: 100%;
    margin: 1rem 0;
    font-size: 0.9rem;
}
th, td {
    border: 1px solid var(--border);
    padding: 0.5rem 0.75rem;
    text-align: left;
}
th { background: #f5f5f5; font-weight: 600; }
tr:nth-child(even) { background: #fafafa; }
pre {
    background: #f5f5f5;
    padding: 1rem;
    border-radius: 4px;
    overflow-x: auto;
    margin: 1rem 0;
}
code {
    background: #f0f0f0;
    padding: 0.15rem 0.4rem;
    border-radius: 3px;
    font-size: 0.9em;
}
pre code { background: none; padding: 0; }
ul, ol { margin: 0.5rem 0; padding-left: 2rem; }
li { margin: 0.25rem 0; }
blockquote {
    border-left: 4px solid var(--accent);
    padding-left: 1rem;
    margin: 1rem 0;
    color: #555;
}
.metadata {
    background: #f8f9fa;
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 1rem;
    margin: 1rem 0;
}
.metadata th { background: transparent; border: none; text-align: right; width: 120px; }
.metadata td { border: none; }
.source-info {
    font-size: 0.85rem;
    color: #666;
    border-top: 1px solid var(--border);
    margin-top: 2rem;
    padding-top: 1rem;
}
"""

DEFAULT_FULL_STYLES = DEFAULT_MINIMAL_STYLES + """
img { max-width: 100%; height: auto; margin: 1rem 0; }
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
hr { border: none; border-top: 1px solid var(--border); margin: 2rem 0; }
"""


@dataclass
class HTMLResult:
    """Result container for HTML conversion output.
    
    Attributes:
        html: The converted HTML content.
        title: Optional document title.
        metadata: Optional metadata dictionary.
        styles: Optional CSS styles string.
        source_type: The source file format (e.g., 'pdf', 'docx').
        source_path: Original file path or URL.
    """
    html: str
    title: Optional[str] = None
    metadata: Optional[dict] = field(default_factory=dict)
    styles: Optional[str] = None
    source_type: Optional[str] = None
    source_path: Optional[str] = None

    def to_full_document(self, styles: Optional[str] = None) -> str:
        """Wrap HTML in complete document with styling.
        
        Args:
            styles: Optional custom CSS. Uses default if None.
        
        Returns:
            Complete HTML document string.
        """
        css = styles or self.styles or DEFAULT_FULL_STYLES
        title = escape(self.title or "Converted Document")
        
        metadata_html = ""
        if self.metadata:
            metadata_html = self._build_metadata_section()
        
        source_html = ""
        if self.source_type or self.source_path:
            source_html = self._build_source_info()
        
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <style>{css}</style>
</head>
<body>
    <header>
        <h1>{title}</h1>
    </header>
    {metadata_html}
    <main>
{self.html}
    </main>
    {source_html}
</body>
</html>"""

    def to_llm_context(self, include_metadata: bool = True) -> str:
        """Generate minimal HTML optimized for LLM token efficiency.
        
        Strips decorative elements, keeps semantic structure only.
        
        Args:
            include_metadata: Whether to include metadata in output.
        
        Returns:
            Minimal HTML string for LLM consumption.
        """
        metadata_html = ""
        if include_metadata and self.metadata:
            metadata_parts = [f'{k}: {v}' for k, v in self.metadata.items() if v]
            if metadata_parts:
                content = escape(", ".join(metadata_parts))
                metadata_html = f'\n<meta name="document-info" content="{content}">'
        
        return f"""<html{metadata_html}>
{self.html}
</html>"""

    def _build_metadata_section(self) -> str:
        """Build HTML metadata section."""
        if not self.metadata:
            return ""
        
        rows = []
        for key, value in self.metadata.items():
            if value is not None:
                rows.append(f"<tr><th>{escape(str(key))}</th><td>{escape(str(value))}</td></tr>")
        
        if not rows:
            return ""
        
        return f"""<div class="metadata">
<table>
{"".join(rows)}
</table>
</div>"""

    def _build_source_info(self) -> str:
        """Build source information footer."""
        parts = []
        if self.source_type:
            parts.append(f"Source: {escape(self.source_type.upper())}")
        if self.source_path:
            parts.append(f"File: {escape(self.source_path)}")
        
        if not parts:
            return ""
        
        return f'<footer class="source-info">{" | ".join(parts)}</footer>'


class HTMLConverter(ABC):
    """Abstract base class for HTML-output converters.
    
    All format-specific converters must inherit from this class
    and implement accepts() and convert() methods.
    """
    
    @abstractmethod
    def accepts(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> bool:
        """Determine if this converter can handle the given file.
        
        Args:
            file_stream: The file-like object to check.
            mimetype: Detected MIME type (if available).
            extension: File extension (if available).
            **kwargs: Additional context arguments.
        
        Returns:
            True if this converter can handle the file, False otherwise.
        """
        raise NotImplementedError

    @abstractmethod
    def convert(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> HTMLResult:
        """Convert the file content to HTML.
        
        Args:
            file_stream: The file-like object to convert.
            mimetype: Detected MIME type (if available).
            extension: File extension (if available).
            **kwargs: Additional context arguments.
        
        Returns:
            HTMLResult containing the converted HTML.
        
        Raises:
            ConversionError: If conversion fails.
            MissingDependencyError: If required dependencies are missing.
        """
        raise NotImplementedError
