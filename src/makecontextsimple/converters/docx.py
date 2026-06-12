"""DOCX (Microsoft Word) to HTML converter."""

import io
from typing import Any, BinaryIO, Optional

from ..base import HTMLConverter, HTMLResult
from ..builder import HTMLBuilder
from ..exceptions import ConversionError, MissingDependencyError

try:
    from docx import Document
    HAS_DOCX = True
except ImportError:
    HAS_DOCX = False


class DOCXConverter(HTMLConverter):
    """Converts DOCX (Microsoft Word) documents to semantic HTML.
    
    Extracts text, headings, lists, tables, and basic formatting.
    """
    
    ACCEPTED_MIME_TYPES = [
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/msword",
    ]
    ACCEPTED_EXTENSIONS = [".docx", ".doc"]
    
    def accepts(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> bool:
        """Check if this converter handles the file."""
        if not HAS_DOCX:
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
        """Convert DOCX to HTML."""
        if not HAS_DOCX:
            raise MissingDependencyError(
                "DOCX conversion requires python-docx",
                package="python-docx",
                converter="DOCXConverter",
            )
        
        try:
            doc = Document(io.BytesIO(file_stream.read()))
            html_parts = []
            
            # Extract metadata
            metadata = self._extract_metadata(doc)
            
            # Process document content
            for element in doc.element.body:
                html_element = self._process_element(element, doc)
                if html_element:
                    html_parts.append(html_element)
            
            html_content = "\n".join(html_parts)
            
            title = metadata.get("Title", "") or "Word Document"
            
            return HTMLResult(
                html=html_content,
                title=title,
                metadata=metadata,
                source_type="docx",
            )
        
        except Exception as e:
            raise ConversionError(
                f"Failed to convert DOCX: {e}",
                source_type="docx",
                original_exception=e,
            )
    
    def _extract_metadata(self, doc: "Document") -> dict:
        """Extract document metadata."""
        metadata = {}
        
        if doc.core_properties.title:
            metadata["Title"] = doc.core_properties.title
        if doc.core_properties.author:
            metadata["Author"] = doc.core_properties.author
        if doc.core_properties.subject:
            metadata["Subject"] = doc.core_properties.subject
        if doc.core_properties.created:
            metadata["Created"] = str(doc.core_properties.created)
        if doc.core_properties.modified:
            metadata["Modified"] = str(doc.core_properties.modified)
        
        # Count paragraphs and tables
        metadata["Paragraphs"] = len(doc.paragraphs)
        metadata["Tables"] = len(doc.tables)
        
        return metadata
    
    def _process_element(self, element, doc: "Document") -> Optional[str]:
        """Process a single document element."""
        
        tag = element.tag.split("}")[-1] if "}" in element.tag else element.tag
        
        if tag == "p":
            return self._process_paragraph(element, doc)
        elif tag == "tbl":
            return self._process_table(element, doc)
        elif tag == "sectPr":
            return None  # Skip section properties
        
        return None
    
    def _process_paragraph(self, element, doc: "Document") -> Optional[str]:
        """Process a paragraph element."""
        from docx.oxml.ns import qn
        
        # Get paragraph style
        pPr = element.find(qn("w:pPr"))
        style = None
        if pPr is not None:
            pStyle = pPr.find(qn("w:pStyle"))
            if pStyle is not None:
                style = pStyle.get(qn("w:val"))
        
        # Get text content
        text = ""
        for r in element.findall(qn("w:r")):
            for t in r.findall(qn("w:t")):
                if t.text:
                    text += t.text
        
        if not text.strip():
            return None
        
        # Determine element type based on style
        style_lower = (style or "").lower()
        
        if "heading" in style_lower or "title" in style_lower:
            level = self._extract_heading_level(style_lower)
            return HTMLBuilder.heading(text, level=level)
        elif "list" in style_lower or "bullet" in style_lower:
            return HTMLBuilder.list([text], ordered=False)
        elif "number" in style_lower:
            return HTMLBuilder.list([text], ordered=True)
        else:
            return HTMLBuilder.paragraph(text)
    
    def _process_table(self, element, doc: "Document") -> Optional[str]:
        """Process a table element."""
        from docx.oxml.ns import qn
        
        rows = []
        for tr in element.findall(qn("w:tr")):
            cells = []
            for tc in tr.findall(qn("w:tc")):
                cell_text = ""
                for p in tc.findall(qn("w:p")):
                    for r in p.findall(qn("w:r")):
                        for t in r.findall(qn("w:t")):
                            if t.text:
                                cell_text += t.text
                    if cell_text:
                        cell_text += " "
                cells.append(cell_text.strip())
            if cells:
                rows.append(cells)
        
        if not rows:
            return None
        
        return HTMLBuilder.table(rows, has_header=True)
    
    def _extract_heading_level(self, style: str) -> int:
        """Extract heading level from style name."""
        import re
        match = re.search(r"(\d)", style)
        if match:
            level = int(match.group(1))
            return max(1, min(6, level))
        return 2
