# Stage 0 Concepts: Learn Before You Build

A study guide for the remaining Stage 0 work. Each topic has its own file. Every file builds from zero, uses worked examples, shows commands with the output you should see, and ends with exercises and a self-check.

## How to use these

1. Read one file, one part at a time.
2. Type the examples yourself. Don't paste and move on.
3. Do the exercises. They're where it sticks.
4. Answer the "Check yourself" questions without scrolling up. If you can't, re-read that part.
5. Only then build that step in the repo.

## The files

| # | File | You'll be able to... | Then build |
| --- | --- | --- | --- |
| 1 | [01-schema-and-alembic.md](01-schema-and-alembic.md) | read the project's 8 reporting tables, write SQLAlchemy models, run and test migrations, use pgvector | **done:** Alembic setup, models, migrations |
| 2 | [02-faker-synthetic-data.md](02-faker-synthetic-data.md) | generate realistic, reproducible, consistent data and verify it | **done:** `data/generate.py` |
| 3 | [03-react-vite-cors.md](03-react-vite-cors.md) | build the React page and fix the CORS error | `frontend/` + CORS middleware |
| 4 | [04-gemini-and-retries.md](04-gemini-and-retries.md) | call Gemini and retry 429s correctly | `app/llm/` wrapper |
| 5 | [05-testing-and-docker-networking.md](05-testing-and-docker-networking.md) | test the API, and explain how Docker and `localhost` fit together | first tests, then `docs/notes/phase-0.md` |

## What the schema actually is

Files 1 and 2 teach with small examples, but the repo's schema is **8 wide reporting tables** (4 in `bench`, 4 in `forecast`), not the `employees` / `skills` / `allocations` design from the first plan. The full table list, row counts and definitions are in the README's *Data* section. Anything in these guides that mentions `employees`, `skills`, `employee_skills`, `allocations` or `forecast_hours` is a teaching example and is marked as such.

## Suggested order and pace

Files 1 → 2 → 3 → 4 → 5. They build on each other: the generator needs the tables, and the frontend needs the API.

If a file feels long, read just its first three or four parts, build that much, and return for the rest. File 5's Docker section is worth reading early, because it explains things you're already using.

## Stage 0 checklist (from the README)

- [x] Repo
- [x] Docker Compose (Postgres + pgvector, Redis)
- [x] FastAPI skeleton with `/health`
- [x] Schema with Alembic (file 1): 8 tables in the `bench` and `forecast` schemas, 3 migrations applied
- [x] Faker data script (file 2): all 8 tables seeded, checks in file 02 Part 8 pass
- [x] React + Vite page calling `/health` (file 3): `frontend/`, plus CORS middleware in the API
- [x] First Gemini call with 429 retry (file 4): `app/llm/`, with a timeout and a fallback model
- [ ] First tests, then `docs/notes/phase-0.md` (file 5)

## Notes file reminder

At the end of the stage, write `docs/notes/phase-0.md`: what you built, one design decision and why, one problem you hit. Good candidates for the problem: the stray `http.server` on port 8000, or the CORS error.
