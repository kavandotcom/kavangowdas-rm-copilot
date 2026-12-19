# 05. Testing the API, and Docker Networking

**Goal of this file:** write your first automated test for `/health`, understand why the obvious version fails, and understand exactly how your app, Docker and `localhost` fit together.

**Contents**
1. Why test at all
2. pytest from zero
3. Async tests
4. Testing a FastAPI endpoint
5. The lifespan problem (and fixes)
6. Linting with ruff
7. Docker networking: what `localhost` really means
8. Reading your `docker-compose.yml` line by line
9. Useful Docker commands
10. Exercises
11. Check yourself

---

## 1. Why test at all

Your CI plan (README, Stage 6) runs tests on every push. More immediately: you're about to write Alembic migrations, a data generator, SQL validators. Each time you change something, a test tells you in two seconds whether you broke yesterday's work, instead of finding out in a demo.

---

## 2. pytest from zero

A test is a function that checks something and fails loudly if it's wrong.

```bash
cd backend
uv add --dev pytest pytest-asyncio httpx ruff
mkdir tests
```

`tests/test_math.py`:
```python
def add(a, b):
    return a + b

def test_add():
    assert add(2, 3) == 5

def test_add_negative():
    assert add(-1, 1) == 0
```

Run: `uv run pytest`
```
tests/test_math.py ..        [100%]
2 passed in 0.01s
```

Rules:
- Files named `test_*.py`, functions named `test_*`.
- Use plain `assert`. On failure pytest shows the values:
  ```
  assert add(2, 3) == 6
  E  assert 5 == 6
  ```
- `uv run pytest -x` stops at the first failure. `uv run pytest -k health` runs tests with "health" in the name. `uv run pytest -v` is verbose.

### Fixtures: reusable setup
```python
import pytest

@pytest.fixture
def employee():
    return {"name": "Asha", "location": "Bangalore"}

def test_location(employee):          # pytest sees the argument name and injects it
    assert employee["location"] == "Bangalore"
```

### Expecting an error
```python
import pytest

def test_divide_by_zero():
    with pytest.raises(ZeroDivisionError):
        1 / 0
```

### Monkeypatching: replace something temporarily
```python
def test_with_fake_function(monkeypatch):
    monkeypatch.setattr("os.getcwd", lambda: "/fake")
    import os
    assert os.getcwd() == "/fake"
# after the test, the real os.getcwd is restored automatically
```
You'll use this to replace the database and Redis with fakes.

---

## 3. Async tests

Your app code is `async`, so tests must `await` things. Add to [backend/pyproject.toml](../../backend/pyproject.toml):

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
pythonpath = ["."]
```
- `asyncio_mode = "auto"` lets you write `async def test_...` without a decorator.
- `pythonpath = ["."]` makes `import app...` work from `backend/`.

```python
import asyncio

async def test_sleep_returns():
    await asyncio.sleep(0)
    assert True
```

---

## 4. Testing a FastAPI endpoint

You could start the server and `curl` it, but tests should be fast and self-contained. `httpx` can call your app **in memory**, with no port or server.

```python
from httpx import ASGITransport, AsyncClient
from app.main import app

async def test_health_returns_json():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
    assert response.status_code in (200, 503)
    assert set(response.json()["checks"]) == {"db", "redis"}
```

**Run it. It will fail.** Likely with:
```
AttributeError: 'State' object has no attribute 'redis'
```
Understanding why is the most useful part of this file.

---

## 5. The lifespan problem (and fixes)

Look at [backend/app/main.py](../../backend/app/main.py):

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = Redis.from_url(settings.redis_url, decode_responses=True)
    yield
    await app.state.redis.aclose()
    await engine.dispose()
```
The Redis client is created in the **lifespan** function, which runs when the server **starts**. When uvicorn runs your app, it triggers startup. But `ASGITransport` in a test only sends requests, it doesn't run startup. So `app.state.redis` was never set, and the `/health` handler crashes when it reads `request.app.state.redis`.

### Fix A: set a fake Redis yourself (best for unit tests)
```python
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.api import health as health_module


class FakeRedis:
    def __init__(self, ok: bool = True):
        self.ok = ok

    async def ping(self):
        if not self.ok:
            raise ConnectionError("redis down")
        return True


@pytest.fixture
async def client(monkeypatch):
    async def fake_db_ok():
        return None

    monkeypatch.setattr(health_module, "_ping_db", fake_db_ok)
    app.state.redis = FakeRedis(ok=True)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def test_health_ok(client):
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "checks": {"db": "ok", "redis": "ok"}}


async def test_health_degraded_when_redis_down(client):
    app.state.redis = FakeRedis(ok=False)
    response = await client.get("/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["checks"]["db"] == "ok"
    assert body["checks"]["redis"].startswith("error")
```

Why this works: `health()` calls `_ping_db()` by looking it up in the `health` module at call time, so `monkeypatch.setattr(health_module, "_ping_db", ...)` replaces it. This test needs no Docker at all.

