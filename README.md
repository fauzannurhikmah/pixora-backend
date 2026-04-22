# Pixora Backend

Python FastAPI backend for the Pixora image processing workspace.

## Tech Stack

- **Python 3.11+**
- **FastAPI** – modern, high-performance web framework
- **Uvicorn** – ASGI server
- **Pillow** – image processing (resize, compress, convert, enhance)
- **OpenCV (headless)** – advanced operations (denoise, watermark removal)
- **rembg** – AI-based background removal
- **python-multipart** – multipart form data (file uploads)
- **Redis** – background queue and job status tracking

## Prerequisites

- Python 3.11 or higher
- pip

## Setup & Installation

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` as needed (see [Configuration](#configuration) below).

## Running

```bash
uvicorn main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`.  
Interactive docs (Swagger UI): `http://localhost:8000/docs`

## Configuration

| Variable                      | Default                    | Description                              |
| ----------------------------- | -------------------------- | ---------------------------------------- |
| `APP_ENV`                     | `development`              | Environment (`development`/`production`) |
| `APP_HOST`                    | `0.0.0.0`                  | Host to bind                             |
| `APP_PORT`                    | `8000`                     | Port to listen on                        |
| `MAX_UPLOAD_SIZE_MB`          | `20`                       | Maximum upload file size in MB           |
| `FRONTEND_URL`                | `http://localhost:3000`    | Comma-separated list of allowed origins  |
| `REDIS_URL`                   | `redis://localhost:6379/0` | Redis connection URL                     |
| `REDIS_QUEUE_KEY`             | `pixora:queue:jobs`        | Redis list key for pending jobs          |
| `REDIS_JOB_KEY_PREFIX`        | `pixora:job`               | Prefix for Redis job metadata keys       |
| `REDIS_JOB_TTL_SECONDS`       | `3600`                     | Job metadata/result expiration time      |
| `QUEUE_POLL_INTERVAL_SECONDS` | `0.2`                      | Worker polling interval                  |
| `QUEUE_MAX_WORKERS`           | `4`                        | Number of queue worker loops             |
| `QUEUE_DEFAULT_WORKER_LIMIT`  | `2`                        | Per-tool default parallel processing cap |

## API Endpoints

| Method | Endpoint                     | Parameters                                                                             | Description                       |
| ------ | ---------------------------- | -------------------------------------------------------------------------------------- | --------------------------------- |
| GET    | `/`                          | –                                                                                      | Service status                    |
| GET    | `/health`                    | –                                                                                      | Health check                      |
| POST   | `/api/upscale`               | `file` (image), `scale` ("2x"\|"4x", default "2x")                                     | Queue job for upscale             |
| POST   | `/api/compress`              | `file` (image), `quality` (10–100, default 80)                                         | Queue job for compression         |
| POST   | `/api/remove-bg`             | `file` (image)                                                                         | Queue job for remove background   |
| POST   | `/api/remove-watermark`      | `file` (image)                                                                         | Queue job for watermark removal   |
| POST   | `/api/convert`               | `file` (image), `format` ("PNG"\|"JPEG"\|"WEBP"\|"BMP"\|"TIFF"\|"GIF", default "PNG")  | Queue job for conversion          |
| POST   | `/api/resize-crop`           | `file` (image), `width` (int), `height` (int), `maintain_aspect` (bool, default false) | Queue job for resize/crop         |
| POST   | `/api/auto-enhance`          | `file` (image)                                                                         | Queue job for auto enhance        |
| POST   | `/api/denoise`               | `file` (image), `strength` ("light"\|"medium"\|"strong", default "medium")             | Queue job for denoise             |
| POST   | `/api/batch`                 | `files` (images[]), `tool` (tool id), `options` (JSON string, default "{}")            | Queue batch job                   |
| POST   | `/api/queue/enqueue`         | `files` (images[]), `tool`, `options` (JSON string, default "{}")                      | Add job to Redis queue            |
| GET    | `/api/queue/status/{job_id}` | –                                                                                      | Get queue status for frontend     |
| GET    | `/api/queue/result/{job_id}` | –                                                                                      | Get processing result             |
| GET    | `/api/queue/monitor`         | –                                                                                      | Queue summary for admin dashboard |

