"""XML to HTML converter."""

from typing import Any, BinaryIO, Optional

from ..base import HTMLConverter, HTMLResult
from ..exceptions import ConversionError

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False


class XMLConverter(HTMLConverter):
    """Converts XML files to semantic HTML.
    
    Parses XML structure and converts to semantic HTML elements.
    """
    
    ACCEPTED_MIME_TYPES = [
        "application/xml",
        "text/xml",
        "application/rss+xml",
        "application/atom+xml",
    ]
    ACCEPTED_EXTENSIONS = [".xml", ".rss", ".atom", ".svg"]
    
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
        """Convert XML to HTML."""
        if not HAS_BS4:
            from ..exceptions import MissingDependencyError
            raise MissingDependencyError(
                "XML conversion requires beautifulsoup4",
                package="beautifulsoup4",
                converter="XMLConverter",
            )
        
        try:
            content = file_stream.read().decode("utf-8")
            
            # Parse XML
            soup = BeautifulSoup(content, "lxml-xml")
            
            # Convert to HTML
            html_content = self._render_element(soup)
            
            # Extract metadata
            metadata = self._extract_metadata(soup)
            
            # Get title from root element or first title-like element
            title = self._extract_title(soup)
            
            return HTMLResult(
                html=html_content,
                title=title,
                metadata=metadata,
                source_type="xml",
            )
        
        except Exception as e:
            raise ConversionError(
                f"Failed to convert XML: {e}",
                source_type="xml",
                original_exception=e,
            )
    
    def _render_element(self, element, depth: int = 0) -> str:
        """Recursively render XML element as HTML."""
        from html import escape
        
        # Skip XML declarations and processing instructions
        if hasattr(element, "name") and element.name in ["[document]", None]:
            # Render children
            children_html = []
            for child in element.children:
                if hasattr(child, "name") and child.name:
                    children_html.append(self._render_element(child, depth))
                elif child.strip():
                    children_html.append(f"<p>{escape(child.strip())}</p>")
            return "\n".join(children_html)
        
        tag_name = element.name if hasattr(element, "name") else "div"
        
        # Map XML tags to semantic HTML
        html_tag = self._map_tag(tag_name)
        
        # Get attributes
        attrs = element.attrs if hasattr(element, "attrs") else {}
        
        # Build attributes string
        attr_str = ""
        if attrs:
            attr_parts = [f'data-{k}="{escape(str(v))}"' for k, v in attrs.items()]
            attr_str = " " + " ".join(attr_parts)
        
        # Get content
        if hasattr(element, "string") and element.string and not list(element.children):
            # Leaf node with text content
            content = escape(element.string.strip())
            if not content:
                return ""
            
            # Check if it's a heading-like element
            if tag_name in ["title", "h1", "h2", "h3"]:
                level = min(int(tag_name[-1]) if tag_name[-1].isdigit() else 1, 6)
                return f"<h{level}{attr_str}>{content}</h{level}>"
            
            return f"<{html_tag}{attr_str}>{content}</{html_tag}>"
        
        # Render children
        children_html = []
        for child in element.children:
            if hasattr(child, "name") and child.name:
                child_html = self._render_element(child, depth + 1)
                if child_html:
                    children_html.append(child_html)
            elif hasattr(child, "strip"):
                text = child.strip()
                if text:
                    children_html.append(f"<p>{escape(text)}</p>")
        
        if not children_html:
            return ""
        
        content = "\n".join(children_html)
        return f"<{html_tag}{attr_str}>\n{content}\n</{html_tag}>"
    
    def _map_tag(self, xml_tag: str) -> str:
        """Map XML tag names to semantic HTML tags."""
        tag_map = {
            "title": "h1",
            "heading": "h2",
            "section": "section",
            "para": "p",
            "paragraph": "p",
            "text": "p",
            "list": "ul",
            "item": "li",
            "entry": "li",
            "link": "a",
            "code": "pre",
            "pre": "pre",
            "table": "table",
            "row": "tr",
            "cell": "td",
            "header": "th",
        }
        
        return tag_map.get(xml_tag.lower(), "div")
    
    def _extract_metadata(self, soup) -> dict:
        """Extract metadata from XML."""
        metadata = {}
        
        # Count elements
        all_elements = soup.find_all(True)
        metadata["Elements"] = len(all_elements)
        
        # Count unique tags
        tags = set()
        for elem in all_elements:
            if elem.name:
                tags.add(elem.name)
        metadata["Unique Tags"] = len(tags)
        
        return metadata
    
    def _extract_title(self, soup) -> str:
        """Extract title from XML."""
        # Try common title elements
        for tag in ["title", "name", "heading", "caption"]:
            elem = soup.find(tag)
            if elem and elem.string:
                return elem.string.strip()
        
        # Use root tag name
        if soup.name and soup.name != "[document]":
            return soup.name
        
        return "XML Document"
