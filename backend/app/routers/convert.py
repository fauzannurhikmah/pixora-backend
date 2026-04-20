import time
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import Response

from app.dependencies import validate_image_file, read_image_bytes
from app.services.convert_service import convert_image, FORMAT_MAP
from app.utils.image_utils import bytes_to_pil, image_response

router = APIRouter(tags=["convert"])

ALLOWED_FORMATS = list(FORMAT_MAP.keys())


@router.post("/convert")
async def convert(
    file: UploadFile = Depends(validate_image_file),
    format: str = Form("PNG"),
) -> Response:
    if format.upper() not in ALLOWED_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"format must be one of: {', '.join(ALLOWED_FORMATS)}.",
        )

    img_bytes = await read_image_bytes(file)
    try:
        img = bytes_to_pil(img_bytes)
        output, media_type = convert_image(img, format)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Image processing failed.") from exc

    ext = format.lower()
    filename = f"pixora_convert_{int(time.time())}.{ext}"
    return image_response(output, filename, media_type)
