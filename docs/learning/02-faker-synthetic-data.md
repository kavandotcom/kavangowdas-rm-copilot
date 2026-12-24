# 02. Synthetic Data with Faker

**Goal of this file:** by the end you understand `data/generate.py`, which fills the 8 reporting tables with ~2,000 invented employees and 12 months of bench and forecast history. The data must be realistic, **consistent across tables**, and **identical on every run**. The finished generator is in [data/](../../data/): `catalog.py`, `timeline.py` and `generate.py`.

**Prerequisite:** file 01 (the tables must exist and be migrated).

**Contents**
1. Why synthetic data, and why reproducible
2. Faker in five minutes
3. Randomness and seeds
4. Realism comes from rules
5. How the generator is built, stage by stage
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
- Don't use `datetime.now()` or `date.today()` inside the generator. Use a fixed `TODAY = date(2026, 12, 20)`. Otherwise "days on bench" changes every day.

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

### 4.2 A catalog instead of random words
Real people have related attributes: a Java engineer sits in an engineering cost center, reports to its lead, and knows Spring. Faker can't know that, so `data/catalog.py` holds an invented org catalog and every employee is built *from* it:

```python
COST_CENTERS = {
    # cost_center: (group, capability_cluster, capability, service_community, lead, skills)
    "Data Engineering": (
        "Core Consulting", "Data & Analytics", "Data Engineering", "Real-time Analytics",
        "Priya Raman", ["Python", "Spark", "Kafka", "Airflow", "SQL"],
    ),
    "SAP Services": (
        "Managed Services", "Enterprise Applications", "SAP ECC", "SAP Implementation",
        "Amit Patel", ["SAP MM", "SAP FICO", "SAP ABAP", "SAP SD"],
    ),
    # ... 14 cost centers in total
}
```
An employee picks a cost center (weighted), and then gets that cost center's cluster, capability, lead and one of its skills. That is why "who has Java and AWS?" later returns believable answers, and why the `mapping` table (one row per geo and cost center) agrees with every other table.

Names, emails and locations do come from Faker, with one locale per geo (`en_IN`, `en_US`, `en_GB`). Emails use `@example.com` so nothing can be a real address.

### 4.3 One source of truth: consistency rules
Eight tables describe the *same* people. If each table got its own random numbers, one employee could be "on bench" in `bench_break_up_mapping` and fully allocated in `all_geo_bench`, and every mixed question would return nonsense. So the generator builds **one weekly availability timeline per employee** and derives every table from it.

Write the rules down first. They become your tests (Part 8):

1. **Bench** means weekly availability >= 0.75, the same definition in every table.
2. Today's bench headcount is the **same number** in `all_geo_bench`, `bench_ageing` (this week) and `bench_break_up_mapping`, and they are the same people.
3. "Weeks on bench" is the **same** in `bench_ageing` and `bench_break_up_mapping`.
4. **Hours identity:** `base = chargeable + nap + nbd + opp + training + hol + pto + available`, and available is never negative.
5. The same employee and month show the **same hours** in `all_geo_forecast_final`, `all_geo_forecast_final_a_f` and `cy_plan`.
6. A bench streak **never starts before the hire date**.
7. Dates are in the past or future relative to the fixed `TODAY`, never `date.today()`.

### 4.4 Plant interesting cases on purpose
Your later questions are things like *"who's past the 60-day bench limit?"*. With purely random data you might get zero such people, or hundreds. So the generator shapes the distribution deliberately:

- **8% of employees on bench today**, chosen with grade weights (analysts are benched more often than directors).
- **A long tail of bench age:** 50% at 1 to 4 weeks, 27% at 5 to 12, 14% at 13 to 26, 9% at 27 to 52. That gives you enough "26+ weeks" people to test ageing questions.
- **A stale column on purpose:** about 30% of `all_geo_forecast_final.primary_skill` values differ from the real skill. The column comment says "do not use this for skill breakdowns", so a text-to-SQL tool that ignores the comment gets the wrong answer, and your eval can catch it.

The timeline works in whole weeks, so exact boundaries like 59, 60 and 61 days can't occur (60 days is about 8.6 weeks). Planting them is Exercise 5.

---

