"""DAG 1: dlt nạp lại toàn bộ 8 bảng từ backend vào Staging, rồi kích hoạt DAG 2."""
from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.trigger_dagrun import TriggerDagRunOperator

PROJECT_DIR = "/opt/airflow/project"

default_args = {
    "owner": "northwind",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="load_raw_data",
    description="Extract-Load: backend Northwind -> Staging (dlt, full reload)",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 12, 19, tz="Asia/Ho_Chi_Minh"),
    schedule="0 2 * * *",
    catchup=False,
    max_active_runs=1,
    tags=["northwind", "extract-load", "dlt"],
) as dag:

    # Script tự đối soát số dòng và doanh thu; lệch thì task báo lỗi.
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

    # Chỉ chạy khi extract_load thành công.
    trigger_transform = TriggerDagRunOperator(
        task_id="trigger_transform",
        trigger_dag_id="build_dimension_and_fact_tables",
    )

    extract_load >> trigger_transform
