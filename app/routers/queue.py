from typing import List

from fastapi import APIRouter, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.services.redis_queue_service import (
    QueueServiceError,
    enqueue_job,
    get_queue_monitoring_summary,
    get_job_result,
    get_job_status,
)
from app.services.queue_task_service import SUPPORTED_TOOLS, build_payload

router = APIRouter(tags=["queue"])

ALLOWED_TOOLS = SUPPORTED_TOOLS


@router.post("/queue/enqueue")
async def enqueue_image_job(
    files: List[UploadFile],
    tool: str = Form(...),
    options: str = Form("{}"),
) -> JSONResponse:
    normalized_tool = tool.strip().lower().replace("_", "-")
    if normalized_tool not in ALLOWED_TOOLS:
        raise HTTPException(status_code=400, detail=f"tool must be one of: {', '.join(sorted(ALLOWED_TOOLS))}.")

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

    return JSONResponse(
        content={
            "message": "Job queued successfully.",
            **job,
        }
    )


@router.get("/queue/status/{job_id}")
async def queue_status(job_id: str) -> JSONResponse:
    try:
        status = await get_job_status(job_id)
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if status is None:
        raise HTTPException(status_code=404, detail="Job not found or expired.")

    return JSONResponse(content=status)


@router.get("/queue/result/{job_id}")
async def queue_result(job_id: str) -> JSONResponse:
    try:
        status = await get_job_status(job_id)
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if status is None:
        raise HTTPException(status_code=404, detail="Job not found or expired.")

    try:
        payload = await get_job_result(job_id)
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if payload is None:
        raise HTTPException(status_code=404, detail="Result not found or expired.")

    if status["status"] in ("queued", "processing"):
        return JSONResponse(
            status_code=202,
            content={
                "message": "Job is still in progress.",
                "status": status,
            },
        )

    if status["status"] == "failed":
        return JSONResponse(
            status_code=200,
            content={
                "status": status,
                "error": payload.get("error") or status.get("error"),
            },
        )

    return JSONResponse(
        content={
            "status": status,
            "data": payload.get("result"),
        }
    )


@router.get("/queue/monitor")
async def queue_monitor() -> JSONResponse:
    try:
        summary = await get_queue_monitoring_summary()
    except QueueServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return JSONResponse(content=summary)
