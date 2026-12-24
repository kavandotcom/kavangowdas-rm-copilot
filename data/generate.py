"""Synthetic data generator for rm-copilot.

Run from the backend folder:

    uv run python ../data/generate.py                 # dry run: build + summarise, no DB writes
    uv run python ../data/generate.py --load          # truncate + load every table built so far
    uv run python ../data/generate.py --employees 500 # smaller dataset

Design: ONE in-memory source of truth (org catalog -> employees -> weekly
availability timeline), then every table is derived from it so the tables
never contradict each other. Fixed seed => identical output on every run.

Built so far: mapping, all_geo_bench, bench_ageing, bench_trending,
bench_break_up_mapping, all_geo_forecast_final, all_geo_forecast_final_a_f, cy_plan
(all 8 tables).
"""

import argparse
import asyncio
import calendar
import random
import sys
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))                     # for `import catalog`, `import timeline`
sys.path.insert(0, str(HERE.parent / "backend"))  # for `import app...`

from faker import Faker  # noqa: E402

import catalog as cat  # noqa: E402
import timeline as tl  # noqa: E402

# "today" is fixed so the dataset is reproducible regardless of the run date
TODAY = date(2026, 12, 20)
CUR_MONDAY = tl.current_monday(TODAY)


# ---------------------------------------------------------------- helpers
def pick(rng: random.Random, weights: dict):
    """Weighted random choice from {value: weight}."""
    return rng.choices(list(weights), weights=list(weights.values()), k=1)[0]


def normalize(text: str) -> str:
    """'Real-time Analytics' -> 'real_time_analytics'."""
    return "".join(c.lower() if c.isalnum() else "_" for c in text).strip("_").replace("__", "_")


def D(x: float, nd: int = 2) -> Decimal:
    """Float -> Decimal (asyncpg wants Decimal for NUMERIC columns)."""
    return Decimal(f"{x:.{nd}f}")


def sub_rng(*parts) -> random.Random:
    """A small RNG derived from the seed + a key, so a value never depends on loop order."""
    return random.Random("|".join(str(p) for p in (cat.SEED, *parts)))


def add_months(d: date, k: int) -> date:
    idx = d.year * 12 + (d.month - 1) + k
    return date(idx // 12, idx % 12 + 1, 1)


def month_end(d: date) -> date:
    return date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])


# ---------------------------------------------------------------- mapping
def build_mapping_rows() -> list[dict]:
    """One row per (geo, cost_center). This is the org dimension table."""
    rows = []
    for geo, (_share, geography, _locations) in cat.GEOS.items():
        for cc, (group, cluster, capability, community, lead, skills) in cat.COST_CENTERS.items():
            rows.append(
                {
                    "geo": geo,
                    "cost_center": cc,
                    "group": group,
                    "geography": geography,
                    "group_category": f"{geography} {group}",
                    "skill": skills[0],
                    "us_uk_kdn_category": "Core" if group == "Core Consulting" else "Non-Core",
                    "capability_cluster": cluster,
                    "capability": capability,
                    "service_community": community,
                    "service_community_normalized": normalize(community),
                    "capability_lead": lead,
                    "l0": cluster,
                    "l1": capability,
                }
            )
    return rows


# ---------------------------------------------------------------- employees
def hash_geo(geo: str) -> int:
    """Stable small int per geo (Python's built-in hash() is randomised per run)."""
    return sum(ord(c) for c in geo)


