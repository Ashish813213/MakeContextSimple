"""Plain text to HTML converter."""

from typing import Any, BinaryIO, Optional

from ..base import HTMLConverter, HTMLResult
from ..exceptions import ConversionError


class PlainTextConverter(HTMLConverter):
    """Converts plain text files to semantic HTML.
    
    This is the catch-all converter for text-based files.
    """
    
    ACCEPTED_MIME_TYPES = ["text/plain", "text/*"]
    ACCEPTED_EXTENSIONS = [
        ".txt", ".text", ".log", ".cfg", ".conf", ".ini", ".properties",
        ".yml", ".yaml", ".toml", ".env", ".gitignore", ".dockerignore",
        ".sh", ".bash", ".zsh", ".fish", ".bat", ".cmd", ".ps1",
        ".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".go", ".rs",
        ".sql", ".r", ".rb", ".php", ".swift", ".kt",
    ]
    
    def accepts(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> bool:
        """Check if this converter handles the file.
        
        This is a catch-all converter that accepts any text-based file.
        """
        ext = (extension or "").lower()
        mime = (mimetype or "").lower()
        
        # Check extension
        if ext in self.ACCEPTED_EXTENSIONS:
            return True
        
        # Check if it's a text MIME type
        if mime.startswith("text/"):
            return True
        
        # Try to read as text
        try:
            current_pos = file_stream.tell()
            sample = file_stream.read(1024)
            file_stream.seek(current_pos)
            
            # Check if it looks like text
            try:
                sample.decode("utf-8")
                return True
            except UnicodeDecodeError:
                # Try other encodings
                for encoding in ["latin-1", "cp1252"]:
                    try:
                        sample.decode(encoding)
                        return True
                    except UnicodeDecodeError:
                        continue
        except Exception:
            pass
        
        return False
    
    def convert(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> HTMLResult:
        """Convert plain text to HTML."""
        try:
            content = file_stream.read()
            
            # Decode content
            text = self._decode_content(content)
            
            # Detect if it's code
            ext = (extension or "").lower()
            is_code = ext in self.ACCEPTED_EXTENSIONS and ext not in [".txt", ".text", ".log"]
            
            # Build HTML
            if is_code:
                html_content = self._render_code(text, ext)
            else:
                html_content = self._render_text(text)
            
            # Extract title from filename or first line
            title = self._extract_title(text, extension)
            
            metadata = {
                "Lines": len(text.split("\n")),
                "Characters": len(text),
                "Type": "Code" if is_code else "Text",
            }
            
            return HTMLResult(
                html=html_content,
                title=title,
                metadata=metadata,
                source_type="text",
            )
        
        except Exception as e:
            raise ConversionError(
                f"Failed to convert text file: {e}",
                source_type="text",
                original_exception=e,
            )
    
    def _decode_content(self, content: bytes) -> str:
        """Decode bytes to string."""
        encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252", "ascii"]
        
        for encoding in encodings:
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        
        return content.decode("utf-8", errors="replace")
    
    def _render_text(self, text: str) -> str:
        """Render plain text as HTML."""
        from html import escape
        
        lines = text.split("\n")
        html_lines = []
        
        for line in lines:
            if line.strip():
                html_lines.append(f"<p>{escape(line)}</p>")
            else:
                html_lines.append("<p>&nbsp;</p>")
        
        return "\n".join(html_lines)
    
    def _render_code(self, text: str, extension: str) -> str:
        """Render code as HTML with syntax hints."""
        from html import escape
        
        # Map extensions to languages
        lang_map = {
            ".py": "python", ".js": "javascript", ".ts": "typescript",
            ".java": "java", ".c": "c", ".cpp": "cpp", ".h": "c",
            ".go": "go", ".rs": "rust", ".rb": "ruby", ".php": "php",
            ".sql": "sql", ".r": "r", ".swift": "swift", ".kt": "kotlin",
            ".sh": "bash", ".bash": "bash", ".zsh": "zsh",
            ".yml": "yaml", ".yaml": "yaml", ".toml": "toml",
        }
        
        language = lang_map.get(extension.lower(), "")
        lang_attr = f' class="language-{language}"' if language else ""
        
        return f"<pre><code{lang_attr}>{escape(text)}</code></pre>"
    
    def _extract_title(self, text: str, extension: Optional[str] = None) -> str:
        """Extract title from content or extension."""
        # Try first line if it looks like a title
        lines = text.split("\n")
        for line in lines[:5]:
            line = line.strip()
            if line and len(line) < 80:
                # Check if it looks like a comment or title
                if any(line.startswith(prefix) for prefix in ["#", "//", "/*", "--", ";"]):
                    return line.lstrip("#/- ;").strip()
        
        # Use extension as title
        if extension:
            return f"{extension.upper()[1:]} File"
        
        return "Text Document"
