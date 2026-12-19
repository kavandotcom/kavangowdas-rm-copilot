# 02. Synthetic Data with Faker

**Goal of this file:** by the end you can write `data/generate.py`, which fills your database with ~2,000 employees, ~150 projects and 12 months of allocations. The data must be realistic and **identical on every run**.

**Prerequisite:** file 01 (you need the tables to exist).

**Contents**
1. Why synthetic data, and why reproducible
2. Faker in five minutes
3. Randomness and seeds
4. Realism comes from rules
5. Building the generator, stage by stage
6. Inserting fast
7. Making it re-runnable
8. Verifying the data
9. Exercises
10. Check yourself

---

## 1. Why synthetic data, and why reproducible

The README says to use only synthetic data you generate yourself, and never copy real company data. Beyond that rule there's a practical reason: your **evaluation sets** in Stage 1 contain questions like *"How many people in India have been on bench for more than 30 days?"* with a stored correct answer, say `47`.

If your data changes on every run, the right answer becomes 52 tomorrow and your eval says the system is broken when it isn't. So the generator must be **deterministic**: same code in, same data out.

---

## 2. Faker in five minutes

Faker is a library that makes up realistic-looking values.

```bash
cd backend
uv add faker
uv run python
```
```python
>>> from faker import Faker
>>> fake = Faker("en_IN")        # "en_IN" = Indian English: Indian names, addresses
>>> fake.name()
'Aarav Reddy'                    # yours will differ
>>> fake.name()
'Meera Kulkarni'
>>> fake.date_between(start_date="-5y", end_date="today")
datetime.date(2023, 8, 14)
>>> fake.email()
'aarav13@example.org'
```

Every call gives a new value. `fake.name()`, `fake.email()`, `fake.date_between(...)` are called **providers**. Browse what exists with `dir(fake)`.

What Faker is *not* good at: business logic. It can invent a name, but it has no idea that a "Java developer" should also know "Spring". You write those rules yourself (Part 4).

---

## 3. Randomness and seeds

Computers can't produce true randomness. They use a formula that starts from a number called a **seed** and produces a long sequence that *looks* random. The same seed always gives the same sequence.

Prove it:

```python
import random

random.seed(42)
print([random.randint(1, 100) for _ in range(5)])   # e.g. [82, 15, 4, 95, 36]

random.seed(42)
print([random.randint(1, 100) for _ in range(5)])   # exactly the same list
```

Faker has its own generator, so seed **both**:

```python
from faker import Faker
import random

SEED = 42
random.seed(SEED)
Faker.seed(SEED)
fake = Faker("en_IN")

names1 = [fake.name() for _ in range(3)]

Faker.seed(SEED)                       # reset
names2 = [fake.name() for _ in range(3)]
assert names1 == names2
```

**Common trap:** reproducibility breaks if you consume random numbers in a different *order*. If you add one extra `random.random()` call near the top of your script, everything after it changes. That means evals must be regenerated whenever the generator's logic changes. Treat the generator like code under version control, and record the seed in the script.

Two more traps:
- Iterating over a `set` can give a different order between runs. Use lists.
- Don't use `datetime.now()` or `date.today()` inside the generator. Use a fixed `TODAY = date(2026, 12, 1)`. Otherwise "days on bench" changes every day.

---

## 4. Realism comes from rules

Pure randomness makes silly data: 40% directors, nobody with Spring but not Java, everyone on 100% allocation. Apply rules.

### 4.1 Weighted choices
```python
GRADES = ["Analyst", "Consultant", "Senior Consultant", "Manager", "Director"]
WEIGHTS = [35, 30, 20, 12, 3]

random.choices(GRADES, weights=WEIGHTS, k=1)[0]
```
`weights` are relative: with these numbers about 35% are Analysts and 3% Directors, which is what a real pyramid looks like.

### 4.2 Skill bundles
Real people have related skills. Define bundles and sample from them:

```python
SKILL_BUNDLES = {
    "backend-java":  ["Java", "Spring Boot", "SQL", "AWS"],
    "frontend":      ["React", "TypeScript", "JavaScript", "CSS"],
    "data":          ["Python", "SQL", "Spark", "Airflow"],
    "cloud-devops":  ["AWS", "Docker", "Kubernetes", "Terraform"],
}

bundle = random.choice(list(SKILL_BUNDLES))
core = SKILL_BUNDLES[bundle]
extras = random.sample(all_skills, k=random.randint(0, 2))
person_skills = set(core[: random.randint(2, len(core))]) | set(extras)
```
Now "who fits a Java + AWS project?" in Stage 4 has believable answers, because Java people often have AWS but not always.

