# 01. Database Schema, SQLAlchemy and Alembic

**Goal of this file:** by the end you understand how this project's tables are designed, can write tables as Python classes, and can create and change them in Postgres with migrations. No prior database knowledge assumed.

**How to use it:** read a part, then type the examples yourself. Reading is not enough for this topic.

> **Which tables does this guide use?** Parts 1 to 3 teach the ideas with a small *teaching example* (`employees`, `skills`, `employee_skills`). That example is **not** the schema in the repo. The project's real schema is 8 wide reporting tables in two Postgres schemas (`bench` and `forecast`), described in "Your project's tables in these terms" in Part 3. Use the teaching example to learn the concepts, then look at [backend/app/db/models/](../../backend/app/db/models/) for the real thing.

**Contents**
1. What a table is, and why we split data into several
2. Keys: primary and foreign
3. The three relationship shapes (with data you can see)
4. Constraints
5. Indexes
6. Column types that matter
7. pgvector, explained with numbers
8. SQLAlchemy: the same tables as Python classes
9. Alembic: version control for your database
10. Try it yourself (exercises with expected results)
11. Check yourself (questions and answers)

---

## 1. What a table is, and why we split data

A table is a spreadsheet with strict rules: every row has the same columns, and each column has one type.

**The tempting first design: one big table.** Imagine we keep everything about an employee in one table:

| id | name | location | skills |
| --- | --- | --- | --- |
| 1 | Asha | Bangalore | Java, AWS, SQL |
| 2 | Ravi | Pune | Java, React |
| 3 | Meera | Bangalore | Python |

This looks fine until you ask real questions:

- *"How many people know Java?"* You have to search inside a text cell: `WHERE skills LIKE '%Java%'`. That also matches "JavaScript". Wrong answer, silently.
- *"Rename AWS to Amazon Web Services."* You must edit every row that mentions it, and miss one.
- *"Asha's skill level in Java?"* There's nowhere to put it.

**The fix: one fact in one place.** Split it into three tables:

`employees`

| id | name | location |
| --- | --- | --- |
| 1 | Asha | Bangalore |
| 2 | Ravi | Pune |
| 3 | Meera | Bangalore |

`skills`

| id | name |
| --- | --- |
| 1 | Java |
| 2 | AWS |
| 3 | SQL |
| 4 | React |
| 5 | Python |

`employee_skills` (one row per "this person has this skill")

| employee_id | skill_id | proficiency |
| --- | --- | --- |
| 1 | 1 | 5 |
| 1 | 2 | 4 |
| 1 | 3 | 3 |
| 2 | 1 | 3 |
| 2 | 4 | 4 |
| 3 | 5 | 5 |

Now "rename AWS" is one edit in `skills`, "how many know Java" is an exact count, and proficiency has a home. This idea is called **normalization**: store each fact once, and refer to it by id everywhere else.

---

## 2. Keys: primary and foreign

**Primary key (PK):** a column (or set of columns) whose value is different for every row and never empty. It is the row's identity. In `employees`, `id` is the PK. Asha is always `1`, even if she changes name or location.

**Foreign key (FK):** a column whose value must match a PK in another table. In `employee_skills`, `employee_id` is a FK to `employees.id`, and `skill_id` is a FK to `skills.id`.

The database enforces this. Try it in `psql` (see Part 10 for how to open it):

```sql
INSERT INTO employee_skills (employee_id, skill_id, proficiency) VALUES (99, 1, 3);
```

```
ERROR:  insert or update on table "employee_skills" violates foreign key constraint
DETAIL:  Key (employee_id)=(99) is not present in table "employees".
```

There is no employee 99, so Postgres refuses. Without foreign keys you'd slowly collect "orphan" rows pointing at things that don't exist, and your answers would quietly be wrong.

**Composite primary key:** `employee_skills` has no `id` column. The pair `(employee_id, skill_id)` is its PK. That also stops the same skill being added twice for one person.

---