## 5. How the generator is built, stage by stage

Run it from `backend/`:
```bash
uv run python ../data/generate.py            # dry run: build everything, print row counts, write nothing
uv run python ../data/generate.py --load     # truncate and load all 8 tables
uv run python ../data/generate.py --employees 500
```

### Stage A: the catalog (`data/catalog.py`)
Pure data: `GEOS` (share of employees, region bucket, locations), `JOB_LEVELS` (weights that form a pyramid), `EMPLOYEE_TYPES`, `COST_CENTERS`, and one `SEED = 42`. Change the world here, not in the logic.

### Stage B: `mapping` and the employee master
`build_mapping_rows()` makes one row per (geo, cost center): 3 geos x 14 cost centers = 42 rows. `build_employees(n, rng)` makes `n` dicts, one per person. Two helpers matter:

```python
def pick(rng, weights):                    # weighted choice from {value: weight}
    return rng.choices(list(weights), weights=list(weights.values()), k=1)[0]

def sub_rng(*parts):                       # a small RNG derived from the seed + a key
    return random.Random("|".join(str(p) for p in (cat.SEED, *parts)))
```
`sub_rng("hours", employee_id, year, month)` gives an employee-month its own random stream. Because it depends on the *key* and not on loop order, adding an employee or reordering a loop doesn't change anyone else's numbers. That is a more robust version of "seed once and hope".

Seniority drives tenure (analysts about 1.5 years, directors about 14), so hire dates make sense. The employee master stays **in memory**; there is no `employees` table.

### Stage C: the availability timeline (`data/timeline.py`)
For each employee, a list of 73 weekly values: 52 past weeks, the current week, 20 future weeks. Each value is the fraction of capacity that is *not* allocated.

The algorithm builds **spells**, runs of weeks with one level, anchored on today:
1. Choose exactly `round(0.08 x employees)` people to be on bench *this* week (weighted by grade).
2. For each, draw how long they have already been on bench (the long-tail mix above) and how much longer they will stay.
3. Fill their bench spell, then work **backwards** with alternating allocation and short bench spells, and **forwards** with an allocation that may end in a future bench spell.
4. For everyone else, do the same around a current allocation spell.

Bench levels are 0.75 to 1.0; allocated levels are 0.0 to 0.5, so there is no ambiguity about who is on bench. Tuning the spell probabilities until the bench share is **roughly flat around 5 to 8% over the whole history** (not 2% for months and then a spike) took three tries. Plot the share per week to check; the first version had an unrealistic dip.

Weeks before the hire date are zeroed out so a streak can't begin before the person joined.

### Stage D: from weekly availability to monthly hours
`month_hours(emp, year, month, a)` turns an average availability `a` into hours that obey the identity in rule 4: working days times 8 give `base`; holidays (per geo), PTO, training, NAP and business development are drawn; chargeable is **whatever is left** after available hours. If the optional items would not fit, they shrink first. This is the trick that keeps the identity exact on every row.

### Stage E: derive each table
| Function | Rows | Logic |
| --- | --- | --- |
| `build_all_geo_bench` | one per employee | the current week's availability and this month's hours, with the slab labels |
| `build_bench_ageing` | one per employee per **bench** week | consecutive bench weeks so far (`streak_before`) and still to come (`streak_after`), mapped to 1-4 / 5-12 / 13-26 / 26+ |
| `build_bench_trending` | one per bench employee per month end | the same fields, looked up at the last day of each of 12 months |
| `build_bench_break_up` | today's bench | adds reasons, RM comments built from the person's skills, preferred client geo |
| `build_forecast_final` | employee x 5 months | hours for this month and the next 4 |
| `build_forecast_af` | employee x 17 months | actuals for past months (as text), forecast after |
| `build_cy_plan` | employee x months of this year | monthly hours plus running year-to-date totals and a target by grade |

### Stage F: some columns are text on purpose
Several columns are `String` even though they hold numbers (`ytd_actual_util_per`, `actual_hours`, `chbl_hours`, `networking_days`). The generator writes them as text, exactly like the source schema, so a text-to-SQL tool has to `CAST` them. Don't "fix" this in the generator: it is part of what Phase 1 must learn.

---

## 6. Inserting fast

