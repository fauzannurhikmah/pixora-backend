from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.dependencies import validate_image_file, read_image_bytes
from app.services.queue_task_service import build_payload
from app.services.redis_queue_service import QueueServiceError, enqueue_job

router = APIRouter(tags=["remove-bg"])


@router.post("/remove-bg")
async def remove_bg(
    file: UploadFile = Depends(validate_image_file),
) -> JSONResponse:
    img_bytes = await read_image_bytes(file)
    try:
        payload = build_payload(
            files=[(file.filename or "unknown", img_bytes)],
            tool="remove-bg",
            options_str="{}",
        )
        job = await enqueue_job(payload, "remove-bg")
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return JSONResponse(content={"message": "Job queued successfully.", **job})
