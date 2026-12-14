"""Load landing CSVs into raw.sales. Idempotent: each file is loaded once."""
import os
import pathlib

import pandas as pd
import sqlalchemy as sa

try:
    import psycopg2  # noqa: F401  (your venv)
    DRIVER = "psycopg2"
except ImportError:
    DRIVER = "psycopg"  # Airflow 3 image ships psycopg v3

ROOT = pathlib.Path(__file__).resolve().parents[1]
LANDING = ROOT / "data" / "landing"
HOST = os.getenv("WAREHOUSE_HOST", "localhost")  # "warehouse" inside Airflow
engine = sa.create_engine(f"postgresql+{DRIVER}://de:de@{HOST}:5432/warehouse")

DDL = [
    "create schema if not exists raw",
    """create table if not exists raw.load_log(
           file_name text primary key, rows int, loaded_at timestamptz)""",
    """create table if not exists raw.sales(
           order_id text, store_id text, product_id text, qty int,
           unit_price numeric(10,2), ts timestamp, _source_file text)""",
]


def load_file(path: pathlib.Path) -> int:
    with engine.begin() as con:  # one transaction per file: all or nothing
        seen = con.execute(sa.text("select 1 from raw.load_log where file_name = :f"),
                           {"f": path.name}).first()
        if seen:
            print(f"skip {path.name} (already loaded)")
            return 0
        df = pd.read_csv(path, parse_dates=["ts"])
        df["_source_file"] = path.name
        df.to_sql("sales", con, schema="raw", if_exists="append", index=False,
                  method="multi", chunksize=1000)
        con.execute(sa.text("insert into raw.load_log(file_name, rows, loaded_at) "
                            "values (:f, :r, now())"), {"f": path.name, "r": len(df)})
        print(f"loaded {path.name}: {len(df)} rows")
        return len(df)


def main():
    with engine.begin() as con:
        for stmt in DDL:
            con.execute(sa.text(stmt))
    files = sorted(LANDING.glob("sales_*.csv"))
    total = sum(load_file(p) for p in files)
    print(f"done: {len(files)} files checked, {total} new rows")


if __name__ == "__main__":
    main()