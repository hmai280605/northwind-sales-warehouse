# northwind_dbt

Staging → `cleaning` (view) → `marts` (5 dimension, 2 fact), kèm `snapshots` lưu lịch sử khách hàng và sản phẩm.

Chạy trong container Airflow:

```bash
docker compose exec airflow-scheduler bash -c "cd /opt/airflow/project/northwind_dbt && dbt build --profiles-dir /opt/airflow/project"
```

Danh sách test và cách đọc kết quả: `docs/kiem_thu.md` ở thư mục gốc.
