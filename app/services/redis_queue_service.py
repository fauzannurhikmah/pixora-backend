import asyncio
import json
import time
import uuid
from typing import Any

from redis.asyncio import Redis

from app.config import get_settings
from app.services.queue_task_service import process_queue_job_payload

settings = get_settings()

_redis_client: Redis | None = None
_worker_tasks: list[asyncio.Task] = []
_tool_semaphores: dict[str, asyncio.Semaphore] = {}
_tool_active_workers: dict[str, int] = {}

_HEAVY_TOOL_LIMITS = {
    "upscale": 1,
    "remove-watermark": 1,
    "remove-bg": 1,
}


class QueueServiceError(Exception):
    pass


def _job_key(job_id: str) -> str:
    return f"{settings.redis_job_key_prefix}:{job_id}"


def _job_result_key(job_id: str) -> str:
    return f"{settings.redis_job_key_prefix}:{job_id}:result"


def _normalize_tool_name(tool: str) -> str:
    return tool.strip().lower().replace("_", "-")


def _get_worker_limit_for_tool(tool: str) -> int:
    normalized = _normalize_tool_name(tool)
    if normalized in _HEAVY_TOOL_LIMITS:
        return _HEAVY_TOOL_LIMITS[normalized]
    return settings.queue_default_worker_limit


def _get_tool_semaphore(tool: str) -> asyncio.Semaphore:
    normalized = _normalize_tool_name(tool)
    sem = _tool_semaphores.get(normalized)
    if sem is None:
        sem = asyncio.Semaphore(_get_worker_limit_for_tool(normalized))
        _tool_semaphores[normalized] = sem
    return sem


def _get_tool_usage_snapshot() -> list[dict[str, Any]]:
    tools = set(_tool_semaphores.keys()) | set(_HEAVY_TOOL_LIMITS.keys()) | set(_tool_active_workers.keys())
    snapshot = []

    for tool in sorted(tools):
        limit = _get_worker_limit_for_tool(tool)
        active = _tool_active_workers.get(tool, 0)
        available = max(limit - active, 0)
        usage_percent = round((active / limit) * 100, 2) if limit > 0 else 0.0
        snapshot.append(
            {
                "tool": tool,
                "limit": limit,
                "active": active,
                "available": available,
                "usage_percent": usage_percent,
            }
        )

    return snapshot


async def get_redis() -> Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = Redis.from_url(settings.redis_url, decode_responses=True)
    return _redis_client


async def close_redis() -> None:
    global _redis_client
    if _redis_client is not None:
        await _redis_client.close()
    _redis_client = None


async def enqueue_job(payload: dict[str, Any], tool: str) -> dict[str, Any]:
    try:
        redis = await get_redis()
        now = int(time.time())
        job_id = str(uuid.uuid4())
        job_key = _job_key(job_id)
        normalized_tool = _normalize_tool_name(tool)

        await redis.hset(
            job_key,
            mapping={
                "job_id": job_id,
                "tool": normalized_tool,
                "status": "queued",
                "stage": "waiting_in_queue",
                "error": "",
                "created_at": str(now),
                "updated_at": str(now),
                "worker_limit": str(_get_worker_limit_for_tool(normalized_tool)),
            },
        )
        await redis.expire(job_key, settings.redis_job_ttl_seconds)

        await redis.set(_job_result_key(job_id), json.dumps({"payload": payload}))
        await redis.expire(_job_result_key(job_id), settings.redis_job_ttl_seconds)

        position = await redis.rpush(settings.redis_queue_key, job_id)

        return {
            "job_id": job_id,
            "tool": normalized_tool,
            "status": "queued",
            "stage": "waiting_in_queue",
            "queue_position": position,
            "worker_limit": _get_worker_limit_for_tool(normalized_tool),
        }
    except Exception as exc:
        raise QueueServiceError("Redis queue is unavailable.") from exc


async def get_job_status(job_id: str) -> dict[str, Any] | None:
    try:
        redis = await get_redis()
        job_key = _job_key(job_id)
        data = await redis.hgetall(job_key)
        if not data:
            return None

        position = None
        if data.get("status") == "queued":
            raw_pos = await redis.lpos(settings.redis_queue_key, job_id)
            if raw_pos is not None:
                position = int(raw_pos) + 1

        result_key = _job_result_key(job_id)
        has_result = await redis.exists(result_key)

        return {
            "job_id": data.get("job_id", job_id),
            "tool": data.get("tool"),
            "status": data.get("status", "unknown"),
            "stage": data.get("stage", "unknown"),
            "queue_position": position,
            "worker_limit": int(data.get("worker_limit", "0") or 0),
            "error": data.get("error") or None,
            "created_at": int(data.get("created_at", "0") or 0),
            "updated_at": int(data.get("updated_at", "0") or 0),
            "result_ready": bool(has_result and data.get("status") in ("completed", "failed")),
        }
    except Exception as exc:
        raise QueueServiceError("Redis queue is unavailable.") from exc


async def get_job_result(job_id: str) -> dict[str, Any] | None:
    try:
        redis = await get_redis()
        data = await redis.get(_job_result_key(job_id))
        if not data:
            return None
        return json.loads(data)
    except Exception as exc:
        raise QueueServiceError("Redis queue is unavailable.") from exc


