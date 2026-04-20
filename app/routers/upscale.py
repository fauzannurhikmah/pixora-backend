import time
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import Response

from app.dependencies import validate_image_file, read_image_bytes
from app.services.upscale_service import upscale_image
from app.utils.image_utils import bytes_to_pil, pil_to_bytes, image_response

router = APIRouter(tags=["upscale"])


@router.post("/upscale")
async def upscale(
    file: UploadFile = Depends(validate_image_file),
    scale: str = Form("2x"),
) -> Response:
    if scale not in ("2x", "4x"):
        raise HTTPException(status_code=400, detail="scale must be '2x' or '4x'.")

    img_bytes = await read_image_bytes(file)
    try:
        img = bytes_to_pil(img_bytes)
        result = upscale_image(img, scale)
        output = pil_to_bytes(result, "PNG")
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Image processing failed.") from exc

    filename = f"pixora_upscale_{int(time.time())}.png"
    return image_response(output, filename, "image/png")