def build_employees(n: int, rng: random.Random) -> list[dict]:
    """The employee master: one dict per person, all later tables derive from it."""
    fakers = {}
    for geo, locale in cat.FAKER_LOCALES.items():
        f = Faker(locale)
        f.seed_instance(cat.SEED + hash_geo(geo))
        fakers[geo] = f

    geo_weights = {g: v[0] for g, v in cat.GEOS.items()}
    cc_names = list(cat.COST_CENTERS)
    cc_weights = {c: cat.COST_CENTER_WEIGHTS.get(c, 1.0) for c in cc_names}

    employees = []
    used_emails = set()
    for i in range(n):
        geo = pick(rng, geo_weights)
        fk = fakers[geo]
        cc = pick(rng, cc_weights)
        _group, cluster, capability, community, cap_lead, skills = cat.COST_CENTERS[cc]
        employee_type = pick(rng, cat.EMPLOYEE_TYPES)

        # where the person is "from": full-timers are home-geo, borrowed come from
        # another geo, contractors are external
        if employee_type == "Full-time":
            source = geo
        elif employee_type == "Borrowed":
            source = rng.choice([g for g in cat.GEOS if g != geo])
        else:
            source = "Contractor"

        first, last = fk.first_name(), fk.last_name()
        base_email = f"{first}.{last}".lower().replace(" ", "").replace("'", "")
        email = f"{base_email}@example.com"
        if email in used_emails:  # keep emails unique
            email = f"{base_email}{i}@example.com"
        used_emails.add(email)

        job_level = pick(rng, cat.JOB_LEVELS)
        # seniority drives tenure: juniors joined recently, directors long ago
        tenure_years = {"Analyst": 1.5, "Consultant": 3, "Senior Consultant": 5,
                        "Manager": 8, "Senior Manager": 11, "Director": 14}[job_level]
        years = max(0.1, rng.gauss(tenure_years, tenure_years / 3))  # at least ~5 weeks
        start = TODAY - timedelta(days=int(years * 365))

        employees.append(
            {
                "idx": i,
                "employee_id": f"EMP{10001 + i}",
                "employee_name": f"{first} {last}",
                "email_id": email,
                "geo": geo,
                "location": rng.choice(cat.GEOS[geo][2]),
                "job_level": job_level,
                "employee_type": employee_type,
                "employee_status": pick(rng, cat.EMPLOYEE_STATUSES),
                "source": source,
                "cost_center": cc,
                "capability_cluster": cluster,
                "capability": capability,
                "service_community": community,
                "lead": cap_lead,
                "skills": skills,
                "primary_skill": rng.choice(skills),
                "start_date": start,
            }
        )

    # engagement-manager names per geo, picked from later per employee
    em_pool = {g: [fakers[g].name() for _ in range(40)] for g in cat.GEOS}
    for e in employees:
        e["em_name"] = sub_rng("em", e["employee_id"]).choice(em_pool[e["geo"]])
    return employees


# ---------------------------------------------------------------- calendar / hours model
HOLIDAYS = {  # (month, day), year-independent approximations; only weekday ones count
    "KGS": [(1, 26), (8, 15), (10, 2), (11, 9), (12, 25)],
    "US": [(1, 1), (1, 18), (5, 31), (7, 4), (9, 6), (11, 25), (12, 25)],
    "UK": [(1, 1), (5, 3), (5, 31), (8, 30), (12, 25), (12, 28)],
}
SENIOR = {"Manager", "Senior Manager", "Director"}


def weekdays_in_month(y: int, m: int) -> int:
    return sum(1 for d in range(1, calendar.monthrange(y, m)[1] + 1) if date(y, m, d).weekday() < 5)


def holiday_days(geo: str, y: int, m: int) -> int:
    return sum(1 for (mm, dd) in HOLIDAYS[geo] if mm == m and date(y, m, dd).weekday() < 5)


def month_hours(emp: dict, y: int, m: int, a: float) -> dict:
    """Hours for one employee-month, given the month's average availability `a`.

    Identity used by the guide:
        available = base - (chargeable + nap + business-dev + training + holiday + pto)
    Optional items shrink first if they would not fit; holidays then cap availability.
    """
    r = sub_rng("hours", emp["employee_id"], y, m)
    base = weekdays_in_month(y, m) * 8
    hol = holiday_days(emp["geo"], y, m) * 8
    senior = emp["job_level"] in SENIOR
    pto = 0 if r.random() < 0.8 else 8 * r.randint(1, 3)
    training = 0 if r.random() < 0.7 else r.choice([4, 8])
    nap = r.choice([0, 8, 8, 16, 24]) if senior else r.choice([0, 0, 0, 0, 4, 8])
    nbd = r.choice([0, 4, 8, 12]) if senior else r.choice([0, 0, 0, 4])
    opp = r.choice([0, 4, 8, 16]) if a >= tl.BENCH_THRESHOLD else r.choice([0, 0, 0, 4])
    proforma = r.choice([0, 8, 16]) if a >= 0.5 else r.choice([0, 0, 0, 0, 8])

    avail = a * base
    opt = {"opp": opp, "nbd": nbd, "nap": nap, "training": training, "pto": pto}
    for key in ("opp", "nbd", "nap", "training", "pto"):  # shrink optionals until it fits
        over = hol + sum(opt.values()) + avail - base
        if over > 0 and opt[key] > 0:
            opt[key] = max(0, opt[key] - over)
    avail = min(avail, base - hol - sum(opt.values()))
    avail = max(0.0, avail)
    fixed = hol + sum(opt.values())
    chargeable = max(0.0, base - fixed - avail)
    return {
        "base": base, "hol": hol, "pto": opt["pto"], "au_training": opt["training"],
        "nap": opt["nap"], "nbd": opt["nbd"], "opp": opt["opp"], "proforma": proforma,
        "avail": avail, "chargeable": chargeable, "fte_avail": avail / base if base else 0.0,
    }


