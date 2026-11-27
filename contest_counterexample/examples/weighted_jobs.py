"""Generate and validate weighted jobs, written one per line as start end payout."""

import random


MAX_JOBS = 200
DEMO_ROWS = ("0 1 30", "1 2 30", "0 2 100")


def generate(rng: random.Random) -> list[str]:
    rows = []
    for _ in range(rng.randint(2, 8)):
        start = rng.randint(0, 9)
        end = start + rng.randint(1, 5)
        payout = rng.randint(1, 100)
        rows.append(f"{start} {end} {payout}")
    return rows


def valid(rows: tuple[str, ...]) -> bool:
    if len(rows) > MAX_JOBS:
        return False
    for row in rows:
        if "\n" in row or "\r" in row:
            return False
        try:
            start, end, payout = map(int, row.split())
        except ValueError:
            return False
        if not (0 <= start < end and payout > 0):
            return False
    return True
