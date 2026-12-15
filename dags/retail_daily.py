"""Daily retail pipeline: generate -> load -> dbt run -> dbt test."""
from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

ENV = {
    "WAREHOUSE_HOST": "warehouse",       # Postgres container name on the Docker network
    "DBT_ENGINE_MANAGE_STATE": "false",  # never try to sign in to dbt State
}
DBT = (
    "cd /opt/airflow/dbt/retail && /home/airflow/dbt_venv/bin/dbt {cmd} "
    "--profiles-dir . --target-path /tmp/dbt_target --log-path /tmp/dbt_logs"
)

with DAG(
    dag_id="retail_daily",
    description="Nightly POS sales ETL into the analytics star schema",
    schedule="0 6 * * *",  # 06:00 every day
    start_date=pendulum.datetime(2026, 12, 1, tz="America/St_Johns"),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=2)},
    tags=["retail", "portfolio"],
) as dag:
    generate = BashOperator(task_id="generate", env=ENV, append_env=True,
                            bash_command="python /opt/airflow/src/generate_sales.py")
    load = BashOperator(task_id="load", env=ENV, append_env=True,
                        bash_command="python /opt/airflow/src/load.py")
    dbt_run = BashOperator(task_id="dbt_run", env=ENV, append_env=True,
                           bash_command=DBT.format(cmd="run"))
    dbt_test = BashOperator(task_id="dbt_test", env=ENV, append_env=True,
                            bash_command=DBT.format(cmd="test"))

    generate >> load >> dbt_run >> dbt_test