## 3. The three relationship shapes

### One-to-many
*One manager has many employees.* The "many" side stores a FK. We put `manager_id` on `employees`, pointing back at `employees.id` (a table referring to itself):

| id | name | manager_id |
| --- | --- | --- |
| 1 | Asha | NULL |
| 2 | Ravi | 1 |
| 3 | Meera | 1 |

Asha has no manager (`NULL` means "no value"). Ravi and Meera report to Asha. Query: *who reports to Asha?*

```sql
SELECT name FROM employees WHERE manager_id = 1;
```
```
 name
-------
 Ravi
 Meera
```

### Many-to-many
*An employee has many skills, and a skill belongs to many employees.* You can't put a FK on either side, because each side needs many values. You add a **join table** in the middle. That's `employee_skills` from Part 1.

Query: *who knows Java, and how well?* A `JOIN` glues tables together by matching keys:

```sql
SELECT e.name, es.proficiency
FROM employees e
JOIN employee_skills es ON es.employee_id = e.id
JOIN skills s           ON s.id = es.skill_id
WHERE s.name = 'Java'
ORDER BY es.proficiency DESC;
```
```
 name | proficiency
------+-------------
 Asha |           5
 Ravi |           3
```

Read it as: start at employees, step across to their skill rows, step across to the skill name, keep only Java rows. Text-to-SQL in Stage 1 is mostly the LLM writing queries like this one.

### One-to-one
*An employee has at most one current bench record.* Put a FK on `bench` and make it `UNIQUE`, so two bench rows can't point at the same employee.

### Your project's tables in these terms
The real schema is a different style from the teaching example. It is **denormalised reporting tables**: instead of splitting an employee's facts across `employees`, `skills` and join tables, each table carries what it needs (name, skill, cost center, lead and so on) on every row. That is how reporting data usually arrives, and it makes SQL generation easier, because the LLM can answer most questions from one table without joins.

| Schema.table | One row per | Primary key |
| --- | --- | --- |
| `forecast.mapping` | geo and cost center | `geo, cost_center` |
| `bench.all_geo_bench` | employee (current snapshot) | `employee_id, cost_center, geo` |
| `bench.bench_ageing` | employee and bench week | `employee_id, cost_center, geo, week_starts_on` |
| `bench.bench_trending` | employee at a month-end snapshot | `employee_id, cost_center, geo, file_date` |
| `bench.bench_break_up_mapping` | employee on bench today | `employee_id, cost_center, geo` |
| `forecast.all_geo_forecast_final` | employee and month | `employee_id, month_starts_on` |
| `forecast.all_geo_forecast_final_a_f` | row (surrogate key) | `id` |
| `forecast.cy_plan` | employee and month | `employee_id, month, position, cost_center, geo, emp_type, location` |

Things to notice, in the terms of this guide:
- **Composite primary keys everywhere.** The key is a *natural* one (employee + cost center + geo + date), not an auto-number. Only `all_geo_forecast_final_a_f` has a surrogate `id`.
- **No foreign keys.** Tables are linked by shared values (`employee_id`, `geo` plus `cost_center`), not by database constraints. Nothing stops you inserting an `employee_id` that exists nowhere else, so the *generator* has to keep the tables consistent (file 02).
- **Two schemas.** `bench` and `forecast` are Postgres schemas, a namespace inside one database. Queries write `bench.all_geo_bench`. In SQLAlchemy that is `__table_args__ = {"schema": "bench"}`.
- **Column comments are documentation for the LLM.** Every column has a `comment=`, stored in Postgres. The text-to-SQL tool in Phase 1 reads them, so write them carefully.
- **A bad key hurts.** `cy_plan` originally had no `employee_id` in its key, so two employees with the same grade, cost center, geo, type and location collided in the same month. Fixing it needed a migration that swaps the primary key.

Tables planned for later phases (`doc_chunks`, `chat_sessions`, `chat_messages`, `projects`, `employee_profiles`, `audit_log`) will follow the normal, relational style from Parts 1 to 3, with real foreign keys, because they are application data rather than reporting data.

