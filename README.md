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

| Variable              | Default                   | Description                         |
|-----------------------|---------------------------|-------------------------------------|
| `APP_ENV`             | `development`             | Environment (`development`/`production`) |
| `APP_HOST`            | `0.0.0.0`                 | Host to bind                        |
| `APP_PORT`            | `8000`                    | Port to listen on                   |
| `MAX_UPLOAD_SIZE_MB`  | `20`                      | Maximum upload file size in MB      |
| `CORS_ORIGINS`        | `http://localhost:3000`   | Comma-separated list of allowed origins |

## API Endpoints

| Method | Endpoint               | Parameters                                                                                 | Description                      |
|--------|------------------------|--------------------------------------------------------------------------------------------|----------------------------------|
| GET    | `/`                    | –                                                                                          | Service status                   |
| GET    | `/health`              | –                                                                                          | Health check                     |
| POST   | `/api/upscale`         | `file` (image), `scale` ("2x"\|"4x", default "2x")                                        | Upscale image                    |
| POST   | `/api/compress`        | `file` (image), `quality` (10–100, default 80)                                             | Compress to JPEG                 |
| POST   | `/api/remove-bg`       | `file` (image)                                                                             | Remove background (returns PNG)  |
| POST   | `/api/remove-watermark`| `file` (image)                                                                             | Remove bright watermarks         |
| POST   | `/api/convert`         | `file` (image), `format` ("PNG"\|"JPEG"\|"WEBP"\|"BMP"\|"TIFF"\|"GIF", default "PNG")    | Convert format                   |
| POST   | `/api/resize-crop`     | `file` (image), `width` (int), `height` (int), `maintain_aspect` (bool, default false)    | Resize and/or crop               |
| POST   | `/api/auto-enhance`    | `file` (image)                                                                             | Auto contrast/color/sharpen      |
| POST   | `/api/denoise`         | `file` (image), `strength` ("light"\|"medium"\|"strong", default "medium")                | Noise reduction                  |
| POST   | `/api/batch`           | `files` (images[]), `tool` (tool id), `options` (JSON string, default "{}")               | Batch processing                 |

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

The frontend Next.js app running on `http://localhost:3000` is allowed by default via the `CORS_ORIGINS` environment variable.  
To allow additional origins, set a comma-separated list:

```env
CORS_ORIGINS=http://localhost:3000,https://pixora.example.com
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
    │   └── batch.py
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
    │   └── batch_service.py
    └── utils/
        ├── __init__.py
        └── image_utils.py
```
