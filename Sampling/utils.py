# designs/utility.py

from PIL import Image
import io
from django.core.files.base import ContentFile

MAX_SIZE = (1200, 1200)
JPEG_QUALITY = 85

def compress_uploaded_image(file, original_format):
    try:
        img = Image.open(file)

        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        img.thumbnail(MAX_SIZE, Image.LANCZOS)
        output_io = io.BytesIO()

        save_kwargs = {}
        if original_format == 'JPEG':
            save_kwargs = {
                "format": 'JPEG',
                "quality": JPEG_QUALITY,
                "optimize": True,
                "progressive": True
            }
        elif original_format == 'PNG':
            save_kwargs = {
                "format": 'PNG',
                "optimize": True
            }
        elif original_format == 'WEBP':
            save_kwargs = {
                "format": 'WEBP',
                "quality": JPEG_QUALITY,
                "method": 6
            }
        else:
            return None  # unsupported

        img.save(output_io, **save_kwargs)
        return ContentFile(output_io.getvalue(), name=file.name)

    except Exception as e:
        print(f"❌ Compression error: {e}")
        return None
