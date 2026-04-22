import json
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.dependencies import validate_image_file, read_image_bytes
from app.services.denoise_service import STRENGTH_MAP
from app.services.queue_task_service import build_payload
from app.services.redis_queue_service import QueueServiceError, enqueue_job

router = APIRouter(tags=["denoise"])

ALLOWED_STRENGTHS = list(STRENGTH_MAP.keys())


@router.post("/denoise")
async def denoise(
    file: UploadFile = Depends(validate_image_file),
    strength: str = Form("medium"),
) -> JSONResponse:
    if strength not in ALLOWED_STRENGTHS:
        raise HTTPException(
            status_code=400,
            detail=f"strength must be one of: {', '.join(ALLOWED_STRENGTHS)}.",
        )

    img_bytes = await read_image_bytes(file)
    try:
        payload = build_payload(
            files=[(file.filename or "unknown", img_bytes)],
            tool="denoise",
            options_str=json.dumps({"strength": strength}),
        )
        job = await enqueue_job(payload, "denoise")
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return JSONResponse(content={"message": "Job queued successfully.", **job})
