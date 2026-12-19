FROM apache/airflow:2.11.0-python3.11

USER root

RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

USER airflow

RUN pip uninstall -y \
    apache-airflow-providers-snowflake \
    snowflake-snowpark-python

RUN pip install --no-cache-dir \
    "apache-airflow==2.11.0" \
    "dlt[postgres,sql_database]==1.33.0" \
    "dbt-core==1.12.8" \
    "dbt-postgres==1.11.0"

RUN pip check
