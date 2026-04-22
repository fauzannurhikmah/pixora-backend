from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.dependencies import validate_image_file, read_image_bytes
from app.services.queue_task_service import build_payload
from app.services.redis_queue_service import QueueServiceError, enqueue_job

router = APIRouter(tags=["auto-enhance"])


@router.post("/auto-enhance")
async def auto_enhance_endpoint(
    file: UploadFile = Depends(validate_image_file),
) -> JSONResponse:
    img_bytes = await read_image_bytes(file)
    try:
        payload = build_payload(
            files=[(file.filename or "unknown", img_bytes)],
            tool="auto-enhance",
            options_str="{}",
        )
        job = await enqueue_job(payload, "auto-enhance")
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return JSONResponse(content={"message": "Job queued successfully.", **job})
