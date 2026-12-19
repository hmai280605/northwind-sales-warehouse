"""DAG 2: dbt biến đổi Staging thành star schema và chạy toàn bộ test."""
from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.operators.bash import BashOperator

PROJECT_DIR = "/opt/airflow/project"
DBT_DIR = f"{PROJECT_DIR}/northwind_dbt"

default_args = {
    "owner": "northwind",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}


def dbt(command):
    return f"cd {DBT_DIR} && dbt {command} --profiles-dir {PROJECT_DIR}"


with DAG(
    dag_id="build_dimension_and_fact_tables",
    description="Transform: Staging -> DWH star schema (dbt)",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 12, 19, tz="Asia/Ho_Chi_Minh"),
    schedule=None,  # không có lịch riêng, do DAG load_raw_data kích hoạt
    catchup=False,
    max_active_runs=1,
    tags=["northwind", "transform", "dbt"],
) as dag:

    # Dung lai neu du lieu trong Staging qua cu.
    dbt_source_freshness = BashOperator(
        task_id="dbt_source_freshness",
        bash_command=dbt("source freshness"),
    )

    dbt_cleaning = BashOperator(
        task_id="dbt_cleaning",
        bash_command=dbt("run --select path:models/cleaning"),
    )

    dbt_dimensions = BashOperator(
        task_id="dbt_dimensions",
        bash_command=dbt("run --select path:models/marts/dimensions"),
    )

    dbt_fact_sales = BashOperator(
        task_id="dbt_fact_sales",
        bash_command=dbt("run --select fact_sales"),
    )

    # fact_orders cộng doanh thu từ fact_sales nên phải chạy sau.
    dbt_fact_orders = BashOperator(
        task_id="dbt_fact_orders",
        bash_command=dbt("run --select fact_orders"),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=dbt("test"),
    )

    dbt_source_freshness >> dbt_cleaning >> dbt_dimensions >> dbt_fact_sales >> dbt_fact_orders >> dbt_test
