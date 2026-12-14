"""Simulate a point-of-sale export: one CSV per day in data/landing/."""
import argparse
import datetime as dt
import pathlib
import random

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
LANDING = ROOT / "data" / "landing"
STORES = ["S01", "S02", "S03", "S04", "S05"]
# 50 products with fixed prices (same every run)
PRICES = {f"P{i:03d}": round(random.Random(i).uniform(2, 120), 2) for i in range(1, 51)}


def generate(day: dt.date, orders: int = 400) -> pd.DataFrame:
    rng = random.Random(day.toordinal())  # same date -> same data (reproducible)
    rows = []
    for n in range(1, orders + 1):
        order_id = f"{day:%Y%m%d}-{n:05d}"
        store = rng.choice(STORES)
        ts = dt.datetime.combine(day, dt.time(8)) + dt.timedelta(seconds=rng.randint(0, 13 * 3600))
        for pid in rng.sample(list(PRICES), k=rng.randint(1, 3)):  # 1-3 products per order
            rows.append({"order_id": order_id, "store_id": store, "product_id": pid,
                         "qty": rng.randint(1, 5), "unit_price": PRICES[pid],
                         "ts": ts.isoformat(timespec="seconds")})
    return pd.DataFrame(rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--date", help="YYYY-MM-DD (default: yesterday)")
    p.add_argument("--days", type=int, default=1, help="how many days back to generate")
    args = p.parse_args()
    end = dt.date.fromisoformat(args.date) if args.date else dt.date.today() - dt.timedelta(days=1)
    LANDING.mkdir(parents=True, exist_ok=True)
    for i in range(args.days):
        day = end - dt.timedelta(days=i)
        path = LANDING / f"sales_{day}.csv"
        df = generate(day)
        df.to_csv(path, index=False)
        print(f"wrote {path.name}: {len(df)} rows")


if __name__ == "__main__":
    main()