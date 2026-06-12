"""HTML Builder utility for constructing semantic HTML from document structure."""

from html import escape
from typing import Any, Optional, Sequence


class HTMLBuilder:
    """Utility class for building semantic HTML elements.
    
    Provides static methods for creating common HTML elements
    from document structure data.
    """
    
    @staticmethod
    def heading(text: str, level: int = 1, id: Optional[str] = None) -> str:
        """Create a heading element.
        
        Args:
            text: Heading text content.
            level: Heading level (1-6).
            id: Optional element ID.
        
        Returns:
            HTML heading string.
        """
        level = max(1, min(6, level))
        id_attr = f' id="{escape(id)}"' if id else ""
        return f"<h{level}{id_attr}>{escape(text)}</h{level}>"
    
    @staticmethod
    def paragraph(text: str, class_name: Optional[str] = None) -> str:
        """Create a paragraph element.
        
        Args:
            text: Paragraph text content.
            class_name: Optional CSS class name.
        
        Returns:
            HTML paragraph string.
        """
        class_attr = f' class="{escape(class_name)}"' if class_name else ""
        return f"<p{class_attr}>{escape(text)}</p>"
    
    @staticmethod
    def rich_paragraph(html_content: str, class_name: Optional[str] = None) -> str:
        """Create a paragraph with pre-formatted HTML content (not escaped).
        
        Args:
            html_content: HTML content to include.
            class_name: Optional CSS class name.
        
        Returns:
            HTML paragraph string.
        """
        class_attr = f' class="{escape(class_name)}"' if class_name else ""
        return f"<p{class_attr}>{html_content}</p>"
    
    @staticmethod
    def table(
        rows: list[list[str]],
        has_header: bool = True,
        class_name: Optional[str] = None,
        escape_cells: bool = True,
    ) -> str:
        """Create a table element from row data.
        
        Args:
            rows: 2D list of cell values.
            has_header: Whether the first row is a header.
            class_name: Optional CSS class name.
            escape_cells: Whether to escape cell content (set False for pre-escaped HTML).
        
        Returns:
            HTML table string.
        """
        if not rows:
            return ""
        
        def cell_content(cell: str) -> str:
            return escape(cell) if escape_cells else cell
        
        class_attr = f' class="{escape(class_name)}"' if class_name else ""
        html_parts = [f"<table{class_attr}>"]
        
        if has_header and rows:
            header_row = rows[0]
            html_parts.append("<thead><tr>")
            html_parts.extend(f"<th>{cell_content(cell)}</th>" for cell in header_row)
            html_parts.append("</tr></thead>")
            data_rows = rows[1:]
        else:
            data_rows = rows
        
        if data_rows:
            html_parts.append("<tbody>")
            for row in data_rows:
                html_parts.append("<tr>")
                html_parts.extend(f"<td>{cell_content(cell)}</td>" for cell in row)
                html_parts.append("</tr>")
            html_parts.append("</tbody>")
        
        html_parts.append("</table>")
        return "\n".join(html_parts)
    
    @staticmethod
    def list(
        items: Sequence[str],
        ordered: bool = False,
        class_name: Optional[str] = None,
    ) -> str:
        """Create a list element.
        
        Args:
            items: List item texts.
            ordered: Whether to use ordered list (<ol>).
            class_name: Optional CSS class name.
        
        Returns:
            HTML list string.
        """
        tag = "ol" if ordered else "ul"
        class_attr = f' class="{escape(class_name)}"' if class_name else ""
        items_html = "\n".join(f"<li>{escape(item)}</li>" for item in items)
        return f"<{tag}{class_attr}>\n{items_html}\n</{tag}>"
    
    @staticmethod
    def code_block(
        code: str,
        language: Optional[str] = None,
        title: Optional[str] = None,
    ) -> str:
        """Create a code block element.
        
        Args:
            code: Code content.
            language: Programming language for syntax highlighting.
            title: Optional title for the code block.
        
        Returns:
            HTML code block string.
        """
        lang_attr = f' class="language-{escape(language)}"' if language else ""
        title_html = f"<strong>{escape(title)}</strong>\n" if title else ""
        return f"<pre>{title_html}<code{lang_attr}>{escape(code)}</code></pre>"
    
    @staticmethod
    def inline_code(code: str) -> str:
        """Create inline code element.
        
        Args:
            code: Code content.
        
        Returns:
            HTML inline code string.
        """
        return f"<code>{escape(code)}</code>"
    
    @staticmethod
    def image(
        src: str,
        alt: str = "",
        title: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
    ) -> str:
        """Create an image element.
        
        Args:
            src: Image source URL or path.
            alt: Alternative text.
            title: Optional title tooltip.
            width: Optional width in pixels.
            height: Optional height in pixels.
        
        Returns:
            HTML image string.
        """
        attrs = [f'src="{escape(src)}"', f'alt="{escape(alt)}"']
        if title:
            attrs.append(f'title="{escape(title)}"')
        if width:
            attrs.append(f'width="{width}"')
        if height:
            attrs.append(f'height="{height}"')
        return f"<img {' '.join(attrs)} />"
    
    @staticmethod
    def blockquote(text: str, cite: Optional[str] = None) -> str:
        """Create a blockquote element.
        
        Args:
            text: Quote text.
            cite: Optional citation source.
        
        Returns:
            HTML blockquote string.
        """
        cite_attr = f' cite="{escape(cite)}"' if cite else ""
        return f"<blockquote{cite_attr}>{escape(text)}</blockquote>"
    
    @staticmethod
    def link(text: str, href: str, title: Optional[str] = None) -> str:
        """Create a link element.
        
        Args:
            text: Link text.
            href: Link URL.
            title: Optional title tooltip.
        
        Returns:
            HTML link string.
        """
        title_attr = f' title="{escape(title)}"' if title else ""
        return f'<a href="{escape(href)}"{title_attr}>{escape(text)}</a>'
    
    @staticmethod
    def horizontal_rule() -> str:
        """Create a horizontal rule element.
        
        Returns:
            HTML hr string.
        """
        return "<hr />"
    
    @staticmethod
    def div(content: str, class_name: Optional[str] = None, id: Optional[str] = None) -> str:
        """Create a div element.
        
        Args:
            content: Inner HTML content.
            class_name: Optional CSS class name.
            id: Optional element ID.
        
        Returns:
            HTML div string.
        """
        attrs = []
        if class_name:
            attrs.append(f'class="{escape(class_name)}"')
        if id:
            attrs.append(f'id="{escape(id)}"')
        attr_str = f" {' '.join(attrs)}" if attrs else ""
        return f"<div{attr_str}>{content}</div>"
    
    @staticmethod
    def span(text: str, class_name: Optional[str] = None) -> str:
        """Create a span element.
        
        Args:
            text: Span text content.
            class_name: Optional CSS class name.
        
        Returns:
            HTML span string.
        """
        class_attr = f' class="{escape(class_name)}"' if class_name else ""
        return f"<span{class_attr}>{escape(text)}</span>"
    
    @staticmethod
    def metadata_table(data: dict[str, Any]) -> str:
        """Create a metadata display table.
        
        Args:
            data: Key-value pairs to display.
        
        Returns:
            HTML table with metadata.
        """
        rows = []
        for key, value in data.items():
            if value is not None:
                rows.append(f"<tr><th>{escape(str(key))}</th><td>{escape(str(value))}</td></tr>")
        
        if not rows:
            return ""
        
        return f"""<table class="metadata">
<tbody>
{"".join(rows)}
</tbody>
</table>"""
    
    @staticmethod
    def section(title: str, content: str, level: int = 2) -> str:
        """Create a section with heading and content.
        
        Args:
            title: Section heading.
            content: Section HTML content.
            level: Heading level.
        
        Returns:
            HTML section string.
        """
        heading = HTMLBuilder.heading(title, level=level)
        return f"<section>\n{heading}\n{content}\n</section>"
    
    @staticmethod
    def document(title: str, sections: list[tuple[str, str]], level: int = 2) -> str:
        """Create a complete document structure with sections.
        
        Args:
            title: Document title.
            sections: List of (heading, content) tuples.
            level: Starting heading level.
        
        Returns:
            HTML document string.
        """
        parts = [HTMLBuilder.heading(title, level=level)]
        for section_title, section_content in sections:
            parts.append(HTMLBuilder.section(section_title, section_content, level=level + 1))
        return "\n".join(parts)