def slab(a: float) -> tuple[str, int]:
    if a >= 0.75:
        return "Equal or Greater than 75%", 1
    if a >= 0.5:
        return "Less than 75%", 2
    if a >= 0.25:
        return "Less than 50%", 3
    return "Less than 25%", 4


# ---------------------------------------------------------------- per-employee prep
def prepare(employees: list[dict], availability: list[list[float]]) -> None:
    """Attach derived per-employee data: employed-from week, monthly hours, YTD util."""
    months = [add_months(TODAY.replace(day=1), k) for k in range(-12, 5)]  # Dec 2025 .. Apr 2027
    week_dates = [tl.week_start(CUR_MONDAY, w) for w in range(tl.N_WEEKS)]
    for e, av in zip(employees, availability):
        e["av"] = av
        # first week the person is employed (week containing the start date)
        e["w0"] = next((w for w in range(tl.N_WEEKS) if week_dates[w] + timedelta(days=6) >= e["start_date"]), tl.N_WEEKS)
        # weeks before the hire date are not "bench" - they simply don't exist for this person,
        # so bench streaks start counting at joining, never earlier
        for w in range(min(e["w0"], tl.N_WEEKS)):
            av[w] = 0.0
        hours = {}
        for ms in months:
            vals = [av[w] for w in range(e["w0"], tl.N_WEEKS)
                    if week_dates[w].year == ms.year and week_dates[w].month == ms.month]
            if vals:  # employed for at least one week of this month
                hours[(ms.year, ms.month)] = month_hours(e, ms.year, ms.month, sum(vals) / len(vals))
        e["hours"] = hours
        # YTD utilisation over the completed months of the current year
        ytd = [(h["chargeable"], h["base"]) for (y, m), h in hours.items() if y == TODAY.year and m < TODAY.month]
        e["ytd_chg"] = sum(c for c, _ in ytd)
        e["ytd_base"] = sum(b for _, b in ytd)


def e_group(e: dict) -> str:
    return {"KGS": "India_Offshore", "US": "US_Onshore", "UK": "UK_Onshore"}[e["geo"]]


# ---------------------------------------------------------------- bench rows
REASONS_NEW = ["Project completion", "Project ended early", "Client budget cuts", "Returned from leave"]
REASONS_OLD = ["Skill shortage in current market", "Awaiting client approval", "Skills mismatch for open demand", "Project completion"]
CLIENT_GEOS = {"KGS": ["India", "US-East", "US-West", "UK", "Open"], "US": ["US-East", "US-West", "Open"], "UK": ["UK", "US-East", "Open"]}


def bench_context(e: dict, w: int, snapshot: date) -> dict:
    """Fields shared by bench_trending and bench_break_up_mapping for one employee at a date."""
    r = sub_rng("bench", e["employee_id"], snapshot)
    age = tl.streak_before(e["av"], w)
    skills = [e["primary_skill"]] + [s for s in e["skills"] if s != e["primary_skill"]][:2]
    when = r.choice(["immediately", "in 2 weeks", "after month end", "from next quarter"])
    pref = r.choice([f"Prefers {e['location']}-based role.", "Open to relocation.", "Remote-friendly.", "Prefers client-site work."])
    return {
        "age": age,
        "a": e["av"][w],
        "rm_comments": f"Skills: {', '.join(skills)}; available {when}. {pref}",
        "client_geo": r.choice(CLIENT_GEOS[e["geo"]]),
        "reasons": r.choice(REASONS_OLD if age > 12 else REASONS_NEW),
        "status1": r.choice(["On Bench", "On Bench", "Looking for Assignment", "Available for Staffing"]),
        "status": r.choice(["Open for Assignment", "Bench"]),
    }


