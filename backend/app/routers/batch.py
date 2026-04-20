from typing import List
from fastapi import APIRouter, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from app.services.batch_service import process_batch

router = APIRouter(tags=["batch"])


@router.post("/batch")
async def batch(
    files: List[UploadFile],
    tool: str = Form(...),
    options: str = Form("{}"),
) -> JSONResponse:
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

    try:
        result = await process_batch(file_data, tool, options)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Batch processing failed.") from exc

    return JSONResponse(content=result)
