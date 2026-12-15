# Retail Daily Sales ETL

An automated batch pipeline that turns a store's daily point-of-sale exports into a tested, analytics-ready star schema, refreshed every morning at 06:00 by Apache Airflow.

**At a glance:** 4-step Airflow DAG (generate → load → dbt run → dbt test) · 41 s end-to-end run · 5,595 order lines across 7 days and 5 stores · 6 dbt models · 17/17 builds and data tests passing · idempotent loads (re-runs never duplicate data).

![Airflow DAG graph](docs/images/airflow-graph.png)

---

## Business problem

Store managers need yesterday's revenue, orders and average order value per store before the day starts. The point-of-sale system only produces a raw CSV export each night. This project automates the path from that file to a trusted reporting table, with tests that stop bad data before it reaches a dashboard.

## Architecture

```mermaid
flowchart LR
    A["generate_sales.py<br/>daily POS CSV"] --> B[("data/landing")]
    B --> C["load.py<br/>idempotent loader"]
    C --> D[("PostgreSQL<br/>raw.sales · raw.load_log")]
    D --> E["dbt staging<br/>stg_sales"]
    E --> F["dbt marts<br/>fct_sales · dim_store · dim_product · dim_date"]
    F --> G["agg_daily_revenue"]
    G --> H["SQL client / BI dashboard"]
```

Every step runs as a task in the Airflow DAG `retail_daily`, scheduled daily at 06:00 (America/St_Johns) with automatic retries.

## Tech stack

| Layer | Tool |
| --- | --- |
| Language | Python, SQL |
| Orchestration | Apache Airflow 3 (CeleryExecutor, Docker Compose) |
| Warehouse | PostgreSQL 16 |
| Transformation and tests | dbt Core 1.12 with dbt-postgres |
| Containers | Docker Engine, custom Airflow image (dbt in an isolated virtual environment) |
| Development | Ubuntu (VMware), VS Code, DBeaver, Git and GitHub |

## Data model

![dbt lineage graph](docs/images/dbt-lineage.png)

| Model | Type | Grain | Purpose |
| --- | --- | --- | --- |
| `stg_sales` | view | order line | Casts types, builds `order_line_id`, removes duplicate lines |
| `fct_sales` | incremental table | order line | Revenue fact; only new days are processed each run |
| `dim_store` | table | store | Store lookup |
| `dim_product` | table | product | Product lookup with current price |
| `dim_date` | table | day | Calendar attributes (weekday, ISO week, weekend flag) |
| `agg_daily_revenue` | table | day × store | Orders, units, revenue and average order value for managers |

## Data quality

- `unique` and `not_null` on every primary key (`order_line_id`, `store_id`, `product_id`).
- `relationships` tests from `fct_sales` to `dim_store` and `dim_product` (no orphan facts).
- Custom test `assert_revenue_non_negative`: the build fails if any line has negative revenue.
- Idempotent loading: `raw.load_log` records every file; a file already loaded is skipped, and each file loads in a single transaction (all or nothing).

## Results

Latest daily revenue by store, queried from the `analytics` schema (10 rows in 0.028 s):

![Revenue query results](docs/images/revenue-query.png)

Pipeline run: all four tasks succeeded in about 41 seconds (generate 15 s, load 1.2 s, dbt run 7.9 s, dbt test 4.5 s).

![Airflow task durations](docs/images/airflow-task-durations.png)

## Project structure

```text
retail-sales-etl/
├── dags/retail_daily.py         # Airflow DAG: generate >> load >> dbt_run >> dbt_test
├── src/generate_sales.py        # Simulates the nightly POS export (reproducible, seeded by date)
├── src/load.py                  # Idempotent CSV -> raw.sales loader
├── dbt/retail/                  # dbt project: staging, marts, tests
├── Dockerfile                   # Airflow image with pandas and an isolated dbt environment
├── docker-compose.yaml          # Airflow 3 + Redis + Postgres metadata DB + warehouse DB
└── docs/images/                 # Screenshots used in this README
```

## How to run it

Requirements: Docker Engine with Compose, Python 3.12 or later, Git.

```bash
git clone https://github.com/Kelechiede/retail-sales-etl.git
cd retail-sales-etl

# 1. Python environment (also provides the key generator below)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Environment file (not committed)
echo "AIRFLOW_UID=$(id -u)" > .env
python3 -c "from cryptography.fernet import Fernet; print('FERNET_KEY=' + Fernet.generate_key().decode())" >> .env

# 3. Build and start Airflow and the warehouse
docker compose build
docker compose up airflow-init
docker compose up -d
```

Open http://localhost:8080 (local login `airflow` / `airflow`), switch on `retail_daily` and click **Trigger**.

To run the steps by hand instead (with the virtual environment active):

```bash
export DBT_ENGINE_MANAGE_STATE=false   # keep dbt's optional cloud State plugin off
python src/generate_sales.py --days 7
python src/load.py
cd dbt/retail && dbt build --profiles-dir .
```

The credentials in this repository (`de` / `de`, `airflow` / `airflow`) are for a local demo only. In production they would come from a secrets manager or environment variables.

## What I would add next

- GitHub Actions CI that runs `dbt build` against a temporary Postgres on every pull request.
- A slowly changing dimension (dbt snapshot) to track product price history.
- Freshness checks on the source and failure alerts to Slack or email.
- A Power BI or Metabase dashboard on `agg_daily_revenue`.
- Backfill of 90 days of history using the generator's `--days` option.

## About

Built by **Kelechukwu (Kelechi) Ede**, MSc Data Science (OsloMet), MSc Software Engineering student at Memorial University of Newfoundland.

- Portfolio: [kelechiede.dev](https://kelechiede.dev)
- LinkedIn: [linkedin.com/in/kelechukwu-ede](https://www.linkedin.com/in/kelechukwu-ede)

All data in this project is synthetic.
