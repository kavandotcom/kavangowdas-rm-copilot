"""Weekly availability timeline: the single source of truth every table derives from.

availability[w] is the fraction (0.0-1.0) of an employee's capacity that is
NOT allocated in week w. "On bench" means availability >= 0.75, which is the
bench definition used in the column comments.

Week index layout (N_WEEKS = 73):
    0 .. CUR-1   past weeks (12 months of history)
    CUR          the current week
    CUR+1 ..     future (forecast) weeks
"""

import math
import random
from datetime import date, timedelta

N_PAST = 52
N_FUTURE = 20
CUR = N_PAST
N_WEEKS = N_PAST + 1 + N_FUTURE
BENCH_THRESHOLD = 0.75

# relative likelihood of being on bench today, by grade (seniors are rarely benched)
BENCH_LEVEL_FACTOR = {
    "Analyst": 1.3, "Consultant": 1.2, "Senior Consultant": 1.0,
    "Manager": 0.7, "Senior Manager": 0.3, "Director": 0.1,
}


def current_monday(today: date) -> date:
    return today - timedelta(days=today.weekday())


def week_start(cur_monday: date, w: int) -> date:
    return cur_monday + timedelta(weeks=w - CUR)


def _weighted_sample_without_replacement(rng, weights: list[float], k: int) -> set[int]:
    """Efraimidis-Spirakis: pick k indexes, heavier weight => more likely."""
    keys = [(rng.random() ** (1.0 / w), i) for i, w in enumerate(weights)]
    keys.sort(reverse=True)
    return {i for _, i in keys[:k]}


def _bench_age(rng) -> int:
    """Weeks already spent on bench today: mostly short, with a long tail."""
    r = rng.random()
    if r < 0.50:
        return rng.randint(1, 4)
    if r < 0.77:
        return rng.randint(5, 12)
    if r < 0.91:
        return rng.randint(13, 26)
    return rng.randint(27, N_PAST)  # the 26+ week tail


def _bench_remaining(rng) -> int:
    """Further weeks the person is expected to stay on bench (forecast)."""
    r = rng.random()
    if r < 0.45:
        return rng.randint(0, 5)
    if r < 0.75:
        return rng.randint(6, 15)
    return N_FUTURE  # still benched at the end of the horizon


def _bench_level(rng) -> float:
    return rng.choices([1.0, 0.95, 0.9, 0.85, 0.8, 0.75], weights=[45, 15, 15, 12, 8, 5])[0]


def _alloc_level(rng) -> float:
    # mostly fully allocated; some partial allocation, but always < 0.75
    return rng.choices([0.0, 0.1, 0.2, 0.35, 0.5], weights=[60, 15, 12, 8, 5])[0]


def _fill(av: list, start: int, length: int, level: float) -> None:
    for w in range(max(0, start), min(N_WEEKS, start + length)):
        av[w] = level


def build_timeline(rng: random.Random, employees: list[dict], bench_share: float = 0.08):
    """Return (availability, bench_today_idx).

    availability[i] is a list of N_WEEKS floats for employees[i].
    Exactly round(bench_share * eligible) employees are on bench in the current week,
    with a realistic spread of bench ages.
    """
    n = len(employees)
    eligible = [i for i, e in enumerate(employees) if e["employee_status"] == "Active"]
    k = round(bench_share * n)
    weights = [BENCH_LEVEL_FACTOR[employees[i]["job_level"]] for i in eligible]
    chosen = {eligible[j] for j in _weighted_sample_without_replacement(rng, weights, k)}

    availability = []
    for i in range(n):
        av = [0.0] * N_WEEKS
        if i in chosen:
            age = _bench_age(rng)
            remaining = _bench_remaining(rng)
            b_start = CUR - age + 1
            _fill(av, b_start, age + remaining, _bench_level(rng))
            back_end = b_start - 1            # last week before the current bench spell
            fwd_start = CUR + remaining + 1   # first week after it ends
            fwd_state = "alloc"
        else:
            alloc_age = rng.randint(1, 40)
            back_end = CUR - alloc_age        # last week before the current allocation
            remaining_alloc = int(rng.expovariate(1 / 70))
            _fill(av, back_end + 1, alloc_age + remaining_alloc, _alloc_level(rng))
            fwd_start = CUR + remaining_alloc + 1
            # some projects end inside the horizon -> potential future bench
            fwd_state = "bench" if rng.random() < 0.6 else "alloc"

        # ---- backwards: alternate allocation / short bench spells until week 0
        pos = back_end
        # a currently-benched person must have an allocation right before the bench
        # spell; an allocated person may well have been benched just before it
        state = "alloc" if i in chosen else ("bench" if rng.random() < 0.3 else "alloc")
        while pos >= 0:
            if state == "alloc":
                length = max(4, int(rng.gauss(26, 10)))
                _fill(av, pos - length + 1, length, _alloc_level(rng))
                state = "bench" if rng.random() < 0.3 else "alloc"
            else:
                length = rng.randint(1, 10)
                _fill(av, pos - length + 1, length, _bench_level(rng))
                state = "alloc"
            pos -= length

        # ---- forwards: after the current spell, fill to the end of the horizon
        pos = fwd_start
        state = fwd_state
        while pos < N_WEEKS:
            if state == "bench":
                length = rng.randint(1, 12)
                _fill(av, pos, length, _bench_level(rng))
                state = "alloc"
            else:
                length = max(4, int(rng.gauss(26, 10)))
                _fill(av, pos, length, _alloc_level(rng))
                state = "bench" if rng.random() < 0.3 else "alloc"
            pos += length

        availability.append(av)
    return availability, chosen


def is_bench(a: float) -> bool:
    return a >= BENCH_THRESHOLD


def streak_before(av: list[float], w: int) -> int:
    """Consecutive bench weeks ending at week w (inclusive)."""
    n = 0
    while w - n >= 0 and is_bench(av[w - n]):
        n += 1
    return n


def streak_after(av: list[float], w: int) -> int:
    """Consecutive bench weeks starting at week w+1."""
    n = 0
    while w + 1 + n < N_WEEKS and is_bench(av[w + 1 + n]):
        n += 1
    return n


def age_slab(weeks: int) -> tuple[str, int]:
    """Bench-age bracket and its sort order."""
    if weeks <= 4:
        return "1-4 weeks", 1
    if weeks <= 12:
        return "5-12 weeks", 2
    if weeks <= 26:
        return "13-26 weeks", 3
    return "26+ weeks", 4
