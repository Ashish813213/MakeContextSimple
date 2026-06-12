"""HTML to semantic HTML converter."""

from typing import Any, BinaryIO, Optional

from ..base import HTMLConverter, HTMLResult
from ..exceptions import ConversionError

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False


class HTMLConverter_Builtin(HTMLConverter):
    """Converts HTML to semantic HTML.
    
    Cleans up and standardizes HTML structure for better LLM consumption.
    """
    
    ACCEPTED_MIME_TYPES = ["text/html", "application/xhtml+xml"]
    ACCEPTED_EXTENSIONS = [".html", ".htm", ".xhtml"]
    
    def accepts(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> bool:
        """Check if this converter handles the file."""
        if not HAS_BS4:
            return False
        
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
        """Convert HTML to semantic HTML."""
        if not HAS_BS4:
            from ..exceptions import MissingDependencyError
            raise MissingDependencyError(
                "HTML conversion requires beautifulsoup4",
                package="beautifulsoup4",
                converter="HTMLConverter_Builtin",
            )
        
        try:
            content = file_stream.read().decode("utf-8")
            
            # Parse HTML
            soup = BeautifulSoup(content, "html.parser")
            
            # Extract metadata
            metadata = self._extract_metadata(soup)
            
            # Get title
            title = self._extract_title(soup)
            
            # Clean and convert to semantic HTML
            html_content = self._clean_html(soup)
            
            return HTMLResult(
                html=html_content,
                title=title,
                metadata=metadata,
                source_type="html",
            )
        
        except Exception as e:
            raise ConversionError(
                f"Failed to convert HTML: {e}",
                source_type="html",
                original_exception=e,
            )
    
    def _extract_metadata(self, soup) -> dict:
        """Extract metadata from HTML."""
        metadata = {}
        
        # Title
        title_tag = soup.find("title")
        if title_tag and title_tag.string:
            metadata["Title"] = title_tag.string.strip()
        
        # Meta tags
        meta_author = soup.find("meta", attrs={"name": "author"})
        if meta_author and meta_author.get("content"):
            metadata["Author"] = meta_author["content"]
        
        meta_description = soup.find("meta", attrs={"name": "description"})
        if meta_description and meta_description.get("content"):
            metadata["Description"] = meta_description["content"]
        
        # Count elements
        all_elements = soup.find_all(True)
        metadata["Total Elements"] = len(all_elements)
        
        # Count text length
        text = soup.get_text()
        metadata["Text Length"] = f"{len(text)} chars"
        
        return metadata
    
    def _extract_title(self, soup) -> str:
        """Extract title from HTML."""
        # Try <title> tag
        title_tag = soup.find("title")
        if title_tag and title_tag.string:
            return title_tag.string.strip()
        
        # Try first <h1>
        h1_tag = soup.find("h1")
        if h1_tag and h1_tag.string:
            return h1_tag.string.strip()
        
        return "HTML Document"
    
    def _clean_html(self, soup) -> str:
        """Clean and standardize HTML."""
        
        # Remove script and style elements
        for element in soup(["script", "style", "noscript", "iframe"]):
            element.decompose()
        
        # Remove comments
        from bs4 import Comment
        for comment in soup.find_all(string=lambda text: isinstance(text, Comment)):
            comment.extract()
        
        # Get body content or full document
        body = soup.find("body")
        if body:
            return self._render_element(body)
        
        return self._render_element(soup)
    
    def _render_element(self, element) -> str:
        """Render an HTML element to clean semantic HTML."""
        from html import escape
        
        if element.name is None:
            # Text node
            text = str(element).strip()
            if text:
                return escape(text)
            return ""
        
        # Skip empty elements
        tag_name = element.name.lower()
        if tag_name in ["script", "style", "noscript", "meta", "link"]:
            return ""
        
        # Render children
        children_html = []
        for child in element.children:
            child_html = self._render_element(child)
            if child_html:
                children_html.append(child_html)
        
        content = "".join(children_html)
        
        # Skip empty tags
        if not content.strip() and tag_name not in ["br", "hr", "img"]:
            return ""
        
        # Map to semantic tags if needed
        semantic_tag = self._map_to_semantic(tag_name, element)
        
        # Build attributes
        attrs = []
        if element.get("id"):
            attrs.append(f'id="{escape(element["id"])}"')
        if element.get("class"):
            classes = " ".join(element["class"])
            attrs.append(f'class="{escape(classes)}"')
        
        attr_str = " " + " ".join(attrs) if attrs else ""
        
        return f"<{semantic_tag}{attr_str}>{content}</{semantic_tag}>"
    
    def _map_to_semantic(self, tag_name: str, element) -> str:
        """Map HTML tags to semantic equivalents."""
        # Already semantic
        if tag_name in [
            "h1", "h2", "h3", "h4", "h5", "h6",
            "p", "div", "span", "section", "article",
            "header", "footer", "nav", "main", "aside",
            "ul", "ol", "li", "table", "tr", "td", "th",
            "a", "img", "br", "hr", "pre", "code", "blockquote",
        ]:
            return tag_name
        
        # Map non-semantic to semantic
        semantic_map = {
            "center": "div",
            "font": "span",
            "b": "strong",
            "i": "em",
            "u": "em",
            "strike": "del",
            "s": "del",
            "big": "span",
            "small": "span",
        }
        
        return semantic_map.get(tag_name, "div")