This is the point of designing small functions like `_ping_db` and `_check`: they're easy to replace.

### Fix B: run the real lifespan (for integration tests)
`ASGITransport` doesn't trigger lifespan; the `asgi-lifespan` package does:
```bash
uv add --dev asgi-lifespan
```
```python
from asgi_lifespan import LifespanManager

async def test_health_real_services():
    async with LifespanManager(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as c:
            response = await c.get("/health")
    assert response.status_code == 200      # requires Docker services running
```
This talks to your real Postgres and Redis, so it only passes when `docker compose up` is running. Mark such tests as "integration" and keep them separate from fast unit tests.

### Which to use when
| Kind | Uses real services? | Speed | Use for |
| --- | --- | --- | --- |
| Unit (Fix A) | no, fakes | milliseconds | logic, error branches, CI without Docker |
| Integration (Fix B) | yes | slower | confirming everything is wired together |

---

## 6. Linting with ruff

**ruff** is a very fast tool that finds style problems and likely bugs, and formats code.

```bash
uv run ruff check .          # report problems
uv run ruff check . --fix    # auto-fix what's safe
uv run ruff format .         # reformat code consistently
```
Example catches: unused imports, undefined names, import order. Configure in `pyproject.toml`:
```toml
[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "B"]     # pycodestyle errors, pyflakes, import sorting, bugbear
```
Run it before each commit. Your Stage 6 CI will run `ruff check` and `pytest` on every push.

---

## 7. Docker networking: what `localhost` really means

### The core idea
**`localhost` means "this machine", where "this machine" is whoever is asking.**

- When code runs on your Mac, `localhost` is your Mac.
- When code runs *inside a container*, `localhost` is that container, an almost empty little computer of its own.

Today your layout is:

```
┌─────────────────────────── Your Mac ───────────────────────────┐
│                                                                │
│  uvicorn (FastAPI)        browser (React, :5173)               │
│        │                                                       │
│        │ connects to localhost:5432                            │
│        ▼                                                       │
│   port 5432  ──(published by Docker)──►  ┌──────── rm-db ─────┐│
│   port 6379  ──(published by Docker)──►  │ Postgres on 5432   ││
│                                          └────────────────────┘│
│                                          ┌────── rm-redis ────┐│
│                                          │ Redis on 6379      ││
│                                          └────────────────────┘│
└────────────────────────────────────────────────────────────────┘
```
Your API runs on the Mac, so it reaches the databases through **published ports**.

### Published ports
In the compose file:
```yaml
ports:
  - "5432:5432"      # "HOST_PORT:CONTAINER_PORT"
```
This means: "traffic arriving at port 5432 on the Mac is forwarded to port 5432 inside the container."

You could write `"5433:5432"` to make Postgres appear on Mac port **5433** while it still listens on 5432 inside. That's the fix if something else on your Mac already uses 5432 (like a Postgres installed via Homebrew). Then `POSTGRES_PORT=5433` goes in `.env`.

### What changes when the API runs in a container (Stage 8)
If the API were also a container, its `localhost:5432` would point at **itself**, where nothing listens. Compose creates a private network where each service is reachable **by its service name**:

```
┌──────────── compose network ────────────┐
│  api container ──► db:5432     (service name "db")      │
│                └─► redis:6379  (service name "redis")   │
└─────────────────────────────────────────┘
```
So in that setup the config becomes:
```
POSTGRES_HOST=db
REDIS_URL=redis://redis:6379/0
```
Your `Settings` already makes both configurable. That was the point of using `postgres_host` and `redis_url` instead of hard-coding `localhost`.

### Same service, different hostnames
| Where the client runs | Host to use for Postgres |
| --- | --- |
| Your Mac (uvicorn, scripts, tests, Alembic) | `localhost` (via the published port) |
| Another container in the same compose project | `db` (the service name) |

### The IPv4 vs IPv6 gotcha you already met
`localhost` can resolve to two addresses: `::1` (IPv6) and `127.0.0.1` (IPv4). A server may listen on only one. When you tested `/health`, an old `python -m http.server` was listening on IPv6 port 8000 while uvicorn was on IPv4 port 8000. `curl localhost` tried IPv6 first and reached the wrong program. Quick checks:

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN     # who is listening on port 8000?
curl http://127.0.0.1:8000/health    # force IPv4
curl http://[::1]:8000/health        # force IPv6
```

---

## 8. Reading your `docker-compose.yml` line by line

```yaml
services:
  db:
    image: pgvector/pgvector:pg16
```
`image` is a packaged filesystem and program. This one is Postgres 16 with the pgvector extension pre-installed. Docker downloads it the first time.

```yaml
    container_name: rm-db
