import io
from PIL import Image

FORMAT_MAP: dict[str, tuple[str, str]] = {
    "PNG": ("PNG", "image/png"),
    "JPEG": ("JPEG", "image/jpeg"),
    "JPG": ("JPEG", "image/jpeg"),
    "WEBP": ("WEBP", "image/webp"),
    "BMP": ("BMP", "image/bmp"),
    "TIFF": ("TIFF", "image/tiff"),
    "GIF": ("GIF", "image/gif"),
}


def convert_image(img: Image.Image, target_format: str) -> tuple[bytes, str]:
    fmt, media_type = FORMAT_MAP.get(target_format.upper(), ("PNG", "image/png"))
    if fmt == "JPEG" and img.mode in ("RGBA", "P", "LA"):
        img = img.convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue(), media_type
