import time
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import Response

from app.dependencies import validate_image_file, read_image_bytes
from app.services.remove_bg_service import remove_background
from app.utils.image_utils import image_response

router = APIRouter(tags=["remove-bg"])


@router.post("/remove-bg")
async def remove_bg(
    file: UploadFile = Depends(validate_image_file),
) -> Response:
    img_bytes = await read_image_bytes(file)
    try:
        output = remove_background(img_bytes)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Image processing failed.") from exc

    filename = f"pixora_remove_bg_{int(time.time())}.png"
    return image_response(output, filename, "image/png")
