import base64
import json
from typing import Any

from app.services.batch_service import _process_file

SUPPORTED_TOOLS = {
    "upscale",
    "compress",
    "remove-bg",
    "remove-watermark",
    "convert",
    "resize-crop",
    "auto-enhance",
    "denoise",
}


def process_queue_job_payload(payload: dict[str, Any]) -> dict[str, Any]:
    tool = payload.get("tool", "")
    options = payload.get("options", {})
    files: list[dict[str, str]] = payload.get("files", [])

    results: list[dict[str, Any]] = []
    succeeded = 0
    failed = 0

    for item in files:
        filename = item.get("filename", "unknown")
        raw = item.get("content_base64")

        if not raw:
            results.append(
                {
                    "filename": filename,
                    "status": "error",
                    "error": "Missing file payload.",
                    "output_base64": None,
                    "mime_type": None,
                }
            )
            failed += 1
            continue

        try:
            img_bytes = base64.b64decode(raw)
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
        "tool": tool,
        "results": results,
        "total": len(files),
        "succeeded": succeeded,
        "failed": failed,
    }


def build_payload(files: list[tuple[str, bytes]], tool: str, options_str: str) -> dict[str, Any]:
    normalized_tool = tool.strip().lower().replace("_", "-")

    try:
        options = json.loads(options_str or "{}")
    except json.JSONDecodeError:
        options = {}

    serialized_files = []
    for filename, content in files:
        serialized_files.append(
            {
                "filename": filename,
                "content_base64": base64.b64encode(content).decode("utf-8"),
            }
        )

    return {
        "tool": normalized_tool,
        "options": options,
        "files": serialized_files,
    }