--- | --- |
| employee → manager | one-to-many (self-reference) |
| employee ↔ skill | many-to-many via `employee_skills` |
| employee ↔ project | many-to-many via `allocations` (which also holds `allocation_pct`, `start_date`, `end_date`) |
| employee → bench record | one-to-many over time (someone can go on bench more than once) |
| chat_session → chat_messages | one-to-many |

Notice that `allocations` is a join table that carries its own data. That's very common. If a join table has useful columns, it's a real entity.

---

## 4. Constraints

Constraints are rules the database enforces so bad data can't get in, no matter which code writes it.

| Constraint | Meaning | Example |
| --- | --- | --- |
| `NOT NULL` | value required | `name text NOT NULL` |
| `UNIQUE` | no two rows equal | `UNIQUE (name)` on `skills` |
| `CHECK` | custom rule | `CHECK (allocation_pct BETWEEN 0 AND 100)` |
| `FOREIGN KEY` | must match another table | see Part 2 |
| `PRIMARY KEY` | `NOT NULL` + `UNIQUE` | `id` |

Example with a CHECK:

```sql
CREATE TABLE allocations (
  id          bigint generated always as identity primary key,
  employee_id bigint NOT NULL REFERENCES employees(id),
  project_id  bigint NOT NULL REFERENCES projects(id),
  allocation_pct int NOT NULL CHECK (allocation_pct BETWEEN 1 AND 100),
  start_date  date NOT NULL,
  end_date    date NOT NULL,
  CHECK (end_date >= start_date)
);

INSERT INTO allocations (employee_id, project_id, allocation_pct, start_date, end_date)
VALUES (1, 1, 150, '2026-01-01', '2026-03-01');
```
```
ERROR:  new row for relation "allocations" violates check constraint "allocations_allocation_pct_check"
```

**Why it matters for this project:** your synthetic data generator (Stage 0) and, later, any LLM-generated SQL both touch this database. Constraints are the last safety net.

---

## 5. Indexes

**Analogy:** the index at the back of a book. Without it, to find "Redis" you read every page. With it, you look up "Redis → p. 212".

A table without an index on a column is scanned row by row (a *sequential scan*). With 2,000 employees that's instant. With 20 million rows it isn't. An index keeps a sorted lookup structure on a column so the database jumps straight to matches.

```sql
CREATE INDEX idx_employees_location ON employees (location);
```

Rules of thumb:
- **Primary keys and `UNIQUE` columns are indexed automatically.**
- **Foreign keys are *not* indexed automatically** in Postgres. Index the ones you join or filter on (`allocations.employee_id`, `allocations.project_id`).
- Index columns you filter by often: `location`, `bench_start_date`, `status`.
- Don't index everything. Each index makes writes slightly slower and uses disk.

To see whether Postgres uses an index, put `EXPLAIN` in front of a query:

```sql
EXPLAIN SELECT * FROM employees WHERE location = 'Bangalore';
```
You'll see either `Seq Scan` (reads everything) or `Index Scan` (uses the index). With a tiny table Postgres often picks `Seq Scan` even if an index exists, because it's faster. That's normal. You'll use `EXPLAIN` in Stage 1 to catch bad generated SQL.

---

## 6. Column types that matter

| Type | Use for | Gotcha |
| --- | --- | --- |
| `bigint generated always as identity` | auto-numbering ids | you don't supply it on insert |
| `uuid` | ids you generate elsewhere or expose publicly | longer; harder to read while debugging |
| `text` | any string | in Postgres `text` and `varchar(n)` perform the same; use `text` unless you need a length limit |
| `date` | a calendar day (join date, bench start) | no time or timezone |
| `timestamptz` | a moment in time (message created, audit log) | **always** use this, not `timestamp` |
| `numeric(5,2)` | exact decimals (hours, percentages, money) | not `float` |
| `integer` | whole numbers | |
| `boolean` | true/false | |
| `jsonb` | flexible JSON you still want to query | don't use it to avoid designing columns |
| `vector(n)` | embeddings | see Part 7 |