Inserting 2,000 rows is nothing, but `all_geo_forecast_final_a_f` has ~34,000 and `cy_plan` ~24,000. One `commit()` per row would be very slow, because each commit waits for the disk.

**Slow:**
```python
for row in rows:
    session.add(AllGeoBench(**row))
    await session.commit()          # one round trip to disk per row
```

**Fast:** one `insert` per batch of rows, one commit at the end:
```python
for i in range(0, len(rows), 5000):
    await session.execute(insert(model), rows[i:i + 5000])
await session.commit()
```
Two details that bite:
- **NUMERIC columns need `Decimal`**, not `float`, with asyncpg. The generator has a tiny helper `D(x, nd=2)` that returns `Decimal(f"{x:.{nd}f}")`.
- **Every row dict must have the same keys.** Put `None` for empty columns instead of leaving the key out.

Exercise 3 has you measure the difference.

---

## 7. Making it re-runnable

You'll run the script many times while developing. It must not pile up duplicates or crash on primary keys. It wipes first, in one statement:

```python
names = ", ".join(f"{m.__table__.schema}.{m.__table__.name}" for m in tables)
await session.execute(text(f"TRUNCATE {names} RESTART IDENTITY"))
```
- `TRUNCATE` deletes all rows fast.
- `RESTART IDENTITY` resets auto-numbering, so `all_geo_forecast_final_a_f.id` starts at 1 again.
- There is no `CASCADE` here because these tables have no foreign keys. (With FKs you would need it, or you would truncate children first.)

Because the script truncates and re-inserts with a fixed seed, running it twice gives the identical database. That property is called **idempotent**.

**Dry run by default.** Without `--load` the script builds everything in memory and prints row counts, so you can change the logic and see the numbers before touching the database. `--load` is the only thing that writes.

**Safety idea:** `TRUNCATE` is destructive. Add a guard so you never run it against a real database, e.g. refuse unless `settings.postgres_host == "localhost"`.

---

## 8. Verifying the data

Don't trust the generator. Check the rules from Part 4.3 with SQL. These are the real checks; run them after every change to the generator.

**Counts**
```sql
SELECT count(*) FROM bench.all_geo_bench;                 -- 2000
SELECT count(*) FROM forecast.mapping;                    -- 42
```

**Rules 1 and 2: one bench headcount everywhere**
```sql
SELECT
  (SELECT count(*) FROM bench.all_geo_bench
     WHERE avail_slab_ex_nap_bd_training_hol_pto = 'Equal or Greater than 75%') AS all_geo_bench,
  (SELECT count(*) FROM bench.bench_break_up_mapping) AS break_up,
  (SELECT count(*) FROM bench.bench_ageing WHERE week_starts_on = date '2026-12-14') AS ageing_now;
-- 160 | 160 | 160
```
Then check they are the *same people*:
```sql
SELECT count(*) FROM bench.all_geo_bench b
LEFT JOIN bench.bench_break_up_mapping k USING (employee_id)
WHERE b.avail_slab_ex_nap_bd_training_hol_pto = 'Equal or Greater than 75%' AND k.employee_id IS NULL;
-- 0
```

**Rule 3: same weeks on bench in two tables**
```sql
SELECT count(*) FROM bench.bench_break_up_mapping k
JOIN bench.bench_ageing a ON a.employee_id = k.employee_id AND a.week_starts_on = date '2026-12-14'
WHERE a.hist_wks_count_75_1 <> k.bench_ageing_in_wks;
-- 0
```

**Rule 4: the hours identity**
```sql
SELECT count(*) FROM bench.all_geo_bench
WHERE abs(base - (chargeable + nap + nbd + opp + au_training + hol + pto
                  + avail_ex_nap_bd_training_hol_pto)) > 0.02
   OR avail_ex_nap_bd_training_hol_pto < 0;
-- 0
```

**Rule 5: same hours in the forecast tables and `cy_plan`**
```sql
SELECT count(*) FROM forecast.cy_plan c
JOIN forecast.all_geo_forecast_final f
  ON f.employee_id = c.employee_id AND f.month_starts_on = c.month_starts_on
WHERE c.chbl <> f.chargeable;
-- 0
```

