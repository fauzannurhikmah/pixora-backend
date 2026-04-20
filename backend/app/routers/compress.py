import time
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import Response

from app.dependencies import validate_image_file, read_image_bytes
from app.services.compress_service import compress_image
from app.utils.image_utils import bytes_to_pil, image_response

router = APIRouter(tags=["compress"])


@router.post("/compress")
async def compress(
    file: UploadFile = Depends(validate_image_file),
    quality: int = Form(80),
) -> Response:
    if not 10 <= quality <= 100:
        raise HTTPException(status_code=400, detail="quality must be between 10 and 100.")

    img_bytes = await read_image_bytes(file)
    try:
        img = bytes_to_pil(img_bytes)
        output = compress_image(img, quality)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Image processing failed.") from exc

    filename = f"pixora_compress_{int(time.time())}.jpg"
    return image_response(output, filename, "image/jpeg")
