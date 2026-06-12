"""Image to HTML converter."""

import io
from typing import Any, BinaryIO, Optional

from ..base import HTMLConverter, HTMLResult
from ..builder import HTMLBuilder
from ..exceptions import ConversionError, MissingDependencyError

try:
    from PIL import Image
    from PIL.ExifTags import TAGS
    HAS_PIL = True
except ImportError:
    HAS_PIL = False


class ImageConverter(HTMLConverter):
    """Converts image files to semantic HTML with metadata.
    
    Extracts EXIF metadata and provides image description.
    Optionally uses LLM for image captioning.
    """
    
    ACCEPTED_MIME_TYPES = [
        "image/jpeg",
        "image/png",
        "image/gif",
        "image/webp",
        "image/bmp",
        "image/tiff",
    ]
    ACCEPTED_EXTENSIONS = [".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".tiff", ".tif"]
    
    def accepts(
        self,
        file_stream: BinaryIO,
        mimetype: Optional[str] = None,
        extension: Optional[str] = None,
        **kwargs: Any,
    ) -> bool:
        """Check if this converter handles the file."""
        if not HAS_PIL:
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
        """Convert image to HTML."""
        if not HAS_PIL:
            raise MissingDependencyError(
                "Image conversion requires Pillow",
                package="Pillow",
                converter="ImageConverter",
            )
        
        try:
            image_bytes = file_stream.read()
            img = Image.open(io.BytesIO(image_bytes))
            
            # Extract metadata
            metadata = self._extract_metadata(img)
            
            # Build HTML
            html_parts = []
            
            # Add image info section
            info_items = []
            if img.format:
                info_items.append(f"Format: {img.format}")
            if img.mode:
                info_items.append(f"Mode: {img.mode}")
            info_items.append(f"Size: {img.width} x {img.height} pixels")
            
            if info_items:
                html_parts.append(HTMLBuilder.paragraph(" | ".join(info_items)))
            
            # Add EXIF data if available
            exif_html = self._extract_exif(img)
            if exif_html:
                html_parts.append(exif_html)
            
            # Add base64 embedded image for LLM context
            import base64
            ext = (extension or ".jpg").lstrip(".")
            if ext in ("jpg", "jpeg"):
                mime_type = "image/jpeg"
            elif ext == "png":
                mime_type = "image/png"
            elif ext == "gif":
                mime_type = "image/gif"
            else:
                mime_type = f"image/{ext}"
            
            b64_image = base64.b64encode(image_bytes).decode("utf-8")
            html_parts.append(
                f'<img src="data:{mime_type};base64,{b64_image}" '
                f'alt="Embedded image" width="{img.width}" height="{img.height}" />'
            )
            
            img.close()
            
            html_content = "\n".join(html_parts)
            title = metadata.get("Filename", "") or "Image"
            
            return HTMLResult(
                html=html_content,
                title=title,
                metadata=metadata,
                source_type="image",
            )
        
        except Exception as e:
            raise ConversionError(
                f"Failed to convert image: {e}",
                source_type="image",
                original_exception=e,
            )
    
    def _extract_metadata(self, img: "Image.Image") -> dict:
        """Extract basic image metadata."""
        metadata = {}
        
        if img.format:
            metadata["Format"] = img.format
        if img.mode:
            metadata["Mode"] = img.mode
        
        metadata["Width"] = img.width
        metadata["Height"] = img.height
        
        # Calculate megapixels
        megapixels = (img.width * img.height) / 1_000_000
        metadata["Megapixels"] = f"{megapixels:.2f}"
        
        return metadata
    
    def _extract_exif(self, img: "Image.Image") -> Optional[str]:
        """Extract and format EXIF data."""
        try:
            exif_data = img.getexif()
            if not exif_data:
                return None
            
            exif_items = []
            for tag_id, value in exif_data.items():
                tag_name = TAGS.get(tag_id, str(tag_id))
                # Skip complex data types
                if isinstance(value, (str, int, float)):
                    exif_items.append(f"{tag_name}: {value}")
            
            if not exif_items:
                return None
            
            # Limit to first 20 items
            if len(exif_items) > 20:
                exif_items = exif_items[:20]
                exif_items.append(f"... and {len(exif_data) - 20} more fields")
            
            return HTMLBuilder.div(
                HTMLBuilder.heading("EXIF Metadata", level=3) +
                HTMLBuilder.list(exif_items, ordered=False),
                class_name="exif-data",
            )
        
        except Exception:
            return None