```
A fixed name so commands like `docker exec rm-db ...` work.

```yaml
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
```
Settings passed into the container. `${...}` is substituted from your `.env` file next to the compose file. On the **first start only**, the Postgres image uses them to create the user and database.

**Gotcha:** if you change the password in `.env` later, nothing happens, because the database already exists in the volume. Either change it inside Postgres or wipe the volume (`docker compose down -v`, which deletes your data).

```yaml
    ports:
      - "5432:5432"
```
Covered in Part 7.

```yaml
    volumes:
      - pgdata:/var/lib/postgresql/data
```
A **volume** is storage managed by Docker that outlives the container. Without it, deleting the container deletes your database. `pgdata` is the volume name; the part after the colon is where Postgres keeps its files inside the container. The bottom of the file declares `volumes: pgdata:` so Docker creates it.

```yaml
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $${POSTGRES_USER} -d $${POSTGRES_DB}"]
      interval: 5s
      timeout: 3s
      retries: 10
```
Every 5 seconds Docker runs `pg_isready` **inside** the container. After a few passes the container's status becomes `healthy`. `$$` is how you write a literal `$` in a compose file, so the variable is expanded by the container's shell, not by compose.

Redis part:
```yaml
  redis:
    image: redis:7-alpine
    command: ["redis-server", "--appendonly", "yes"]
```
`alpine` = small Linux base. `--appendonly yes` makes Redis write every change to disk so data survives restarts.

---

## 9. Useful Docker commands

| Command | What it does |
| --- | --- |
| `docker compose up -d` | start all services in the background |
| `docker compose ps` | list services and their health |
| `docker compose logs -f db` | follow logs of one service |
| `docker compose stop db` | stop one service (keeps data) |
| `docker compose down` | stop and remove containers (keeps volumes) |
| `docker compose down -v` | also **delete volumes: all data lost** |
| `docker exec -it rm-db sh` | open a shell inside the container |
| `docker exec -it rm-db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'` | open a SQL prompt |
| `docker exec -it rm-redis redis-cli ping` | should print `PONG` |
| `docker volume ls` | list volumes |
| `docker network ls` | list networks (compose creates one per project) |

The `docker exec ... sh -c '...$POSTGRES_USER...'` form uses single quotes so your Mac's shell doesn't expand the variable; the container's shell does, using the container's own environment.

---

## 10. Exercises

1. **First test.** Write `tests/test_math.py` from Part 2. Break one assertion on purpose and read the failure output.
2. **Reproduce the lifespan failure.** Write the plain `/health` test from Part 4 and run it. Read the error. Explain in your own words why `app.state.redis` is missing.
3. **Fake Redis.** Implement Fix A. Confirm all three tests pass with Docker **stopped**.
4. **Integration test.** Implement Fix B with `LifespanManager` and run it with Docker up, then down. Observe the difference.
5. **Ruff.** Add an unused `import os` to a file, run `ruff check`, see it flagged, run with `--fix`.
6. **Port experiment.** Change the db mapping to `"5433:5432"`, set `POSTGRES_PORT=5433`, restart, and confirm `/health` still says `ok`. Revert afterwards.
7. **Networking.** Run `docker exec rm-redis redis-cli ping`, and then `docker exec rm-redis sh -c 'wget -qO- http://localhost:8000'` (it will fail). Explain why `localhost:8000` inside the Redis container doesn't reach your API on the Mac.
8. **Persistence.** Add a row with `psql`, run `docker compose down`, `docker compose up -d`, and confirm the row remains. Then try `down -v` on a throwaway project and confirm it's gone. (Don't do this on the real DB once it's seeded.)

---

## 11. Check yourself

**Q1. Why did the plain `/health` test fail with a missing `redis` attribute?**
`ASGITransport` doesn't run the app's lifespan startup, so the Redis client was never created.

**Q2. What's the difference between a unit test and an integration test here?**
Unit tests replace Postgres and Redis with fakes (fast, no Docker). Integration tests use the real services (slower, need Docker).

**Q3. What does `monkeypatch.setattr` do and when is the change undone?**
Temporarily replaces an attribute or function; it's restored automatically when the test ends.

**Q4. What does `"5432:5432"` mean?**
Forward Mac port 5432 to port 5432 inside the container (`HOST:CONTAINER`).

**Q5. Why would a containerised API fail with `POSTGRES_HOST=localhost`?**
Inside a container `localhost` is the container itself. It should use the service name `db`.

**Q6. What does a Docker volume do?**
Keeps data outside the container's lifetime, so deleting the container doesn't delete the database.

**Q7. You changed `POSTGRES_PASSWORD` in `.env` and Postgres still rejects the new password. Why?**
Postgres only reads that variable when it first initialises an empty data directory. The existing volume already holds the old credentials.

**Q8. Why can `curl localhost:8000` and `curl 127.0.0.1:8000` give different answers?**
`localhost` may resolve to IPv6 `::1` first, where a different process may be listening.

**Q9. What does `$$` mean inside the compose healthcheck?**
A literal `$`, so the variable is expanded by the container's shell rather than substituted by compose.
