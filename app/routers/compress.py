import json
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.dependencies import validate_image_file, read_image_bytes
from app.services.queue_task_service import build_payload
from app.services.redis_queue_service import QueueServiceError, enqueue_job

router = APIRouter(tags=["compress"])


@router.post("/compress")
async def compress(
    file: UploadFile = Depends(validate_image_file),
    quality: int = Form(80),
) -> JSONResponse:
    if not 10 <= quality <= 100:
        raise HTTPException(status_code=400, detail="quality must be between 10 and 100.")

    img_bytes = await read_image_bytes(file)
    try:
        payload = build_payload(
            files=[(file.filename or "unknown", img_bytes)],
            tool="compress",
            options_str=json.dumps({"quality": quality}),
        )
        job = await enqueue_job(payload, "compress")
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return JSONResponse(content={"message": "Job queued successfully.", **job})
