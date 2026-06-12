"""PPTX (Microsoft PowerPoint) to HTML converter."""

import io
from typing import Any, BinaryIO, Optional

from ..base import HTMLConverter, HTMLResult
from ..builder import HTMLBuilder
from ..exceptions import ConversionError, MissingDependencyError

try:
    from pptx import Presentation
    HAS_PPTX = True
except ImportError:
    HAS_PPTX = False


class PPTXConverter(HTMLConverter):
    """Converts PPTX (Microsoft PowerPoint) presentations to semantic HTML.
    
    Extracts slide content including titles, text, bullet points, and tables.
    """
    
    ACCEPTED_MIME_TYPES = [
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "application/vnd.ms-powerpoint",
    ]
    ACCEPTED_EXTENSIONS = [".pptx", ".ppt"]
    
    def accepts(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> bool:
        """Check if this converter handles the file."""
        if not HAS_PPTX:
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
        """Convert PPTX to HTML."""
        if not HAS_PPTX:
            raise MissingDependencyError(
                "PPTX conversion requires python-pptx",
                package="python-pptx",
                converter="PPTXConverter",
            )
        
        try:
            prs = Presentation(io.BytesIO(file_stream.read()))
            html_parts = []
            metadata = self._extract_metadata(prs)
            
            # Process slides
            for slide_num, slide in enumerate(prs.slides, 1):
                slide_html = self._process_slide(slide, slide_num)
                if slide_html:
                    html_parts.append(slide_html)
            
            html_content = "\n".join(html_parts)
            
            title = metadata.get("Title", "") or "Presentation"
            
            return HTMLResult(
                html=html_content,
                title=title,
                metadata=metadata,
                source_type="pptx",
            )
        
        except Exception as e:
            raise ConversionError(
                f"Failed to convert PPTX: {e}",
                source_type="pptx",
                original_exception=e,
            )
    
    def _extract_metadata(self, prs: "Presentation") -> dict:
        """Extract presentation metadata."""
        metadata = {
            "Slides": len(prs.slides),
        }
        
        if prs.core_properties.title:
            metadata["Title"] = prs.core_properties.title
        if prs.core_properties.author:
            metadata["Author"] = prs.core_properties.author
        if prs.core_properties.subject:
            metadata["Subject"] = prs.core_properties.subject
        
        return metadata
    
    def _process_slide(self, slide, slide_num: int) -> Optional[str]:
        """Process a single slide."""
        html_parts = []
        
        # Process shapes in order
        for shape in slide.shapes:
            shape_html = self._process_shape(shape)
            if shape_html:
                html_parts.append(shape_html)
        
        if not html_parts:
            return None
        
        # Wrap slide content
        slide_content = "\n".join(html_parts)
        return HTMLBuilder.section(
            f"Slide {slide_num}",
            slide_content,
            level=2,
        )
    
    def _process_shape(self, shape) -> Optional[str]:
        """Process a single shape."""
        html_parts = []
        
        # Handle tables
        if shape.has_table:
            table_html = self._process_table(shape.table)
            if table_html:
                html_parts.append(table_html)
        
        # Handle text frames
        if shape.has_text_frame:
            text_html = self._process_text_frame(shape.text_frame)
            if text_html:
                html_parts.append(text_html)
        
        return "\n".join(html_parts) if html_parts else None
    
    def _process_table(self, table) -> Optional[str]:
        """Process a table shape."""
        rows = []
        
        for row in table.rows:
            cells = []
            for cell in row.cells:
                # Get cell text, stripping extra whitespace
                cell_text = cell.text.strip()
                cells.append(cell_text)
            rows.append(cells)
        
        if not rows:
            return None
        
        return HTMLBuilder.table(rows, has_header=True)
    
    def _process_text_frame(self, text_frame) -> Optional[str]:
        """Process a text frame."""
        html_parts = []
        
        for paragraph in text_frame.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue
            
            # Check if it's a bullet point
            if paragraph.level > 0 or self._is_bullet(paragraph):
                html_parts.append(f"<li>{text}</li>")
            else:
                # Check if it looks like a title
                if self._looks_like_title(paragraph):
                    html_parts.append(HTMLBuilder.heading(text, level=2))
                else:
                    html_parts.append(HTMLBuilder.paragraph(text))
        
        # Wrap bullet points in a list
        if html_parts and html_parts[0].startswith("<li>"):
            return f"<ul>\n{''.join(html_parts)}\n</ul>"
        
        return "\n".join(html_parts)
    
    def _is_bullet(self, paragraph) -> bool:
        """Check if paragraph is a bullet point."""
        # Check paragraph level
        if paragraph.level > 0:
            return True
        
        # Check for bullet characters
        text = paragraph.text.strip()
        bullet_chars = ["•", "●", "○", "▪", "▫", "◆", "◇", "▸", "▹"]
        if text and text[0] in bullet_chars:
            return True
        
        return False
    
    def _looks_like_title(self, paragraph) -> bool:
        """Check if paragraph looks like a title."""
        text = paragraph.text.strip()
        
        # Short text
        if len(text) < 50:
            # Check font size (larger = title)
            if paragraph.runs:
                first_run = paragraph.runs[0]
                if first_run.font.size:
                    # Title is usually larger
                    if first_run.font.size.pt >= 18:
                        return True
        
        return False
