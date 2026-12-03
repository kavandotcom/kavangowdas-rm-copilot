import asyncio
from collections.abc import Awaitable

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.db.session import engine

router = APIRouter()

TIMEOUT_SECONDS = 2


async def _ping_db() -> None:
    async with engine.connect() as conn:
        await conn.execute(text("select 1"))


async def _check(awaitable: Awaitable) -> str:
    try:
        await asyncio.wait_for(awaitable, timeout=TIMEOUT_SECONDS)
        return "ok"
    except Exception as exc:  # report, don't crash the health endpoint
        return f"error: {type(exc).__name__}"


@router.get("/health")
async def health(request: Request) -> JSONResponse:
    db_status, redis_status = await asyncio.gather(
        _check(_ping_db()),
        _check(request.app.state.redis.ping()),
    )
    checks = {"db": db_status, "redis": redis_status}
    healthy = all(v == "ok" for v in checks.values())
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={"status": "ok" if healthy else "degraded", "checks": checks},
    )