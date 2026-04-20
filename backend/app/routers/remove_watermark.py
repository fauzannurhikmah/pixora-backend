import time
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import Response

from app.dependencies import validate_image_file, read_image_bytes
from app.services.remove_watermark_service import remove_watermark
from app.utils.image_utils import bytes_to_pil, pil_to_bytes, image_response

router = APIRouter(tags=["remove-watermark"])


@router.post("/remove-watermark")
async def remove_watermark_endpoint(
    file: UploadFile = Depends(validate_image_file),
) -> Response:
    img_bytes = await read_image_bytes(file)
    try:
        img = bytes_to_pil(img_bytes)
        result = remove_watermark(img)
        output = pil_to_bytes(result, "PNG")
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Image processing failed.") from exc

    filename = f"pixora_remove_watermark_{int(time.time())}.png"
    return image_response(output, filename, "image/png")
