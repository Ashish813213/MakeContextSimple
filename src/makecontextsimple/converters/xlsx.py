"""XLSX (Microsoft Excel) to HTML converter."""

import io
from typing import Any, BinaryIO, Optional

from ..base import HTMLConverter, HTMLResult
from ..builder import HTMLBuilder
from ..exceptions import ConversionError, MissingDependencyError

try:
    from openpyxl import load_workbook
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


class XLSXConverter(HTMLConverter):
    """Converts XLSX (Microsoft Excel) spreadsheets to semantic HTML.
    
    Converts each worksheet to an HTML table with proper formatting.
    """
    
    ACCEPTED_MIME_TYPES = [
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-excel",
    ]
    ACCEPTED_EXTENSIONS = [".xlsx", ".xls"]
    
    def accepts(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> bool:
        """Check if this converter handles the file."""
        if not HAS_OPENPYXL:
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
        """Convert XLSX to HTML."""
        if not HAS_OPENPYXL:
            raise MissingDependencyError(
                "XLSX conversion requires openpyxl",
                package="openpyxl",
                converter="XLSXConverter",
            )
        
        try:
            wb = load_workbook(io.BytesIO(file_stream.read()), read_only=True, data_only=True)
            html_parts = []
            metadata = self._extract_metadata(wb)
            
            # Process each worksheet
            for sheet_name in wb.sheetnames:
                ws = wb[sheet_name]
                sheet_html = self._process_sheet(ws, sheet_name)
                if sheet_html:
                    html_parts.append(sheet_html)
            
            wb.close()
            
            html_content = "\n".join(html_parts)
            
            title = metadata.get("Title", "") or "Spreadsheet"
            
            return HTMLResult(
                html=html_content,
                title=title,
                metadata=metadata,
                source_type="xlsx",
            )
        
        except Exception as e:
            raise ConversionError(
                f"Failed to convert XLSX: {e}",
                source_type="xlsx",
                original_exception=e,
            )
    
    def _extract_metadata(self, wb) -> dict:
        """Extract workbook metadata."""
        metadata = {
            "Worksheets": len(wb.sheetnames),
            "Sheet Names": ", ".join(wb.sheetnames),
        }
        
        if wb.properties.title:
            metadata["Title"] = wb.properties.title
        if wb.properties.creator:
            metadata["Author"] = wb.properties.creator
        if wb.properties.subject:
            metadata["Subject"] = wb.properties.subject
        
        return metadata
    
    def _process_sheet(self, ws, sheet_name: str) -> Optional[str]:
        """Process a single worksheet."""
        # Get dimensions
        if ws.max_row is None or ws.max_column is None:
            return None
        
        # Read all data
        rows = []
        for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=ws.max_column):
            cells = []
            for cell in row:
                value = cell.value
                if value is not None:
                    cells.append(str(value))
                else:
                    cells.append("")
            rows.append(cells)
        
        if not rows:
            return None
        
        # Filter out empty rows at the end
        while rows and all(cell == "" for cell in rows[-1]):
            rows.pop()
        
        if not rows:
            return None
        
        # Build HTML
        table_html = HTMLBuilder.table(rows, has_header=True)
        
        return HTMLBuilder.section(
            f"Sheet: {sheet_name}",
            table_html,
            level=2,
        )
