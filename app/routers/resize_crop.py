import json
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.dependencies import validate_image_file, read_image_bytes
from app.services.queue_task_service import build_payload
from app.services.redis_queue_service import QueueServiceError, enqueue_job

router = APIRouter(tags=["resize-crop"])


@router.post("/resize-crop")
async def resize_crop(
    file: UploadFile = Depends(validate_image_file),
    width: int = Form(...),
    height: int = Form(...),
    maintain_aspect: bool = Form(False),
) -> JSONResponse:
    if width <= 0 or height <= 0:
        raise HTTPException(status_code=400, detail="width and height must be positive integers.")

    img_bytes = await read_image_bytes(file)
    try:
        payload = build_payload(
            files=[(file.filename or "unknown", img_bytes)],
            tool="resize-crop",
            options_str=json.dumps(
                {
                    "width": width,
                    "height": height,
                    "maintain_aspect": maintain_aspect,
                }
            ),
        )
        job = await enqueue_job(payload, "resize-crop")
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return JSONResponse(content={"message": "Job queued successfully.", **job})