def build_bench_trending(employees) -> list[dict]:
    rows = []
    month_ends = [month_end(add_months(TODAY.replace(day=1), k)) for k in range(-12, 0)]  # Dec 2025 .. Nov 2026
    for fd in month_ends:
        w = (fd - CUR_MONDAY).days // 7 + tl.CUR  # week containing the snapshot date
        for e in employees:
            if w < e["w0"] or not tl.is_bench(e["av"][w]):
                continue
            c = bench_context(e, w, fd)
            rows.append(
                {
                    "employee_id": e["employee_id"], "cost_center": e["cost_center"], "geo": e["geo"],
                    "file_date": fd, "employee_name": e["employee_name"], "job_level": e["job_level"],
                    "employee_type": e["employee_type"], "fte_availability": D(c["a"]),
                    "location": e["location"], "availability_per": D(c["a"] * 100),
                    "primary_skill": e["primary_skill"], "bench_ageing_in_wks": c["age"],
                    "rm_comments": c["rm_comments"], "client_geo": c["client_geo"], "em_name": e["em_name"],
                    "merged": f"{e['employee_id']}|{e['cost_center']}|{e['geo']}", "reasons": c["reasons"],
                    "status1": c["status1"], "status": c["status"],
                    "capability_cluster": e["capability_cluster"], "capability": e["capability"],
                    "capability_lead": e["lead"], "l0": e["capability_cluster"], "l1": e["capability"],
                    "bucket": tl.age_slab(c["age"])[0], "service_community": e["service_community"],
                }
            )
    return rows


def build_bench_break_up(employees) -> list[dict]:
    rows = []
    for e in employees:
        if not tl.is_bench(e["av"][tl.CUR]):
            continue
        c = bench_context(e, tl.CUR, TODAY)
        rows.append(
            {
                "employee_id": e["employee_id"], "cost_center": e["cost_center"], "geo": e["geo"],
                "file_date": TODAY, "employee_name": e["employee_name"], "job_level": e["job_level"],
                "employee_type": e["employee_type"], "fte_availability": D(c["a"]),
                "location": e["location"], "availability_per": D(c["a"] * 100),
                "primary_skill": e["primary_skill"], "bench_ageing_in_wks": c["age"],
                "rm_comments": c["rm_comments"], "client_geo": c["client_geo"], "em_name": e["em_name"],
                "merged": f"{e['employee_id']}|{e['cost_center']}|{e['geo']}", "reasons": c["reasons"],
                "status1": c["status1"], "status": c["status"],
                "capability_cluster": e["capability_cluster"], "capability": e["capability"],
                "capability_lead": e["lead"], "l0": e["capability_cluster"], "l1": e["capability"],
                "bucket": "Long-term bench" if c["age"] >= 13 else "Short-term bench",
                "service_community": e["service_community"],
            }
        )
    return rows


# ---------------------------------------------------------------- all_geo_bench (current snapshot)
def build_all_geo_bench(employees, mapping_by_key) -> list[dict]:
    rows = []
    y, m = TODAY.year, TODAY.month
    for e in employees:
        if e["w0"] > tl.CUR:
            continue
        a = e["av"][tl.CUR]
        h = month_hours(e, y, m, a)
        a_eff = h["fte_avail"]  # holidays can shave a little off availability
        avail_ex_chg = h["base"] - h["chargeable"] - h["hol"] - h["pto"]
        a_chg = avail_ex_chg / h["base"]
        s1, s1_sort = slab(a_eff)
        s2, s2_sort = slab(a_chg)
        mp = mapping_by_key[(e["geo"], e["cost_center"])]
        rows.append(
            {
                "employee_id": e["employee_id"], "cost_center": e["cost_center"], "geo": e["geo"],
                "employee_name": e["employee_name"], "employee_type": e["employee_type"],
                "employee_status": e["employee_status"], "job_level": e["job_level"], "location": e["location"],
                "base": D(h["base"]), "chargeable": D(h["chargeable"]), "nbd": D(h["nbd"]), "hol": D(h["hol"]),
                "pto": D(h["pto"]), "au_training": D(h["au_training"]), "opp": D(h["opp"]), "nap": D(h["nap"]),
                "avail_ex_nap_bd_training_hol_pto": D(h["avail"]),
                "avail_ex_chgbl_hol_pto": D(avail_ex_chg),
                "avail_per_ex_nap_bd_training_hol_pto": D(a_eff, 2),
                "avail_per_ex_chgbl_hol_pto": D(a_chg, 2),
                "avail_slab_ex_nap_bd_training_hol_pto": s1, "avail_slab_ex_chgbl_hol_pto": s2,
                "fte_availability": D(a_eff, 2),
                "capability_cluster": e["capability_cluster"], "capability": e["capability"],
                "date_1": TODAY, "avail_c_sort": s2_sort, "avail_n_sort": s1_sort,
                "merged": f"{e['employee_id']}|{e['cost_center']}|{e['geo']}",
                "us_uk_kdn_category": mp["us_uk_kdn_category"], "primary_skill": e["primary_skill"],
                "email_id": e["email_id"],
                "bench_historic_weeks_75_1": tl.streak_before(e["av"], tl.CUR),
                "lead": e["lead"], "service_community": e["service_community"],
                "geo_emp_id": f"{e['geo']}-{e['employee_id']}",
                "l0": e["capability_cluster"], "l1": e["capability"], "others": None,
            }
        )
    return rows


