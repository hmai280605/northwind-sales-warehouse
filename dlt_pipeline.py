"""Extract and full-reload Northwind's eight sales tables using dlt."""
import os
from time import perf_counter

import dlt
from dlt.sources.sql_database import sql_database
from sqlalchemy import create_engine, text


def required_env(name):
    """Connection strings contain passwords, so they come only from the environment."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing environment variable {name}; see .env.example")
    return value


# docker-compose.yml builds these from .env.
SOURCE_DSN = required_env("NORTHWIND_SOURCE_DSN")
WAREHOUSE_DSN = required_env("NORTHWIND_WAREHOUSE_DSN")

TABLES = [
    "orders",
    "order_details",
    "customers",
    "products",
    "employees",
    "shippers",
    "orders_status",
    "order_details_status",
]


def reconcile():
    """Read-only verification: compare row counts and order-line amounts."""
    source_engine = create_engine(SOURCE_DSN)
    warehouse_engine = create_engine(WAREHOUSE_DSN)
    try:
        with source_engine.connect() as source, warehouse_engine.connect() as target:
            total_source = total_target = 0
            failed = []
            print("\n--- SOURCE TO STAGING RECONCILIATION ---")
            print(f"{'TABLE':25} {'SOURCE':>10} {'STAGING':>10}  RESULT")
            for table in TABLES:
                s = source.execute(text(f'SELECT COUNT(*) FROM public."{table}"')).scalar_one()
                t = target.execute(text(f'SELECT COUNT(*) FROM staging."{table}"')).scalar_one()
                total_source += s
                total_target += t
                print(f"{table:25} {s:10,d} {t:10,d}  {'PASS' if s == t else 'FAIL'}")
                if s != t:
                    failed.append(table)
            print(f"{'TOTAL':25} {total_source:10,d} {total_target:10,d}")

            # These are all order lines after discounts, excluding tax and shipping.
            amount = "ROUND(SUM(quantity * unit_price * (1 - discount))::numeric, 2)"
            s_amount = source.execute(text(f"SELECT {amount} FROM public.order_details")).scalar_one()
            t_amount = target.execute(text(f"SELECT {amount} FROM staging.order_details")).scalar_one()
            print(f"Net order-line amount: source={s_amount} | staging={t_amount}")
            if s_amount != t_amount:
                failed.append("net_order_line_amount")
            if failed:
                raise RuntimeError(f"Reconciliation failed: {', '.join(failed)}")
            print("ALL 8 SOURCE TABLES MATCH STAGING")
    finally:
        source_engine.dispose()
        warehouse_engine.dispose()


def load_raw_data():
    """Full reload: extract without business transformations, then replace."""
    start = perf_counter()
    source = sql_database(
        credentials=SOURCE_DSN,
        schema="public",
        table_names=TABLES,
        reflection_level="full_with_precision",
        chunk_size=2000,
    )
    pipeline = dlt.pipeline(
        pipeline_name="northwind_full_reload",
        destination=dlt.destinations.postgres(credentials=WAREHOUSE_DSN),
        dataset_name="staging",
    )
    info = pipeline.run(source, write_disposition="replace")
    print(info)
    info.raise_on_failed_jobs()
    reconcile()
    print(f"FULL RELOAD SUCCESS | Elapsed: {perf_counter() - start:.2f}s")


if __name__ == "__main__":
    load_raw_data()
