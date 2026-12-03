from contextlib import asynccontextmanager

from fastapi import FastAPI
from redis.asyncio import Redis

from app.api.health import router as health_router
from app.core.config import settings
from app.db.session import engine

# A lifespan handler opens a Redis client on startup. On shutdown it closes Redis and disposes the DB engine.
@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = Redis.from_url(settings.redis_url, decode_responses=True)
    yield
    await app.state.redis.aclose()
    await engine.dispose()


app = FastAPI(title="RM Copilot API", version="0.1.0", lifespan=lifespan)
app.include_router(health_router)