### 4.3 Consistency rules (write these down for yourself)
A generator is only as good as its invariants. For this project:

1. `join_date` is in the past; `end_date >= start_date` always.
2. A manager's grade is higher than their reports'.
3. For any employee on any day, **total `allocation_pct` ≤ 100**.
4. An employee currently **on bench** has no active allocation covering today.
5. A bench record's `bench_start_date` is the day after their last allocation ended.
6. Project required skills exist in `skills`.

You'll verify these with SQL in Part 8.

### 4.4 Plant interesting cases on purpose
Your later questions are things like *"who's past the 60-day bench limit?"*. With purely random dates you might get zero or hundreds of such people. So deliberately create some:

```python
# among bench employees, guarantee boundary cases
bench_days = [10, 20, 29, 30, 31, 45, 59, 60, 61, 75, 90, 120]
```
Boundaries (29/30/31, 59/60/61) catch off-by-one bugs in generated SQL (`>` vs `>=`).

---

## 5. Building the generator, stage by stage

Build and run it in small steps so you can see each output. File: `data/generate.py` (run from the repo root, or adjust imports).

### Stage A: constants and reference data
```python
import random
from datetime import date, timedelta
from faker import Faker

SEED = 42
TODAY = date(2026, 12, 1)          # fixed, never date.today()
N_EMPLOYEES = 2000
N_PROJECTS = 150

random.seed(SEED)
Faker.seed(SEED)
fake = Faker("en_IN")

LOCATIONS = [  # (city, country, weight)
    ("Bangalore", "India", 30), ("Pune", "India", 20), ("Hyderabad", "India", 15),
    ("Chennai", "India", 10), ("London", "UK", 8), ("New York", "USA", 8),
    ("Singapore", "Singapore", 5), ("Sydney", "Australia", 4),
]
PRACTICES = ["Technology", "Data & AI", "Cloud", "Cybersecurity"]
```

### Stage B: employees
```python
def make_employees():
    employees = []
    for i in range(1, N_EMPLOYEES + 1):
        city, country, _ = random.choices(LOCATIONS, weights=[w for *_, w in LOCATIONS])[0]
        grade = random.choices(GRADES, weights=GRADE_WEIGHTS)[0]
        employees.append({
            "id": i,
            "name": fake.name(),
            "grade": grade,
            "location": city,
            "country": country,
            "practice": random.choice(PRACTICES),
            "join_date": fake.date_between(start_date=TODAY - timedelta(days=365 * 8),
                                           end_date=TODAY - timedelta(days=30)),
            "manager_id": None,       # filled in next
        })
    return employees
```
Notice we give explicit `id`s `1..N`. That keeps references easy to build (and stable across runs).

Assign managers after all employees exist, respecting rule 2:

```python
GRADE_RANK = {g: n for n, g in enumerate(GRADES)}

def assign_managers(employees):
    by_rank = {}
    for e in employees:
        by_rank.setdefault(GRADE_RANK[e["grade"]], []).append(e)
    for e in employees:
        higher = [m for r, ms in by_rank.items() if r > GRADE_RANK[e["grade"]] for m in ms]
        if higher:
            e["manager_id"] = random.choice(higher)["id"]
```

### Stage C: skills per employee
```python
def make_employee_skills(employees, skill_id_by_name):
    rows = []
    for e in employees:
        bundle = random.choice(list(SKILL_BUNDLES))
        core = SKILL_BUNDLES[bundle]
        chosen = set(core[: random.randint(2, len(core))])
        chosen |= set(random.sample(list(skill_id_by_name), k=random.randint(0, 2)))
        for name in sorted(chosen):                 # sorted -> deterministic order
            rows.append({
                "employee_id": e["id"],
                "skill_id": skill_id_by_name[name],
                "proficiency": random.choices([1, 2, 3, 4, 5], weights=[5, 15, 35, 30, 15])[0],
            })
    return rows
```
Note `sorted(chosen)`: iterating over a set directly could change order between runs and break reproducibility (Part 3).