# ---------------------------------------------------------------- bench_ageing (weekly, bench weeks only)
def build_bench_ageing(employees) -> list[dict]:
    rows, ind = [], 0
    for e in employees:
        av = e["av"]
        for w in range(max(0, e["w0"]), tl.N_WEEKS):
            if not tl.is_bench(av[w]):
                continue
            ind += 1
            hist, futr = tl.streak_before(av, w), tl.streak_after(av, w)
            hist_slab, hist_sort = tl.age_slab(hist)
            fut_slab, fut_sort = tl.age_slab(futr) if futr > 0 else (None, None)
            rows.append(
                {
                    "employee_id": e["employee_id"], "cost_center": e["cost_center"], "geo": e["geo"],
                    "week_starts_on": tl.week_start(CUR_MONDAY, w), "ind_id": ind,
                    "hours_1": D(av[w] * 40), "employee_name": e["employee_name"], "source": e["source"],
                    "employee_type": e["employee_type"], "job_level": e["job_level"], "location": e["location"],
                    "primary_skill": e["primary_skill"], "employee_status": e["employee_status"],
                    "slab": hist_slab, "email_id": e["email_id"], "lead": e["lead"],
                    "capability_cluster": e["capability_cluster"], "capability": e["capability"],
                    "service_community": e["service_community"], "d3": TODAY,
                    "bench_future_weeks_75_1": futr, "hist_wks_count_75_1": hist, "futr_wks_count_75_1": futr,
                    "weeks_slab_future_1": fut_slab, "weeks_slab_historic_1": hist_slab,
                    "history_slab_sort": hist_sort, "future_slab_sort": fut_sort,
                    "fte_availability": D(av[w]), "avail_per_ex_nap_bd_training_hol_pto": D(av[w]),
                    "employee_id_1": int(e["employee_id"][3:]), "bench_historic_weeks_75_1": hist,
                    "l0": e["capability_cluster"], "l1": e["capability"],
                }
            )
    return rows


# ---------------------------------------------------------------- forecast tables
def build_forecast_final(employees) -> list[dict]:
    rows = []
    months = [add_months(TODAY.replace(day=1), k) for k in range(0, 5)]  # Dec 2026 .. Apr 2027
    for e in employees:
        util = e["ytd_chg"] / e["ytd_base"] if e["ytd_base"] else 0.0
        stale = sub_rng("stale", e["employee_id"]).random() < 0.3  # legacy skill sometimes differs
        legacy_skill = sub_rng("stale2", e["employee_id"]).choice(e["skills"]) if stale else e["primary_skill"]
        for ms in months:
            h = e["hours"].get((ms.year, ms.month))
            if not h:
                continue
            rows.append(
                {
                    "employee_id": e["employee_id"], "month_starts_on": ms, "employee_name": e["employee_name"],
                    "geo": e["geo"], "job_level": e["job_level"], "employee_type": e["employee_type"],
                    "cost_center": e["cost_center"], "source": e["source"],
                    "proforma": D(h["proforma"]), "nap": D(h["nap"]), "base": D(h["base"]),
                    "chargeable": D(h["chargeable"]), "fte": D(1.0),
                    "capability_cluster": e["capability_cluster"], "capability": e["capability"],
                    "employee_status": e["employee_status"], "ind_id": f"IND{e['employee_id'][3:]}",
                    "primary_skill": legacy_skill,
                    "ytd_actual_util_per": f"{util:.2f}",
                    "chbl_hours": f"{e['ytd_chg']:.2f}",
                    "ytd_total_util_per": f"{min(1.0, util + 0.03):.2f}",
                    "lead": e["lead"], "service_community": e["service_community"],
                    "merged": f"{e['employee_id']}|{e['cost_center']}|{e['geo']}", "visibilityflag": "Y",
                    "primary_skill_only_one_to_be_added": e["primary_skill"],
                    "l0": e["capability_cluster"], "l1": e["capability"],
                    "start_date": e["start_date"].isoformat(), "employee_group": e_group(e),
                    "actual_hours": "0.00" if ms >= TODAY.replace(day=1) else f"{h['chargeable']:.2f}",
                }
            )
    return rows


