"""Markdown to HTML converter."""

from typing import Any, BinaryIO, Optional

from ..base import HTMLConverter, HTMLResult
from ..exceptions import ConversionError

try:
    import importlib.util
    HAS_BS4 = importlib.util.find_spec("bs4") is not None
except Exception:
    HAS_BS4 = False


class MarkdownConverter(HTMLConverter):
    """Converts Markdown files to semantic HTML.
    
    Provides basic Markdown to HTML conversion for Markdown files.
    """
    
    ACCEPTED_MIME_TYPES = ["text/markdown", "text/x-markdown"]
    ACCEPTED_EXTENSIONS = [".md", ".markdown", ".mdown", ".mkd"]
    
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
        """Convert Markdown to HTML."""
        try:
            content = file_stream.read().decode("utf-8")
            
            # Basic Markdown to HTML conversion
            html_content = self._markdown_to_html(content)
            
            # Extract title from first heading
            title = self._extract_title(content)
            
            metadata = {
                "Lines": len(content.split("\n")),
                "Characters": len(content),
            }
            
            return HTMLResult(
                html=html_content,
                title=title,
                metadata=metadata,
                source_type="markdown",
            )
        
        except Exception as e:
            raise ConversionError(
                f"Failed to convert Markdown: {e}",
                source_type="markdown",
                original_exception=e,
            )
    
    def _markdown_to_html(self, text: str) -> str:
        """Convert Markdown text to HTML."""
        from html import escape
        import re
        
        lines = text.split("\n")
        html_lines = []
        in_code_block = False
        code_content = []
        in_list = False
        list_type = None
        
        for line in lines:
            # Code blocks
            if line.strip().startswith("```"):
                if in_code_block:
                    html_lines.append(f"<pre><code>{escape(chr(10).join(code_content))}</code></pre>")
                    code_content = []
                    in_code_block = False
                else:
                    in_code_block = True
                continue
            
            if in_code_block:
                code_content.append(line)
                continue
            
            # Empty lines
            if not line.strip():
                if in_list:
                    html_lines.append(f"</{list_type}>")
                    in_list = False
                continue
            
            # Headings
            if line.startswith("#"):
                level = len(line) - len(line.lstrip("#"))
                heading_text = line.lstrip("#").strip()
                if 1 <= level <= 6:
                    html_lines.append(f"<h{level}>{escape(heading_text)}</h{level}>")
                    continue
            
            # Horizontal rule
            if re.match(r"^[-*_]{3,}$", line.strip()):
                html_lines.append("<hr />")
                continue
            
            # Unordered list
            if re.match(r"^[\s]*[-*+]\s", line):
                item_text = re.sub(r"^[\s]*[-*+]\s", "", line)
                if not in_list or list_type != "ul":
                    if in_list:
                        html_lines.append(f"</{list_type}>")
                    html_lines.append("<ul>")
                    in_list = True
                    list_type = "ul"
                html_lines.append(f"<li>{escape(item_text.strip())}</li>")
                continue
            
            # Ordered list
            if re.match(r"^[\s]*\d+\.\s", line):
                item_text = re.sub(r"^[\s]*\d+\.\s", "", line)
                if not in_list or list_type != "ol":
                    if in_list:
                        html_lines.append(f"</{list_type}>")
                    html_lines.append("<ol>")
                    in_list = True
                    list_type = "ol"
                html_lines.append(f"<li>{escape(item_text.strip())}</li>")
                continue
            
            # Close list if we're not in a list item
            if in_list:
                html_lines.append(f"</{list_type}>")
                in_list = False
            
            # Blockquote
            if line.startswith(">"):
                quote_text = line.lstrip(">").strip()
                html_lines.append(f"<blockquote><p>{escape(quote_text)}</p></blockquote>")
                continue
            
            # Regular paragraph
            # Handle inline formatting
            formatted = self._format_inline(line)
            html_lines.append(f"<p>{formatted}</p>")
        
        # Close any open list
        if in_list:
            html_lines.append(f"</{list_type}>")
        
        # Close any open code block
        if in_code_block and code_content:
            html_lines.append(f"<pre><code>{escape(chr(10).join(code_content))}</code></pre>")
        
        return "\n".join(html_lines)
    
    def _format_inline(self, text: str) -> str:
        """Format inline Markdown elements."""
        from html import escape
        import re
        
        # Escape HTML first
        text = escape(text)
        
        # Bold and italic
        text = re.sub(r"\*\*\*(.+?)\*\*\*", r"<strong><em>\1</em></strong>", text)
        text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
        text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)
        
        # Inline code
        text = re.sub(r"`(.+?)`", r"<code>\1</code>", text)
        
        # Links
        text = re.sub(r"\[(.+?)\]\((.+?)\)", r'<a href="\2">\1</a>', text)
        
        # Images
        text = re.sub(r"!\[(.+?)\]\((.+?)\)", r'<img src="\2" alt="\1" />', text)
        
        return text
    
    def _extract_title(self, text: str) -> str:
        """Extract title from first heading."""
        import re
        
        for line in text.split("\n"):
            match = re.match(r"^#+\s+(.+)$", line)
            if match:
                return match.group(1).strip()
        
        return "Markdown Document"