### Why `numeric`, not `float`
Floating-point numbers can't represent most decimals exactly. Try it:

```python
>>> 0.1 + 0.2
0.30000000000000004
```
In SQL, `SELECT 0.1::float8 + 0.2::float8;` gives the same ugly result. For hours and percentages that you sum and compare, that error shows up as "totals to 99.99999". `numeric(5,2)` stores exact decimal values with 5 digits total, 2 after the point (max 999.99).

### Why `timestamptz`
`timestamptz` stores the exact moment in UTC and converts it to the viewer's timezone on display. Plain `timestamp` stores a wall-clock reading with no zone, so "3pm" is ambiguous. For anything logged by servers, use `timestamptz`.

---

## 7. pgvector, explained with numbers

### What an embedding is
An embedding model turns text into a list of numbers (a **vector**) so that texts with similar *meaning* land near each other. A real model gives hundreds of numbers (for example 768). To see the idea, pretend the model gives only 2:

| Text | Vector |
| --- | --- |
| "Java" | `[0.9, 0.1]` |
| "Spring Boot" | `[0.8, 0.2]` |
| "Cooking" | `[0.1, 0.9]` |

Plot those as arrows from the origin: "Java" and "Spring Boot" point almost the same way; "Cooking" points elsewhere.

### Measuring "close": cosine distance
Cosine similarity measures the angle between two arrows. 1 means same direction, 0 means unrelated. **Cosine distance = 1 − similarity**, so smaller means more similar.

Java vs Spring Boot:
- dot product = 0.9×0.8 + 0.1×0.2 = 0.74
- lengths: √(0.81+0.01) = 0.906 and √(0.64+0.04) = 0.825
- similarity = 0.74 / (0.906 × 0.825) ≈ **0.99** → distance ≈ **0.01**

Java vs Cooking:
- dot product = 0.9×0.1 + 0.1×0.9 = 0.18
- similarity = 0.18 / (0.906 × 0.906) ≈ **0.22** → distance ≈ **0.78**

So a search for "Java" ranks "Spring Boot" far above "Cooking". That is the whole idea behind skill matching in Stage 4 and document search in Stage 2.

### In Postgres
```sql
CREATE EXTENSION IF NOT EXISTS vector;     -- once per database

CREATE TABLE demo (id int, label text, embedding vector(2));
INSERT INTO demo VALUES
  (1, 'Java',        '[0.9, 0.1]'),
  (2, 'Spring Boot', '[0.8, 0.2]'),
  (3, 'Cooking',     '[0.1, 0.9]');

SELECT label, embedding <=> '[0.9, 0.1]' AS distance
FROM demo
ORDER BY embedding <=> '[0.9, 0.1]'
LIMIT 3;
```
```
    label    |       distance
-------------+----------------------
 Java        |                    0
 Spring Boot | 0.008...
 Cooking     | 0.78...
```
(Digits may differ slightly.)

Operators: `<=>` cosine distance, `<->` straight-line (L2) distance, `<#>` negative inner product.

### Things to remember
- **The dimension is fixed per column** and must equal your embedding model's output size. If you later switch models (Stage 6 compares two), the old vectors are invalid and must be recomputed.
- **Index types** (HNSW, IVFFlat) make nearest-neighbour search fast on large tables. For a few thousand rows you can skip them. Just know they exist.
- Postgres can combine vector search with normal `WHERE` filters. That's exactly the "fits Java + AWS **and** is on bench in Bangalore" query.

---

## 8. SQLAlchemy: the same tables as Python classes

SQLAlchemy is a library that lets you describe tables as Python classes (the **ORM**, object-relational mapper) and run queries from Python. Your repo already has the connection part in [backend/app/db/session.py](../../backend/app/db/session.py):

