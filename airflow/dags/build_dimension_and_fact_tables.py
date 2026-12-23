"""DAG 2: dbt biến đổi Staging thành star schema, kiểm tra dữ liệu sau từng tầng.

Tầng nào có test lỗi thì dừng tại đó, các tầng sau không được dựng lại.
"""
from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.operators.bash import BashOperator

from canh_bao import bao_loi

PROJECT_DIR = "/opt/airflow/project"
DBT_DIR = f"{PROJECT_DIR}/northwind_dbt"

default_args = {
    "owner": "northwind",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
    "on_failure_callback": bao_loi,
}


def dbt_task(task_id, command, **kwargs):
    return BashOperator(
        task_id=task_id,
        bash_command=f"cd {DBT_DIR} && dbt {command} --profiles-dir {PROJECT_DIR}",
        **kwargs,
    )


def dbt_test_task(task_id, selector):
    """Chỉ chạy test mà mọi bảng liên quan đều nằm trong tầng đang xét.

    Không retry: dữ liệu sai thì chạy lại vẫn sai, cần người xem log.
    """
    return dbt_task(
        task_id,
        f"test --select {selector} --indirect-selection cautious",
        retries=0,
    )


with DAG(
    dag_id="build_dimension_and_fact_tables",
    description="Transform: Staging -> DWH star schema (dbt), test sau từng tầng",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 12, 19, tz="Asia/Ho_Chi_Minh"),
    schedule=None,  # không có lịch riêng, do DAG load_raw_data kích hoạt
    catchup=False,
    max_active_runs=1,
    tags=["northwind", "transform", "dbt"],
) as dag:

    # Dừng lại nếu dữ liệu trong Staging quá cũ.
    dbt_source_freshness = dbt_task("dbt_source_freshness", "source freshness")
    test_staging = dbt_test_task("test_staging", "source:northwind")

    dbt_cleaning = dbt_task("dbt_cleaning", "run --select path:models/cleaning")
    test_cleaning = dbt_test_task("test_cleaning", "path:models/cleaning")

    # Lưu phiên bản cũ của khách hàng và sản phẩm khi có thay đổi.
    dbt_snapshot = dbt_task("dbt_snapshot", "snapshot")

    dbt_dimensions = dbt_task("dbt_dimensions", "run --select path:models/marts/dimensions")
    test_dimensions = dbt_test_task("test_dimensions", "path:models/marts/dimensions")

    dbt_fact_sales = dbt_task("dbt_fact_sales", "run --select fact_sales")

    # fact_orders cộng doanh thu từ fact_sales nên phải chạy sau.
    dbt_fact_orders = dbt_task("dbt_fact_orders", "run --select fact_orders")

    # Toàn bộ test: khóa ngoại của fact, ground truth doanh thu và unit test.
    dbt_test = dbt_task("dbt_test", "test", retries=0)

    (
        dbt_source_freshness
        >> test_staging
        >> dbt_cleaning
        >> test_cleaning
        >> dbt_snapshot
        >> dbt_dimensions
        >> test_dimensions
        >> dbt_fact_sales
        >> dbt_fact_orders
        >> dbt_test
    )
