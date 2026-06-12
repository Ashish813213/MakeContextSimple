"""CSV to HTML converter."""

import csv
import io
from typing import Any, BinaryIO, Optional

from ..base import HTMLConverter, HTMLResult
from ..builder import HTMLBuilder
from ..exceptions import ConversionError


class CSVConverter(HTMLConverter):
    """Converts CSV files to semantic HTML tables.
    
    Handles various CSV formats and dialects.
    """
    
    ACCEPTED_MIME_TYPES = ["text/csv", "application/csv"]
    ACCEPTED_EXTENSIONS = [".csv", ".tsv"]
    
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
        """Convert CSV to HTML."""
        try:
            # Read content
            content = file_stream.read()
            
            # Try different encodings
            text = self._decode_content(content)
            
            # Detect delimiter
            ext = (extension or "").lower()
            if ext == ".tsv":
                delimiter = "\t"
            else:
                delimiter = self._detect_delimiter(text)
            
            # Parse CSV
            reader = csv.reader(io.StringIO(text), delimiter=delimiter)
            rows = list(reader)
            
            if not rows:
                return HTMLResult(
                    html=HTMLBuilder.paragraph("Empty CSV file"),
                    title="CSV Document",
                    metadata={"Rows": 0, "Columns": 0},
                    source_type="csv",
                )
            
            # Filter empty rows
            rows = [row for row in rows if any(cell.strip() for cell in row)]
            
            if not rows:
                return HTMLResult(
                    html=HTMLBuilder.paragraph("CSV file contains no data"),
                    title="CSV Document",
                    metadata={"Rows": 0, "Columns": 0},
                    source_type="csv",
                )
            
            # Build HTML
            table_html = HTMLBuilder.table(rows, has_header=True)
            
            metadata = {
                "Rows": len(rows) - 1,  # Exclude header
                "Columns": len(rows[0]) if rows else 0,
                "Delimiter": repr(delimiter),
            }
            
            return HTMLResult(
                html=table_html,
                title="CSV Document",
                metadata=metadata,
                source_type="csv",
            )
        
        except Exception as e:
            raise ConversionError(
                f"Failed to convert CSV: {e}",
                source_type="csv",
                original_exception=e,
            )
    
    def _decode_content(self, content: bytes) -> str:
        """Decode bytes to string with encoding detection."""
        encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252", "ascii"]
        
        for encoding in encodings:
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        
        # Fallback with error handling
        return content.decode("utf-8", errors="replace")
    
    def _detect_delimiter(self, text: str) -> str:
        """Detect CSV delimiter from content."""
        # Try common delimiters
        delimiters = [",", ";", "\t", "|"]
        
        first_line = text.split("\n")[0] if text else ""
        
        counts = {}
        for delim in delimiters:
            counts[delim] = first_line.count(delim)
        
        if counts:
            return max(counts, key=counts.get)
        
        return ","
