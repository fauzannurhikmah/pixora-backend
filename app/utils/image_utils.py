import io
from PIL import Image
from fastapi import Response


def bytes_to_pil(data: bytes) -> Image.Image:
    return Image.open(io.BytesIO(data))


def pil_to_bytes(img: Image.Image, format: str = "PNG", **kwargs) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format=format, **kwargs)
    return buf.getvalue()


def image_response(img_bytes: bytes, filename: str, media_type: str = "image/png") -> Response:
    return Response(
        content=img_bytes,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def get_image_info(img: Image.Image) -> dict:
    return {
        "width": img.width,
        "height": img.height,
        "mode": img.mode,
        "format": img.format,
    }
