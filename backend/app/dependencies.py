from fastapi import UploadFile, HTTPException
from app.config import get_settings


async def validate_image_file(file: UploadFile) -> UploadFile:
    settings = get_settings()

    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image.")

    contents = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File size exceeds the maximum allowed size of {settings.max_upload_size_mb} MB.",
        )

    await file.seek(0)
    return file


async def read_image_bytes(file: UploadFile) -> bytes:
    return await file.read()