### Queue Flow (Frontend)

1. Call `POST /api/queue/enqueue` or any legacy processing endpoint to create queue job.
2. Poll `GET /api/queue/status/{job_id}` to display states like `queued`, `processing`, `completed`, or `failed`.
3. After status is `completed` or `failed`, call `GET /api/queue/result/{job_id}`.

### Smart Worker Limits

- Heavy tools are locked to single concurrency per tool: `upscale`, `remove-watermark`, `remove-bg` use worker limit = 1.
- Non-heavy tools use `QUEUE_DEFAULT_WORKER_LIMIT`.
- Overall worker loops are controlled by `QUEUE_MAX_WORKERS`.

### Queue Monitoring (Admin)

Use `GET /api/queue/monitor` to get a compact dashboard snapshot:

- queued total and queued per tool
- processing total and processing per tool
- worker pool usage and per-tool worker usage

Example response:

```json
{
  "queue": {
    "queued_total": 3,
    "queued_per_tool": {
      "upscale": 2,
      "compress": 1
    },
    "processing_total": 2,
    "processing_per_tool": {
      "remove-bg": 1,
      "denoise": 1
    }
  },
  "workers": {
    "pool_size": 4,
    "alive_workers": 4,
    "active_workers": 2,
    "available_workers": 2,
    "usage_percent": 50.0,
    "default_tool_limit": 2,
    "by_tool": [
      {
        "tool": "remove-bg",
        "limit": 1,
        "active": 1,
        "available": 0,
        "usage_percent": 100.0
      },
      {
        "tool": "denoise",
        "limit": 2,
        "active": 1,
        "available": 1,
        "usage_percent": 50.0
      }
    ]
  }
}
```

Example enqueue response:

```json
{
  "message": "Job queued successfully.",
  "job_id": "f5e6c32a-cbe0-4e0f-a068-273f7b5e1c22",
  "status": "queued",
  "stage": "waiting_in_queue",
  "queue_position": 1
}
```

Example status response:

```json
{
  "job_id": "f5e6c32a-cbe0-4e0f-a068-273f7b5e1c22",
  "tool": "upscale",
  "status": "processing",
  "stage": "image_processing",
  "queue_position": null,
  "error": null,
  "created_at": 1776900307,
  "updated_at": 1776900308,
  "result_ready": false
}
```

### Batch Response Format

```json
{
  "results": [
    {
      "filename": "photo.jpg",
      "status": "done",
      "output_base64": "...",
      "mime_type": "image/png"
    }
  ],
  "total": 3,
  "succeeded": 3,
  "failed": 0
}
```

On per-file error, `status` will be `"error"` and an `"error"` field will contain the message.

## CORS & Frontend Integration

The frontend Next.js app running on `http://localhost:3000` is allowed by default via the `FRONTEND_URL` environment variable.  
To allow additional origins, set a comma-separated list:

```env
FRONTEND_URL=http://localhost:3000,https://pixora.example.com
```

## Project Structure

```
backend/
├── main.py                         # FastAPI app entry point
├── requirements.txt
├── .env.example
├── README.md
└── app/
    ├── __init__.py
    ├── config.py                   # Pydantic settings
    ├── dependencies.py             # FastAPI dependencies (file validation)
    ├── routers/
    │   ├── __init__.py
    │   ├── upscale.py
    │   ├── compress.py
    │   ├── remove_bg.py
    │   ├── remove_watermark.py
    │   ├── convert.py
    │   ├── resize_crop.py
    │   ├── auto_enhance.py
    │   ├── denoise.py
    │   ├── batch.py
    │   └── queue.py
    ├── services/
    │   ├── __init__.py
    │   ├── upscale_service.py
    │   ├── compress_service.py
    │   ├── remove_bg_service.py
    │   ├── remove_watermark_service.py
    │   ├── convert_service.py
    │   ├── resize_crop_service.py
    │   ├── auto_enhance_service.py
    │   ├── denoise_service.py
    │   ├── batch_service.py
    │   ├── queue_task_service.py
    │   └── redis_queue_service.py
    └── utils/
        ├── __init__.py
        └── image_utils.py
```
