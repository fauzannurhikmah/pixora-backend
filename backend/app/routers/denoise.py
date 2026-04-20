import time
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import Response

from app.dependencies import validate_image_file, read_image_bytes
from app.services.denoise_service import denoise_image, STRENGTH_MAP
from app.utils.image_utils import bytes_to_pil, pil_to_bytes, image_response

router = APIRouter(tags=["denoise"])

ALLOWED_STRENGTHS = list(STRENGTH_MAP.keys())


@router.post("/denoise")
async def denoise(
    file: UploadFile = Depends(validate_image_file),
    strength: str = Form("medium"),
) -> Response:
    if strength not in ALLOWED_STRENGTHS:
        raise HTTPException(
            status_code=400,
            detail=f"strength must be one of: {', '.join(ALLOWED_STRENGTHS)}.",
        )

    img_bytes = await read_image_bytes(file)
    try:
        img = bytes_to_pil(img_bytes)
        result = denoise_image(img, strength)
        output = pil_to_bytes(result, "PNG")
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Image processing failed.") from exc

    filename = f"pixora_denoise_{int(time.time())}.png"
    return image_response(output, filename, "image/png")