```python
engine = create_async_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)
```

- **Engine:** the connection pool to Postgres.
- **Session:** a short-lived "workspace" where you load and change objects, then commit.
- **Async:** the engine uses `asyncpg`, so you `await` database calls. FastAPI can serve other requests while one is waiting on the database.

### 8.1 SQL side by side with Python

SQL:
```sql
CREATE TABLE skills (
  id   bigint generated always as identity primary key,
  name text NOT NULL UNIQUE
);
```

Python:
```python
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
```

How to read it:
- `class Skill(Base)`: one class = one table. `Base` keeps a registry of all your tables (`Base.metadata`). Alembic will read this.
- `Mapped[int]`: the Python type, and SQLAlchemy infers the SQL type. `Mapped[str]` means `NOT NULL`. `Mapped[str | None]` means nullable.
- `mapped_column(...)`: extra column settings (primary key, unique, foreign key, default).
- `primary_key=True` on an integer column makes it auto-incrementing.

### 8.2 A complete small model set

```python
from datetime import date
from sqlalchemy import ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    location: Mapped[str] = mapped_column(index=True)
    join_date: Mapped[date]
    manager_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"))

    skills: Mapped[list["EmployeeSkill"]] = relationship(back_populates="employee")


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)


class EmployeeSkill(Base):
    __tablename__ = "employee_skills"

    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), primary_key=True)
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id"), primary_key=True)
    proficiency: Mapped[int]

    employee: Mapped["Employee"] = relationship(back_populates="skills")
    skill: Mapped["Skill"] = relationship()
```

Two kinds of "link" here, and it's important not to confuse them:
- **`ForeignKey(...)`** is a real database constraint. It's what exists in Postgres.
- **`relationship(...)`** is a Python convenience so you can write `employee.skills` instead of writing a join. It creates no column.

Two primary-key columns on `EmployeeSkill` give the composite key from Part 2.

### 8.3 Inserting and querying (async)

```python
from sqlalchemy import select
from app.db.session import SessionLocal

async def demo():
    async with SessionLocal() as session:
        # INSERT
        java = Skill(name="Java")
        asha = Employee(name="Asha", location="Bangalore", join_date=date(2022, 4, 1))
        session.add_all([java, asha])
        await session.flush()           # sends INSERTs now so ids get assigned
        session.add(EmployeeSkill(employee_id=asha.id, skill_id=java.id, proficiency=5))
        await session.commit()          # makes it permanent

        # SELECT
        result = await session.execute(
            select(Employee).where(Employee.location == "Bangalore")
        )
        for emp in result.scalars().all():
            print(emp.name)
```

Vocabulary:
- `session.add(obj)`: queue an insert. Nothing hits the database yet.
- `flush()`: send queued changes, still inside the transaction (ids get filled in).
- `commit()`: make the transaction permanent. If something fails before this, nothing is saved.
- `result.scalars().all()`: unwrap the result rows into a plain list of `Employee` objects.

### 8.4 The async gotcha: lazy loading

```python
result = await session.execute(select(Employee).where(Employee.id == 1))
asha = result.scalar_one()
print(asha.skills)      # boom
```
```
sqlalchemy.exc.MissingGreenlet: greenlet_spawn has not been called; can't call await_only() here.
```

Why: `asha.skills` wasn't loaded by the first query, so accessing it makes SQLAlchemy run a second query *implicitly*. In async code every query must be awaited explicitly, so the implicit one fails.

Fix: tell the first query to load the relationship up front:

```python
from sqlalchemy.orm import selectinload

result = await session.execute(
    select(Employee).options(selectinload(Employee.skills)).where(Employee.id == 1)
)
asha = result.scalar_one()
print(asha.skills)      # works, already loaded
```

---

## 9. Alembic: version control for your database

### The problem
Git tracks your code. Who tracks your database structure? Without a tool:
- You add a column on your laptop. Your teammate's database doesn't have it. Their app crashes.
- You deploy to AWS (Stage 8). How does the new database get its tables? By hand? Error-prone.

