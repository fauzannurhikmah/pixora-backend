import json
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.dependencies import validate_image_file, read_image_bytes
from app.services.queue_task_service import build_payload
from app.services.redis_queue_service import QueueServiceError, enqueue_job

router = APIRouter(tags=["upscale"])


@router.post("/upscale")
async def upscale(
    file: UploadFile = Depends(validate_image_file),
    scale: str = Form("2x"),
) -> JSONResponse:
    if scale not in ("2x", "4x"):
        raise HTTPException(status_code=400, detail="scale must be '2x' or '4x'.")

    img_bytes = await read_image_bytes(file)
    try:
        payload = build_payload(
            files=[(file.filename or "unknown", img_bytes)],
            tool="upscale",
            options_str=json.dumps({"scale": scale}),
        )
        job = await enqueue_job(payload, "upscale")
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return JSONResponse(content={"message": "Job queued successfully.", **job})