### Stage D: allocations (the tricky part)
Goal: for each employee, a 12-month history of projects with **no overlap beyond 100%**, plus some gaps (those become bench time).

**Idea:** walk a "cursor" date forward. At each step either start a project or skip some days (a gap).

Worked timeline for one employee, cursor starts 2025-12-01:

```
cursor 2025-12-01 -> project A, 4 months  -> 2025-12-01 .. 2026-03-31, 100%
cursor 2026-04-01 -> gap 20 days          -> idle
cursor 2026-04-21 -> project B, 3 months  -> 2026-04-21 .. 2026-07-20, 100%
cursor 2026-07-21 -> project C, 6 months  -> 2026-07-21 .. 2027-01-20
```
Because each allocation starts after the previous ended, they can never overlap.

```python
HISTORY_START = TODAY - timedelta(days=365)

def make_allocations(employee, projects):
    rows = []
    cursor = HISTORY_START
    while cursor < TODAY + timedelta(days=90):
        if random.random() < 0.25:                        # 25%: a gap
            cursor += timedelta(days=random.randint(5, 40))
            continue
        length = random.randint(45, 180)
        end = cursor + timedelta(days=length)
        project = random.choice(projects)
        rows.append({
            "employee_id": employee["id"],
            "project_id": project["id"],
            "allocation_pct": 100,
            "start_date": cursor,
            "end_date": end,
        })
        cursor = end + timedelta(days=1)
    return rows
```
To produce two part-time projects at once (50% + 50%), occasionally emit two rows with the **same dates** and `allocation_pct` 50 each. The sum stays 100.

### Stage E: derive bench from allocations
Don't generate bench independently; **compute** it. An employee is on bench if no allocation covers `TODAY`:

```python
def is_allocated_today(allocs):
    return any(a["start_date"] <= TODAY <= a["end_date"] for a in allocs)

def last_end(allocs):
    past = [a["end_date"] for a in allocs if a["end_date"] < TODAY]
    return max(past) if past else None
```
For anyone not allocated today, `bench_start_date = last_end + 1 day`. Deriving it this way guarantees rule 5.

To plant the boundary cases (Part 4.4), pick a handful of benched employees and edit their last allocation's `end_date` so `TODAY - bench_start` equals 29, 30, 31, 59, 60, 61 days. That's deliberate, and worth a comment in the code explaining why.

### Stage F: projects and forecast hours
Projects: random client names (`fake.company()`), a start/end date range, a location, a list of 2-4 required skills from a bundle, a status (`Planned`, `Active`, `Completed`).

Forecast hours: for each employee-month, `forecast = 160 * allocation_fraction`, and for past months `actual = forecast ± small random noise`. Use `numeric` columns and round to 2 decimals.

---

## 6. Inserting fast

Inserting 2,000 rows is nothing, but allocations may reach 10,000+, and forecast rows 24,000+. Doing one `commit()` per row is very slow because each commit waits for the disk.

**Slow:**
```python
for row in rows:
    session.add(Allocation(**row))
    await session.commit()          # 10,000 round trips to disk
```

**Fast:** batch.
```python
BATCH = 500

async def bulk_insert(session, model, rows):
    for i in range(0, len(rows), BATCH):
        session.add_all([model(**r) for r in rows[i : i + BATCH]])
        await session.commit()
```
Or faster still, one statement per batch with Core inserts:

```python
from sqlalchemy import insert
await session.execute(insert(Allocation), rows[i : i + BATCH])
```
Exercise 3 below has you measure the difference.

**Insert order matters because of foreign keys:** skills → employees → employee_skills → projects → allocations → bench → forecast_hours. Parents first, children after.

---

## 7. Making it re-runnable

You'll run the script many times while developing. It must not pile up duplicates or crash on unique constraints. Wipe first:

```python
from sqlalchemy import text

async def reset(session):
    await session.execute(text(
        "TRUNCATE forecast_hours, bench_daily_snapshot, bench, allocations, "
        "employee_skills, projects, employees, skills RESTART IDENTITY CASCADE"
    ))
    await session.commit()
```
- `TRUNCATE` deletes all rows fast.
- `RESTART IDENTITY` resets auto-numbering so ids start at 1 again.
- `CASCADE` also clears tables that reference these.

