import json
from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.dependencies import validate_image_file, read_image_bytes
from app.services.convert_service import FORMAT_MAP
from app.services.queue_task_service import build_payload
from app.services.redis_queue_service import QueueServiceError, enqueue_job

router = APIRouter(tags=["convert"])

ALLOWED_FORMATS = list(FORMAT_MAP.keys())


@router.post("/convert")
async def convert(
    file: UploadFile = Depends(validate_image_file),
    format: str = Form("PNG"),
) -> JSONResponse:
    if format.upper() not in ALLOWED_FORMATS:
        raise HTTPException(
            status_code=400,
            detail=f"format must be one of: {', '.join(ALLOWED_FORMATS)}.",
        )

    img_bytes = await read_image_bytes(file)
    try:
        payload = build_payload(
            files=[(file.filename or "unknown", img_bytes)],
            tool="convert",
            options_str=json.dumps({"format": format.upper()}),
        )
        job = await enqueue_job(payload, "convert")
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return JSONResponse(content={"message": "Job queued successfully.", **job})