async def get_queue_monitoring_summary() -> dict[str, Any]:
    try:
        redis = await get_redis()

        queue_job_ids = await redis.lrange(settings.redis_queue_key, 0, -1)
        queued_per_tool: dict[str, int] = {}

        if queue_job_ids:
            pipe = redis.pipeline()
            for job_id in queue_job_ids:
                pipe.hget(_job_key(job_id), "tool")
            queued_tools = await pipe.execute()

            for tool in queued_tools:
                normalized_tool = _normalize_tool_name(tool or "unknown")
                queued_per_tool[normalized_tool] = queued_per_tool.get(normalized_tool, 0) + 1

        processing_per_tool: dict[str, int] = {}
        pattern = f"{settings.redis_job_key_prefix}:*"
        job_keys = [key for key in await redis.keys(pattern) if not key.endswith(":result")]

        if job_keys:
            pipe = redis.pipeline()
            for key in job_keys:
                pipe.hmget(key, ["tool", "status"])
            rows = await pipe.execute()

            for row in rows:
                tool, status = row
                if status == "processing":
                    normalized_tool = _normalize_tool_name(tool or "unknown")
                    processing_per_tool[normalized_tool] = processing_per_tool.get(normalized_tool, 0) + 1

        by_tool_usage = _get_tool_usage_snapshot()
        active_workers_total = sum(item["active"] for item in by_tool_usage)
        max_workers = settings.queue_max_workers
        worker_usage_percent = round((active_workers_total / max_workers) * 100, 2) if max_workers > 0 else 0.0

        alive_workers = len([task for task in _worker_tasks if not task.done()])

        return {
            "queue": {
                "queued_total": len(queue_job_ids),
                "queued_per_tool": queued_per_tool,
                "processing_total": sum(processing_per_tool.values()),
                "processing_per_tool": processing_per_tool,
            },
            "workers": {
                "pool_size": max_workers,
                "alive_workers": alive_workers,
                "active_workers": active_workers_total,
                "available_workers": max(max_workers - active_workers_total, 0),
                "usage_percent": worker_usage_percent,
                "default_tool_limit": settings.queue_default_worker_limit,
                "by_tool": by_tool_usage,
            },
        }
    except Exception as exc:
        raise QueueServiceError("Redis queue is unavailable.") from exc


async def _set_job_state(job_id: str, status: str, stage: str, error: str = "") -> None:
    redis = await get_redis()
    job_key = _job_key(job_id)
    now = int(time.time())
    await redis.hset(
        job_key,
        mapping={
            "status": status,
            "stage": stage,
            "error": error,
            "updated_at": str(now),
        },
    )
    await redis.expire(job_key, settings.redis_job_ttl_seconds)


async def _process_next_job() -> None:
    redis = await get_redis()
    job_id = await redis.lpop(settings.redis_queue_key)
    if not job_id:
        await asyncio.sleep(settings.queue_poll_interval_seconds)
        return

    raw = await redis.get(_job_result_key(job_id))
    if not raw:
        await _set_job_state(job_id, "failed", "payload_not_found", "Queue payload expired.")
        return

    try:
        payload_doc = json.loads(raw)
        payload = payload_doc.get("payload", {})
        tool = _normalize_tool_name(payload.get("tool", ""))
        semaphore = _get_tool_semaphore(tool)

        await _set_job_state(job_id, "processing", "waiting_worker_slot")
        async with semaphore:
            _tool_active_workers[tool] = _tool_active_workers.get(tool, 0) + 1
            try:
                await _set_job_state(job_id, "processing", "image_processing")
                result = await asyncio.to_thread(process_queue_job_payload, payload)

                await redis.set(_job_result_key(job_id), json.dumps({"result": result}))
                await redis.expire(_job_result_key(job_id), settings.redis_job_ttl_seconds)

                if result.get("failed", 0) > 0:
                    await _set_job_state(job_id, "completed", "completed_with_errors")
                else:
                    await _set_job_state(job_id, "completed", "completed")
            finally:
                next_active = _tool_active_workers.get(tool, 0) - 1
                if next_active > 0:
                    _tool_active_workers[tool] = next_active
                else:
                    _tool_active_workers.pop(tool, None)
    except Exception as exc:
        await redis.set(
            _job_result_key(job_id),
            json.dumps({"error": str(exc)}),
            ex=settings.redis_job_ttl_seconds,
        )
        await _set_job_state(job_id, "failed", "processing_failed", str(exc))


async def _worker_loop() -> None:
    while True:
        try:
            await _process_next_job()
        except asyncio.CancelledError:
            raise
        except Exception:
            await asyncio.sleep(settings.queue_poll_interval_seconds)


async def start_queue_worker() -> None:
    global _worker_tasks
    if _worker_tasks:
        active = [task for task in _worker_tasks if not task.done()]
        if active:
            _worker_tasks = active
            return

    _worker_tasks = []
    for _ in range(settings.queue_max_workers):
        _worker_tasks.append(asyncio.create_task(_worker_loop()))


async def stop_queue_worker() -> None:
    global _worker_tasks
    for task in _worker_tasks:
        task.cancel()

    for task in _worker_tasks:
        try:
            await task
        except asyncio.CancelledError:
            pass

    _worker_tasks = []
