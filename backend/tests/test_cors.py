"""CORS: the browser only lets the React page read API responses if the API says so.

The preflight (OPTIONS) is answered by the middleware alone, so these tests need no
database or Redis.
"""

from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings

client = TestClient(app)  # not used as a context manager, so the lifespan (DB/Redis) is skipped


def preflight(origin: str):
    return client.options(
        "/health",
        headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
    )


def test_allowed_origin_gets_the_header():
    origin = settings.cors_origins[0]
    res = preflight(origin)
    assert res.status_code == 200
    assert res.headers["access-control-allow-origin"] == origin


def test_unknown_origin_gets_no_permission():
    res = preflight("http://evil.example")
    assert "access-control-allow-origin" not in res.headers


def test_default_origins_cover_the_vite_dev_server():
    assert "http://localhost:5173" in settings.cors_origins
