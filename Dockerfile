FROM apache/airflow:3.4.1

RUN pip install --no-cache-dir "apache-airflow==3.4.1" pandas faker

RUN python -m venv /home/airflow/dbt_venv && \
    /home/airflow/dbt_venv/bin/pip install --no-cache-dir dbt-postgres "dbt-core<1.13"