def build_forecast_af(employees) -> list[dict]:
    rows = []
    months = [add_months(TODAY.replace(day=1), k) for k in range(-12, 5)]  # Dec 2025 .. Apr 2027
    for e in employees:
        for ms in months:
            h = e["hours"].get((ms.year, ms.month))
            if not h:
                continue
            actual = ms < TODAY.replace(day=1)  # past months hold actuals, later months forecast
            rows.append(
                {
                    "chargeable": D(h["chargeable"]), "nap": D(h["nap"]), "proforma": D(h["proforma"]),
                    "base": D(h["base"]), "month_starts_on": ms, "employee_id": e["employee_id"],
                    "employee_name": e["employee_name"], "ind_id": f"IND{e['employee_id'][3:]}",
                    "cost_center": e["cost_center"], "source": e["source"],
                    "employee_status": e["employee_status"], "fte": D(1.0),
                    "primary_skill": e["primary_skill"], "avbl_hours": D(h["avail"]), "geo": e["geo"],
                    "employee_type": e["employee_type"], "job_level": e["job_level"],
                    "capability_cluster": e["capability_cluster"], "capability": e["capability"],
                    "service_community": e["service_community"],
                    "chbl_hours": f"Chargeable: {h['chargeable']:.0f}, Available: {h['avail']:.0f}",
                    "lead": e["lead"], "l0": e["capability_cluster"],
                    "start_date": e["start_date"].isoformat(), "employee_group": e_group(e),
                    "actual_hours": f"{h['chargeable']:.2f}" if actual else "0.00",
                }
            )
    return rows


# ---------------------------------------------------------------- cy_plan (current-year plan, monthly)
LEVEL_NUM = {"Analyst": 1, "Consultant": 2, "Senior Consultant": 3, "Manager": 4, "Senior Manager": 5, "Director": 6}
TARGET_UTIL = {"Analyst": 0.85, "Consultant": 0.80, "Senior Consultant": 0.75, "Manager": 0.70,
               "Senior Manager": 0.60, "Director": 0.45}


