import time
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import Response

from app.dependencies import validate_image_file, read_image_bytes
from app.services.resize_crop_service import resize_crop_image
from app.utils.image_utils import bytes_to_pil, pil_to_bytes, image_response

router = APIRouter(tags=["resize-crop"])


@router.post("/resize-crop")
async def resize_crop(
    file: UploadFile = Depends(validate_image_file),
    width: int = Form(...),
    height: int = Form(...),
    maintain_aspect: bool = Form(False),
) -> Response:
    if width <= 0 or height <= 0:
        raise HTTPException(status_code=400, detail="width and height must be positive integers.")

    img_bytes = await read_image_bytes(file)
    try:
        img = bytes_to_pil(img_bytes)
        result = resize_crop_image(img, width, height, maintain_aspect)
        output = pil_to_bytes(result, "PNG")
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Image processing failed.") from exc

    filename = f"pixora_resize_crop_{int(time.time())}.png"
    return image_response(output, filename, "image/png")
