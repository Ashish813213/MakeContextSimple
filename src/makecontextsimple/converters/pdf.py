"""PDF to HTML converter."""

import io
from typing import Any, BinaryIO, Optional

from ..base import HTMLConverter, HTMLResult
from ..builder import HTMLBuilder
from ..exceptions import ConversionError, MissingDependencyError

# Check for dependencies
try:
    import pdfplumber
    HAS_PDFPLUMBER = True
except ImportError:
    HAS_PDFPLUMBER = False

try:
    import pdfminer.high_level
    HAS_PDFMINER = True
except ImportError:
    HAS_PDFMINER = False


class PDFConverter(HTMLConverter):
    """Converts PDF documents to semantic HTML.
    
    Uses pdfplumber for table extraction and falls back to pdfminer
    for plain text extraction when tables aren't detected.
    """
    
    ACCEPTED_MIME_TYPES = ["application/pdf", "application/x-pdf"]
    ACCEPTED_EXTENSIONS = [".pdf"]
    
    def accepts(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> bool:
        """Check if this converter handles the file."""
        if not HAS_PDFPLUMBER and not HAS_PDFMINER:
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
        """Convert PDF to HTML."""
        if not HAS_PDFPLUMBER and not HAS_PDFMINER:
            raise MissingDependencyError(
                "PDF conversion requires pdfplumber or pdfminer.six",
                package="pdfplumber",
                converter="PDFConverter",
            )
        
        try:
            pdf_bytes = io.BytesIO(file_stream.read())
            html_parts = []
            metadata = {}
            
            if HAS_PDFPLUMBER:
                html_parts, metadata = self._extract_with_pdfplumber(pdf_bytes)
            elif HAS_PDFMINER:
                html_parts, metadata = self._extract_with_pdfminer(pdf_bytes)
            
            html_content = "\n".join(html_parts)
            
            return HTMLResult(
                html=html_content,
                title="PDF Document",
                metadata=metadata,
                source_type="pdf",
            )
        
        except Exception as e:
            raise ConversionError(
                f"Failed to convert PDF: {e}",
                source_type="pdf",
                original_exception=e,
            )
    
    def _extract_with_pdfplumber(
        self, pdf_bytes: io.BytesIO
    ) -> tuple[list[str], dict]:
        """Extract content using pdfplumber."""
        html_parts = []
        metadata = {}
        page_count = 0
        
        with pdfplumber.open(pdf_bytes) as pdf:
            # Extract metadata
            if pdf.metadata:
                metadata = {
                    "Pages": len(pdf.pages),
                    "Title": pdf.metadata.get("Title", ""),
                    "Author": pdf.metadata.get("Author", ""),
                    "Subject": pdf.metadata.get("Subject", ""),
                }
            else:
                metadata = {"Pages": len(pdf.pages)}
            
            for page_num, page in enumerate(pdf.pages, 1):
                page_count = page_num
                
                # Try to extract tables first
                tables = page.extract_tables()
                
                for table in tables:
                    if table and len(table) > 1:
                        # Filter empty rows
                        filtered_table = [
                            row for row in table 
                            if any(cell and cell.strip() for cell in row if cell)
                        ]
                        if filtered_table:
                            # Normalize row lengths
                            max_cols = max(len(row) for row in filtered_table)
                            normalized = []
                            for row in filtered_table:
                                normalized_row = list(row) + [""] * (max_cols - len(row))
                                normalized.append(normalized_row[:max_cols])
                            
                            html_parts.append(HTMLBuilder.table(normalized, has_header=True))
                
                # Extract text
                text = page.extract_text()
                if text:
                    # Split into paragraphs
                    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
                    for para in paragraphs:
                        # Check if it looks like a heading
                        if self._looks_like_heading(para):
                            level = self._detect_heading_level(para)
                            html_parts.append(HTMLBuilder.heading(para, level=level))
                        else:
                            html_parts.append(HTMLBuilder.paragraph(para))
                
                page.close()
        
        metadata["Pages"] = page_count
        return html_parts, metadata
    
    def _extract_with_pdfminer(
        self, pdf_bytes: io.BytesIO
    ) -> tuple[list[str], dict]:
        """Fallback extraction using pdfminer."""
        html_parts = []
        
        text = pdfminer.high_level.extract_text(pdf_bytes)
        if text:
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            for para in paragraphs:
                if self._looks_like_heading(para):
                    level = self._detect_heading_level(para)
                    html_parts.append(HTMLBuilder.heading(para, level=level))
                else:
                    html_parts.append(HTMLBuilder.paragraph(para))
        
        return html_parts, {"Extraction Method": "pdfminer (fallback)"}
    
    def _looks_like_heading(self, text: str) -> bool:
        """Heuristic to detect if text looks like a heading."""
        # Short text with title case
        if len(text) < 80 and text.istitle():
            return True
        # All caps
        if text.isupper() and len(text) < 80:
            return True
        # Starts with common heading patterns
        if any(text.startswith(prefix) for prefix in ["Chapter ", "Section ", "Part "]):
            return True
        return False
    
    def _detect_heading_level(self, text: str) -> int:
        """Detect heading level from text characteristics."""
        if text.isupper() or text.startswith("Chapter "):
            return 2
        if text.startswith("Section ") or text.startswith("Part "):
            return 3
        return 2
