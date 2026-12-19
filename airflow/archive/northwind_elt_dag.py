from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT_DIR = "/opt/airflow/project"
DBT_DIR = f"{PROJECT_DIR}/northwind_dbt"

DBT_ARGS = f"--profiles-dir {PROJECT_DIR}"

default_args = {
    "owner": "northwind",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="northwind_elt_pipeline",
    description="Northwind Sales Data Warehouse ELT Pipeline",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 12, 19, tz="Asia/Ho_Chi_Minh"),
    schedule="0 2 * * *",
    catchup=False,
    max_active_runs=1,
    tags=["northwind", "elt", "dlt", "dbt"],
) as dag:

    extract_load = BashOperator(
        task_id="extract_load",
        bash_command=f"python {PROJECT_DIR}/dlt_pipeline.py",
        env={
            "NORTHWIND_SOURCE_DSN":
                "postgresql://northwind:northwind@source-db:5432/northwind",
            "NORTHWIND_WAREHOUSE_DSN":
                "postgresql://warehouse:warehouse@dwh-db:5432/warehouse",
        },
        append_env=True,
    )

    dbt_cleaning = BashOperator(
        task_id="dbt_cleaning",
        bash_command=f"cd {DBT_DIR} && dbt run {DBT_ARGS} --select path:models/cleaning",
    )

    dbt_dimensions = BashOperator(
        task_id="dbt_dimensions",
        bash_command=f"cd {DBT_DIR} && dbt run {DBT_ARGS} --select path:models/marts/dimensions",
    )

    dbt_fact_sales = BashOperator(
        task_id="dbt_fact_sales",
        bash_command=f"cd {DBT_DIR} && dbt run {DBT_ARGS} --select fact_sales",
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {DBT_DIR} && dbt test {DBT_ARGS}",
    )

    extract_load >> dbt_cleaning >> dbt_dimensions >> dbt_fact_sales >> dbt_test