**Distribution sanity**
```sql
SELECT slab, count(*) FROM bench.bench_ageing
WHERE week_starts_on = date '2026-12-14' GROUP BY slab ORDER BY 1;
SELECT job_level, count(*) FROM bench.all_geo_bench GROUP BY 1 ORDER BY 2 DESC;
```
Ageing should show all four brackets, and grades should look like a pyramid.

**Reproducibility test**
```bash
uv run python ../data/generate.py > /tmp/run1.txt
uv run python ../data/generate.py > /tmp/run2.txt
diff /tmp/run1.txt /tmp/run2.txt && echo "identical"
```
That compares the printed summary. For a full check, dump the data after each `--load` and compare checksums:
```bash
docker exec rm-db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --data-only' | shasum
```

These checks found two real bugs in the first version: a bench streak that counted weeks before the employee was hired, and a timeline whose bench share dipped to 2% mid-history. Verification is not optional.

---

## 9. Exercises

1. **Seeds.** In a Python shell, generate 5 names with `Faker.seed(42)`. Do it again. Do it with `Faker.seed(43)`. Describe what you see.
2. **Per-key randomness.** Call `sub_rng("hours", "EMP10001", 2026, 12)` twice and confirm the first `random()` is the same. Now call it for a different employee. Why is this safer than one global `random.seed(42)`?
3. **Batching.** Insert 5,000 dummy rows one-commit-per-row into a scratch table, then in batches of 500. Time both with `time.perf_counter()`. Write down the ratio.
4. **Weights.** Generate 10,000 grades with `JOB_LEVELS` and count them with `collections.Counter`. Do they match your intended percentages?
5. **Planted cases.** Today the bench ages are whole weeks, so the 60-day boundary is not testable. Add a step to `build_timeline` that forces at least two people to be exactly 8 weeks (56 days), 9 weeks (63 days) and 10 weeks (70 days) on bench. Re-run the verification queries. Which of them still pass?
6. **Break it.** In `month_hours`, remove the "shrink optional items" loop. Re-run the hours identity query. How many rows violate it, and why?
7. **Plot it.** Count bench employees per week (`SELECT week_starts_on, count(DISTINCT employee_id) FROM bench.bench_ageing GROUP BY 1`). Is the line roughly flat? What would you change if it weren't?

---

## 10. Check yourself

**Q1. Why seed both `random` and `Faker`?**
They use separate random generators. Seeding only one leaves the other non-deterministic.

**Q2. You add one new `random.choice(...)` call near the top of the script. What happens to the data?**
Every value generated afterward from that stream changes, because the sequence shifts. Evals built on the old data may need regenerating. Per-key generators (`sub_rng`) limit the damage to the things that use them.

**Q3. Why use `TODAY = date(2026, 12, 20)` instead of `date.today()`?**
"Weeks on bench" and similar values would change daily, breaking stored eval answers.

**Q4. Why derive every table from one weekly timeline instead of generating each table independently?**
Independent generation can contradict itself (someone on bench in one table and fully allocated in another). Deriving from one source enforces consistency by construction, and the SQL checks in Part 8 confirm it.

**Q5. Why batch inserts?**
Each commit forces a disk write; batching amortises that cost across thousands of rows.

**Q6. Why does the generator write `Decimal` and not `float` for NUMERIC columns?**
asyncpg expects `Decimal` for numeric parameters, and `Decimal` keeps exact two-decimal values.

**Q7. What does `TRUNCATE ... RESTART IDENTITY` do, and why is it dangerous?**
Deletes all rows and resets auto ids. Run on the wrong database it erases real data, so guard it.

**Q8. Why shape the data on purpose (8% bench, a long tail, a stale column)?**
Random data rarely produces the cases your questions and evals need. Planting them gives enough "26+ weeks" people to test ageing, and a trap that tests whether the SQL tool reads column comments.

**Q9. Why is `cy_plan`'s primary key now `employee_id` plus five other columns?**
Without `employee_id`, two employees with the same grade, cost center, geo, type and location collide in the same month and the insert fails.

**Q10. Why are some numeric-looking columns stored as text?**
They mirror the source schema, and they test whether the Phase 1 tool remembers to `CAST` them.
