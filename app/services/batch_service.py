import base64
import io
import json
from typing import Any

from PIL import Image

from app.services import (
    upscale_service,
    compress_service,
    remove_bg_service,
    remove_watermark_service,
    convert_service,
    resize_crop_service,
    auto_enhance_service,
    denoise_service,
)
from app.utils.image_utils import bytes_to_pil, pil_to_bytes


def _process_file(tool: str, img_bytes: bytes, options: dict[str, Any]) -> tuple[bytes, str]:
    img = bytes_to_pil(img_bytes)

    if tool == "upscale":
        scale = options.get("scale", "2x")
        result = upscale_service.upscale_image(img, scale)
        return pil_to_bytes(result, "PNG"), "image/png"

    elif tool == "compress":
        quality = int(options.get("quality", 80))
        result_bytes = compress_service.compress_image(img, quality)
        return result_bytes, "image/jpeg"

    elif tool == "remove-bg":
        result_bytes = remove_bg_service.remove_background(img_bytes)
        return result_bytes, "image/png"

    elif tool == "remove-watermark":
        result = remove_watermark_service.remove_watermark(img)
        return pil_to_bytes(result, "PNG"), "image/png"

    elif tool == "convert":
        target_format = options.get("format", "PNG")
        result_bytes, media_type = convert_service.convert_image(img, target_format)
        return result_bytes, media_type

    elif tool == "resize-crop":
        width = int(options.get("width", img.width))
        height = int(options.get("height", img.height))
        maintain_aspect = bool(options.get("maintain_aspect", False))
        result = resize_crop_service.resize_crop_image(img, width, height, maintain_aspect)
        return pil_to_bytes(result, "PNG"), "image/png"

    elif tool == "auto-enhance":
        result = auto_enhance_service.auto_enhance(img)
        return pil_to_bytes(result, "PNG"), "image/png"

    elif tool == "denoise":
        strength = options.get("strength", "medium")
        result = denoise_service.denoise_image(img, strength)
        return pil_to_bytes(result, "PNG"), "image/png"

    else:
        raise ValueError(f"Unknown tool: {tool}")


async def process_batch(
    files: list[tuple[str, bytes]],
    tool: str,
    options_str: str = "{}",
) -> dict[str, Any]:
    try:
        options = json.loads(options_str)
    except json.JSONDecodeError:
        options = {}

    results = []
    succeeded = 0
    failed = 0

    for filename, img_bytes in files:
        try:
            output_bytes, mime_type = _process_file(tool, img_bytes, options)
            output_base64 = base64.b64encode(output_bytes).decode("utf-8")
            results.append(
                {
                    "filename": filename,
                    "status": "done",
                    "output_base64": output_base64,
                    "mime_type": mime_type,
                }
            )
            succeeded += 1
        except Exception as exc:
            results.append(
                {
                    "filename": filename,
                    "status": "error",
                    "error": str(exc),
                    "output_base64": None,
                    "mime_type": None,
                }
            )
            failed += 1

    return {
        "results": results,
        "total": len(files),
        "succeeded": succeeded,
        "failed": failed,
    }
