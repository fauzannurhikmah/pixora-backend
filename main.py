from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

from app.config import get_settings
from app.routers import (
    upscale,
    compress,
    remove_bg,
    remove_watermark,
    convert,
    resize_crop,
    auto_enhance,
    denoise,
    batch,
    queue,
)
from app.services.redis_queue_service import start_queue_worker, stop_queue_worker, close_redis

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await start_queue_worker()
    try:
        yield
    finally:
        await stop_queue_worker()
        await close_redis()


app = FastAPI(title="Pixora API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_url_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upscale.router, prefix="/api")
app.include_router(compress.router, prefix="/api")
app.include_router(remove_bg.router, prefix="/api")
app.include_router(remove_watermark.router, prefix="/api")
app.include_router(convert.router, prefix="/api")
app.include_router(resize_crop.router, prefix="/api")
app.include_router(auto_enhance.router, prefix="/api")
app.include_router(denoise.router, prefix="/api")
app.include_router(batch.router, prefix="/api")
app.include_router(queue.router, prefix="/api")


@app.get("/")
async def root():
    return {"status": "ok", "service": "Pixora API"}


@app.get("/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_env == "development",
    )