def build_cy_plan(employees, mapping_by_key) -> list[dict]:
    """One row per employee per month of the current year, with year-to-date running totals."""
    rows = []
    y = TODAY.year
    for e in employees:
        mp = mapping_by_key[(e["geo"], e["cost_center"])]
        num = e["employee_id"][3:]
        ytd_chg = ytd_non = 0.0
        for mo in range(1, 13):
            h = e["hours"].get((y, mo))
            if not h:
                continue
            bd = h["nbd"] + h["opp"]
            non_chg = h["nap"] + bd + h["au_training"]
            ytd_chg += h["chargeable"]
            ytd_non += non_chg
            category = max(("Chargeable", h["chargeable"]), ("Available", h["avail"]),
                           ("NAP", h["nap"] + bd), key=lambda t: t[1])[0]
            net_days = weekdays_in_month(y, mo) - holiday_days(e["geo"], y, mo)
            rows.append(
                {
                    "employee_id": e["employee_id"], "month_starts_on": date(y, mo, 1), "category": category,
                    "month": f"{calendar.month_name[mo]} {y}",
                    "usid": f"US{num}" if e["geo"] == "US" else None,
                    "ukid": f"UK{num}" if e["geo"] == "UK" else None,
                    "us_level": f"L{LEVEL_NUM[e['job_level']]}" if e["geo"] == "US" else None,
                    "position": e["job_level"], "full_name": e["employee_name"],
                    "chbl": D(h["chargeable"]),
                    "du_ndu": "Non-DU" if e["job_level"] in ("Senior Manager", "Director") else "DU",
                    "nap": D(h["nap"]), "bd": D(bd), "avbl": D(h["avail"]),
                    "total_chbl": D(ytd_chg), "total_non_chbl": D(ytd_non), "total_hours": D(ytd_chg + ytd_non),
                    "cost_center": e["cost_center"], "geo": e["geo"], "emp_type": e["employee_type"],
                    "source": e["source"], "location": e["location"],
                    "chbl_hrs_for_util": D(h["chargeable"]), "non_chbl_hrs_for_util": D(non_chg),
                    "total_hrs_for_util": D(h["base"]), "avbl_hrs_for_util": D(h["avail"]),
                    "group": mp["group"], "capability_cluster": e["capability_cluster"],
                    "capability": e["capability"],
                    "service_community_normalized": mp["service_community_normalized"],
                    "service_community": e["service_community"], "l0": e["capability_cluster"],
                    "l1": e["capability"], "job_level_mapped1": f"Level {LEVEL_NUM[e['job_level']]}",
                    "networking_days": str(net_days), "target_util": D(TARGET_UTIL[e["job_level"]]),
                    "employee_type_mapped": e["employee_type"],
                }
            )
    return rows


# ---------------------------------------------------------------- loading
async def load_all(tables: dict) -> None:
    """tables: {ORM model: rows}. Truncate each table, then insert in chunks."""
    from sqlalchemy import insert, text

    from app.db.session import SessionLocal, engine

    async with SessionLocal() as session:
        names = ", ".join(f"{m.__table__.schema}.{m.__table__.name}" for m in tables)
        await session.execute(text(f"TRUNCATE {names} RESTART IDENTITY"))
        for model, rows in tables.items():
            for i in range(0, len(rows), 5000):
                await session.execute(insert(model), rows[i:i + 5000])
            print(f"  loaded {len(rows):>6} rows -> {model.__table__.schema}.{model.__table__.name}")
        await session.commit()
    await engine.dispose()


# ---------------------------------------------------------------- main
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--employees", type=int, default=2000)
    parser.add_argument("--load", action="store_true", help="write to the database")
    args = parser.parse_args()

    rng = random.Random(cat.SEED)
    mapping_rows = build_mapping_rows()
    mapping_by_key = {(r["geo"], r["cost_center"]): r for r in mapping_rows}
    employees = build_employees(args.employees, rng)
    availability, _ = tl.build_timeline(rng, employees, bench_share=0.08)
    prepare(employees, availability)

    built = {
        "mapping": mapping_rows,
        "all_geo_bench": build_all_geo_bench(employees, mapping_by_key),
        "bench_ageing": build_bench_ageing(employees),
        "bench_trending": build_bench_trending(employees),
        "bench_break_up_mapping": build_bench_break_up(employees),
        "all_geo_forecast_final": build_forecast_final(employees),
        "all_geo_forecast_final_a_f": build_forecast_af(employees),
        "cy_plan": build_cy_plan(employees, mapping_by_key),
    }
    print(f"employees: {len(employees)}   bench today: {len(built['bench_break_up_mapping'])}")
    for name, rows in built.items():
        print(f"  {name:28s} {len(rows):>7} rows")

    if args.load:
        from app.db.models import (
            AllGeoBench, AllGeoForecastFinal, AllGeoForecastFinalAF, BenchAgeing,
            BenchBreakUpMapping, BenchTrending, CYPlan, ForecastMapping,
        )
        asyncio.run(load_all({
            ForecastMapping: built["mapping"],
            AllGeoBench: built["all_geo_bench"],
            BenchAgeing: built["bench_ageing"],
            BenchTrending: built["bench_trending"],
            BenchBreakUpMapping: built["bench_break_up_mapping"],
            AllGeoForecastFinal: built["all_geo_forecast_final"],
            AllGeoForecastFinalAF: built["all_geo_forecast_final_a_f"],
            CYPlan: built["cy_plan"],
        }))
    else:
        print("(dry run - pass --load to write to the database)")


if __name__ == "__main__":
    main()