**A migration** is a small numbered script describing one structural change ("create these tables", "add a column"). **Alembic** runs them in order and records which have been applied. Anyone can build the exact same schema by running all migrations from the start.

### Step 1: install and initialise
From the `backend/` folder:

```bash
uv add alembic pgvector
uv run alembic init -t async alembic
```

`-t async` uses the template for async engines (what you have). It creates:

```
backend/
├── alembic.ini            # config file (we'll mostly bypass its DB URL)
└── alembic/
    ├── env.py             # code Alembic runs to connect to the DB. We edit this.
    ├── script.py.mako     # template for new migration files
    └── versions/          # your migrations will live here (empty for now)
```

(The README's folder plan puts Alembic at `backend/alembic/`, which matches.)

### Step 2: put your models somewhere Alembic can see them

Create:
```
backend/app/db/base.py          # contains class Base(DeclarativeBase)
backend/app/db/models/__init__.py   # imports every model so they register on Base
backend/app/db/models/bench.py                      # AllGeoBench, BenchAgeing, BenchTrending, BenchBreakUpMapping
backend/app/db/models/forecasts_sctual_geo_hc.py    # AllGeoForecastFinal, ..AF, CYPlan, ForecastMapping
```

`app/db/models/__init__.py` (this is the real one):
```python
from app.db.models.bench import AllGeoBench, BenchAgeing, BenchBreakUpMapping, BenchTrending
from app.db.models.forecasts_sctual_geo_hc import (
    AllGeoForecastFinal, AllGeoForecastFinalAF, CYPlan, ForecastMapping,
)
```

**Critical:** a model class only registers itself on `Base.metadata` when its module is *imported*. If Alembic never imports your model file, it sees an empty schema and generates an empty migration. This is the #1 beginner problem. The `import` line above is what prevents it.

### Step 3: edit `alembic/env.py`
Two changes. Near the top, after the existing imports:

```python
from app.core.config import settings
from app.db.base import Base
import app.db.models  # noqa: F401  (registers all models on Base.metadata)

config = context.config
config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))
```

And find the line `target_metadata = None` and change it to:
```python
target_metadata = Base.metadata
```

Why each piece:
- `set_main_option(...)`: gives Alembic the same database URL your app uses, so you never copy the password into `alembic.ini`. The `.replace("%", "%%")` is because Alembic's config parser treats `%` specially; a password with `%` would crash it.
- `target_metadata`: "this is the structure I want the database to have." Alembic compares it with the real database to work out what's missing.
- `include_schemas=True` (inside `context.configure(...)`): **required for this project.** Our tables live in the `bench` and `forecast` schemas. Without this flag Alembic only looks at the default `public` schema, thinks nothing exists, and tries to create everything again.

### Step 4: enable pgvector in your first migration

Generate it:
```bash
uv run alembic revision --autogenerate -m "create all_geo_bench"   # one migration per table works well while learning
```
Expected output:
```
INFO  [alembic.autogenerate.compare] Detected added table 'all_geo_bench'
...
  Generating .../alembic/versions/44bc5faaf3b7_allgeobench.py ...  done
```

**Open the file and read it.** It looks like:
```python
revision = "3f2a9c1b7d44"
down_revision = None            # None = this is the first migration

def upgrade() -> None:
    op.create_table(
        "skills",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    # ... more tables

def downgrade() -> None:
    op.drop_table("skills")
    # ... in reverse order
```

- `upgrade()`: what to do to move **forward**.
- `downgrade()`: how to **undo** it.
- `revision` / `down_revision`: each migration points at its parent, forming a chain.

Alembic does **not** auto-detect extensions. If any table uses `Vector(768)`, add this as the **first line** of `upgrade()` yourself:
```python
op.execute("CREATE EXTENSION IF NOT EXISTS vector")
```
And if your autogenerated file uses `Vector(...)`, add `import pgvector.sqlalchemy` at the top of the migration.

### Step 5: apply it
```bash
uv run alembic upgrade head
```
```
INFO  [alembic.runtime.migration] Running upgrade  -> 44bc5faaf3b7, allgeobench
```
`head` means "the newest migration". Check what's in the database:

```bash
docker exec -it rm-db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\dt"'
```
You'll see your tables plus **`alembic_version`**, a one-row table storing the id of the migration the database is currently at. That's how Alembic knows what's already applied.

### Step 6: the everyday loop
When you change a model (say add `Employee.grade`):

```bash
uv run alembic revision --autogenerate -m "add employee grade"   # 1. generate
# 2. open the new file in alembic/versions/ and READ it
uv run alembic upgrade head                                       # 3. apply
```

Useful commands:
| Command | Meaning |
| --- | --- |
| `alembic current` | which revision is the DB at? |
| `alembic history` | list the chain |
| `alembic downgrade -1` | undo the latest migration |
| `alembic upgrade head` | apply everything pending |
| `alembic upgrade +1` | apply just the next one |

### Rules
1. **Never edit the database by hand** to change structure. Always write a migration, or your environments drift apart.
2. **Never edit a migration that others (or another environment) already applied.** Add a new one.
3. **Always read autogenerated migrations.** It can miss extensions, and it turns a column rename into "drop old column + add new column", which destroys the data. If you rename, edit the file to use `op.alter_column(..., new_column_name=...)`.
4. Commit migration files to git.

### What surfaced in practice on this project
Real lessons from building these 8 tables. Each cost time, so read them once:

| Situation | What Alembic does | What you do |
| --- | --- | --- |
| You edit only a column `comment=` | **Detects it** (`modify_comment`), no data touched | autogenerate, read, upgrade |
| You change a column type, e.g. `Numeric(12,4)` to `Numeric(12,2)` | Detects it | Fine on empty tables. With data, add `postgresql_using=` for casts such as `employee_id_1::integer` |
| You change a **primary key** | **Does not detect it** | Write `drop_constraint` + `create_primary_key` by hand (see the `cy_plan` migration) |
| You rename a **schema** | **Does not detect it**, and would drop and recreate the tables | `op.execute("ALTER SCHEMA old RENAME TO new")` by hand |
| You rename a column | Sees "drop old + add new" | Edit to `op.alter_column(..., new_column_name=...)` if the table has data |
| You add `employee_id` to a PK | Sees only the NOT NULL change | Add the PK swap yourself |

**Test every migration on a scratch database first**, never on the real one:
```bash
docker exec rm-db psql -U "$POSTGRES_USER" -d postgres -c "CREATE DATABASE rm_scratch"
POSTGRES_DB=rm_scratch uv run alembic upgrade head      # put the variable on EACH command
POSTGRES_DB=rm_scratch uv run alembic check             # "No new upgrade operations detected."
POSTGRES_DB=rm_scratch uv run alembic downgrade -1      # the downgrade must work too
POSTGRES_DB=rm_scratch uv run alembic upgrade head
docker exec rm-db psql -U "$POSTGRES_USER" -d postgres -c "DROP DATABASE rm_scratch"
```
Put `POSTGRES_DB=rm_scratch` in front of **every** alembic command. A shell variable that silently fails to export once ran a downgrade against the real database. `alembic check` is also a quick way to ask "do my models and my database agree?" at any time.

### Common errors
| Error | Cause | Fix |
| --- | --- | --- |
| Generated migration is empty (`pass`) | models never imported in `env.py` | add `import app.db.models` |
| `type "vector" does not exist` | extension not created | add `CREATE EXTENSION` to the migration |
| `ConnectionRefusedError` | Docker/Postgres not running | `docker compose up -d` |
| `Target database is not up to date` | pending migrations not applied | `alembic upgrade head` |
| `ModuleNotFoundError: app` | running from the wrong folder | run from `backend/` |

---

## 10. Try it yourself

### Exercise 1: open a SQL shell
```bash
docker compose up -d
docker exec -it rm-db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```
Useful `psql` commands: `\dt` list tables, `\d tablename` describe one, `\q` quit.

### Exercise 2: break the rules on purpose
In `psql`, create a scratch schema and watch each constraint reject you:
```sql
CREATE TABLE t_skills (id int PRIMARY KEY, name text NOT NULL UNIQUE);
INSERT INTO t_skills VALUES (1, 'Java');
INSERT INTO t_skills VALUES (1, 'AWS');        -- violates primary key
INSERT INTO t_skills VALUES (2, 'Java');       -- violates unique
INSERT INTO t_skills VALUES (3, NULL);         -- violates not null
DROP TABLE t_skills;
```
Write down the three error messages. You'll recognise them later when the seed script fails.

### Exercise 3: draw it
Part 1: on paper, draw boxes for the *teaching example*: `employees, skills, employee_skills, projects, allocations`. List the columns, mark the PK, draw an arrow for every FK, and check each relationship against the three shapes in Part 3.

Part 2: now do the real schema. Draw `bench.all_geo_bench`, `bench.bench_ageing` and `forecast.mapping`. Mark each composite primary key. There are no FK arrows, so instead write down which **column values** you would join on (`geo` + `cost_center` links an employee row to `mapping`). Why can you not rely on the database to catch a wrong `cost_center`?

### Exercise 4: vector toy
Run the Part 7 `demo` example in `psql` and confirm "Spring Boot" ranks above "Cooking". Then insert `('Python', '[0.5, 0.5]')` and predict where it will rank for the query `[0.9, 0.1]` before running it.

### Exercise 5: a full Alembic round trip on a scratch table
1. Create `Skill` and `Base` as in Part 8.1, wire up `env.py`.
2. `alembic revision --autogenerate -m "skills"` then `upgrade head`.
3. In `psql`, run `SELECT * FROM alembic_version;` and `\dt`.
4. `alembic downgrade -1`, then `\dt` again. The table is gone.
5. `alembic upgrade head` again. It's back.

If you can do step 4 and 5 and explain why it worked, you understand migrations.

---

## 11. Check yourself

**Q1. Why is `skills TEXT` a bad column in `employees`?**
It can't be queried exactly (`LIKE '%Java%'` also matches "JavaScript"), renaming a skill means editing many rows, and there's no place for proficiency. Use a join table.

**Q2. What does a foreign key guarantee?**
That the value matches an existing row in the referenced table, so you can't have orphan references.

**Q3. Which relationship shape needs a join table?**
Many-to-many.

**Q4. Why `numeric(5,2)` rather than `float` for hours?**
Floats can't represent most decimals exactly (`0.1 + 0.2 = 0.30000000000000004`), so sums and comparisons drift. `numeric` is exact.

**Q5. In `vector(768)`, what is 768, and what happens if your embedding model outputs 384 numbers?**
It's the number of dimensions in each vector. Inserting a 384-length vector fails; the dimension must match the model, so changing models means recomputing and migrating the column.

**Q6. What's the difference between `ForeignKey` and `relationship` in SQLAlchemy?**
`ForeignKey` is a real database constraint/column. `relationship` is Python-side navigation (`employee.skills`) and creates nothing in the database.

**Q7. Why does `asha.skills` raise `MissingGreenlet` in async code?**
It triggers an implicit lazy query, and async code requires every query to be awaited explicitly. Use `selectinload`.

**Q8. Your autogenerated migration is empty. Most likely cause?**
`env.py` doesn't import the module defining your models, so `Base.metadata` is empty.

**Q9. What does `alembic upgrade head` do?**
Compares the revision stored in `alembic_version` to the newest migration and runs every `upgrade()` in between, in order, then records the new revision.

**Q10. Why must you never edit an already-applied migration?**
Other databases already ran the old version. Editing it makes environments disagree with no record of why. Add a new migration instead.