Because the script truncates then re-inserts with a fixed seed, running it twice gives the identical database. That property is called **idempotent**.

Skeleton for the entry point:
```python
import asyncio
from app.db.session import SessionLocal

async def main():
    async with SessionLocal() as session:
        await reset(session)
        # build lists in memory, then bulk_insert in FK order
        ...

if __name__ == "__main__":
    asyncio.run(main())
```
Run it: `cd backend && uv run python ../data/generate.py` (you may need to set `PYTHONPATH=.` so `app` imports resolve).

**Safety idea:** `TRUNCATE` is destructive. Add a guard so you never run it against a real database, e.g. refuse unless `settings.postgres_host == "localhost"`.

---

## 8. Verifying the data

Don't trust the generator. Check your invariants with SQL.

**Counts**
```sql
SELECT count(*) FROM employees;           -- 2000
SELECT count(*) FROM projects;            -- 150
```

**Rule 3: nobody over 100% on any day.** Check a few dates:
```sql
SELECT employee_id, sum(allocation_pct) AS total
FROM allocations
WHERE '2026-06-15' BETWEEN start_date AND end_date
GROUP BY employee_id
HAVING sum(allocation_pct) > 100;
```
Expected: **zero rows**.

**Rule 1**
```sql
SELECT count(*) FROM allocations WHERE end_date < start_date;   -- 0
```

**Rule 4: bench people have no active allocation**
```sql
SELECT count(*)
FROM bench b
JOIN allocations a ON a.employee_id = b.employee_id
WHERE b.status = 'active' AND '2026-12-01' BETWEEN a.start_date AND a.end_date;
-- 0
```

**Distribution sanity**
```sql
SELECT grade, count(*) FROM employees GROUP BY grade ORDER BY count(*) DESC;
```
Should look like a pyramid (many Analysts, few Directors).

**Reproducibility test**
```bash
uv run python ../data/generate.py
docker exec rm-db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --data-only' | shasum > /tmp/run1.txt
uv run python ../data/generate.py
docker exec rm-db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --data-only' | shasum > /tmp/run2.txt
diff /tmp/run1.txt /tmp/run2.txt && echo "identical"
```
If this prints `identical`, your generator is deterministic.

---

## 9. Exercises

1. **Seeds.** In a Python shell, generate 5 names with `Faker.seed(42)`. Do it again. Do it with `Faker.seed(43)`. Describe what you see.
2. **Non-overlap.** Write `make_allocations` for one employee and write a small function `assert_no_overlap(rows)` that fails if any two rows' date ranges overlap. Run it on 1,000 random employees.
3. **Batching.** Insert 5,000 dummy rows one-commit-per-row, then in batches of 500. Time both with `time.perf_counter()`. Write down the ratio.
4. **Weights.** Generate 10,000 grades with your weights and count them with `collections.Counter`. Do they match your intended percentages?
5. **Planted cases.** After generating, run a query that counts bench employees at exactly 59, 60 and 61 days. Each should be at least 1.

---

## 10. Check yourself

**Q1. Why seed both `random` and `Faker`?**
They use separate random generators. Seeding only one leaves the other non-deterministic.

**Q2. You add one new `random.choice(...)` call near the top of the script. What happens to the data?**
Every value generated afterward changes, because the random sequence shifts. Evals built on the old data may need regenerating.

**Q3. Why use `TODAY = date(2026, 12, 1)` instead of `date.today()`?**
"Days on bench" and similar values would change daily, breaking stored eval answers.

**Q4. Why derive `bench` from allocations rather than generating it separately?**
Independent generation can contradict the allocations (someone on bench with an active project). Deriving enforces consistency by construction.

**Q5. Why batch inserts?**
Each commit forces a disk write; batching amortises that cost across hundreds of rows.

**Q6. What does `TRUNCATE ... RESTART IDENTITY CASCADE` do, and why is it dangerous?**
Deletes all rows, resets auto ids, and clears referencing tables. Run on the wrong database it erases real data, so guard it.

**Q7. Why plant boundary cases like 59/60/61 days on bench?**
They expose off-by-one mistakes (`>` vs `>=`) in generated SQL, which random data would rarely hit.

**Q8. Why `sorted(chosen)` when iterating over a set?**
Set order isn't guaranteed stable between runs; sorting keeps output deterministic.
