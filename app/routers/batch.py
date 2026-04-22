from typing import List
from fastapi import APIRouter, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.services.queue_task_service import SUPPORTED_TOOLS, build_payload
from app.services.redis_queue_service import QueueServiceError, enqueue_job

router = APIRouter(tags=["batch"])


@router.post("/batch")
async def batch(
    files: List[UploadFile],
    tool: str = Form(...),
    options: str = Form("{}"),
) -> JSONResponse:
    normalized_tool = tool.strip().lower().replace("_", "-")
    if normalized_tool not in SUPPORTED_TOOLS:
        raise HTTPException(status_code=400, detail=f"tool must be one of: {', '.join(sorted(SUPPORTED_TOOLS))}.")

    if not files:
        raise HTTPException(status_code=400, detail="At least one file is required.")

    file_data: list[tuple[str, bytes]] = []
    for f in files:
        if not f.content_type or not f.content_type.startswith("image/"):
            raise HTTPException(
                status_code=400,
                detail=f"File '{f.filename}' is not a valid image.",
            )
        contents = await f.read()
        file_data.append((f.filename or "unknown", contents))

    payload = build_payload(file_data, normalized_tool, options)
    try:
        job = await enqueue_job(payload, normalized_tool)
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return JSONResponse(content={"message": "Job queued successfully.", **job})
