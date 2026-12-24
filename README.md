# Northwind Data Platform

Sales Performance and Customer Analytics Data Warehouse for Northwind Traders

```
Backend (PostgreSQL) --dlt--> Staging --dbt--> DWH (star schema) --> Metabase
                       \________ Airflow điều phối ________/
```

## Yêu cầu

- Docker Desktop đang chạy, nên cấp từ 6 GB RAM (Settings > Resources)
- Git

Không cần cài Python, dlt hay dbt: tất cả đã có trong Docker.

## Chạy lần đầu

```bash
git clone https://github.com/hmai280605/northwind-sales-warehouse.git
cd northwind-sales-warehouse
# Chép file .env của nhóm vào thư mục này trước (xem mục bên dưới)
docker compose up -d --build
```

Mật khẩu nằm trong file `.env`, không có trên Git. Xin file này từ thành viên trong nhóm,
hoặc tự tạo: `cp .env.example .env` rồi điền giá trị.

Lần đầu phải tải và build image nên sẽ lâu. Các bước tạo database, nạp dữ liệu nguồn và
tạo tài khoản Airflow đều tự động. Kiểm tra trạng thái:

```bash
docker compose ps -a
```

Đúng khi các service đều `Up`, riêng `airflow-init` là `Exited (0)` vì chỉ chạy một lần.

## Chạy pipeline

1. Mở http://localhost:18090, đăng nhập `admin`, mật khẩu là `AIRFLOW_ADMIN_PASSWORD` trong `.env`.
2. Bấm nút chạy ở DAG `load_raw_data`. DAG `build_dimension_and_fact_tables` sẽ tự chạy tiếp.
3. Khi cả hai DAG đều xanh, kiểm tra số liệu:

```bash
docker compose exec dwh-db psql -U warehouse -d warehouse -c "SELECT (SELECT COUNT(*) FROM marts.fact_sales) AS sales_rows, COUNT(*) AS orders, ROUND(SUM(net_sales),2) AS net_sales, ROUND(SUM(order_total),2) AS order_total FROM marts.fact_orders;"
```

Kết quả đúng: `20010 | 8000 | 6967074.11 | 7642249.03`

Sau đó pipeline tự chạy lúc 2:00 sáng mỗi ngày nếu máy và Docker đang bật.

## Địa chỉ và tài khoản

Mật khẩu xem trong file `.env`, theo tên biến ở cột cuối.

| Thành phần | Địa chỉ | Database | Tài khoản | Biến mật khẩu |
|---|---|---|---|---|
| Airflow | http://localhost:18090 | | admin | `AIRFLOW_ADMIN_PASSWORD` |
| Metabase | http://localhost:13000 | | tự tạo ở lần mở đầu tiên | |
| Backend | localhost:55433 | northwind | northwind | `SOURCE_DB_PASSWORD` |
| Data Warehouse | localhost:55434 | warehouse | warehouse | `DWH_DB_PASSWORD` |

### Kết nối Metabase với DWH

Chọn PostgreSQL và điền: host `dwh-db`, port `5432`, database `warehouse`,
username `metabase_reader`, password là `METABASE_READER_PASSWORD` trong `.env`. Tài khoản này chỉ đọc được schema `marts`.

## Tạo dashboard Metabase

1. Chạy pipeline xong, cả hai DAG đều xanh, rồi mới làm phần này.
2. Mở http://localhost:13000, tạo tài khoản và kết nối DWH như hướng dẫn ở trên.
   Tên hiển thị của database phải là `Northwind DWH`.
3. Chạy lần lượt ba lệnh, nhập email và mật khẩu Metabase khi được hỏi:

```bash
docker compose cp metabase airflow-scheduler:/tmp/metabase
docker compose exec -e METABASE_URL=http://metabase:3000 airflow-scheduler python /tmp/metabase/khai_bao_quan_he.py
docker compose exec -e METABASE_URL=http://metabase:3000 airflow-scheduler python /tmp/metabase/tao_dashboard.py
```

4. Trong Metabase, mở bộ sưu tập `Northwind Sales Performance` để xem dashboard.

## Cách dùng dashboard

Dashboard `Northwind Sales Performance` có 3 tab:

| Tab | Nội dung | Câu hỏi |
|---|---|---|
| Sales Overview | Doanh thu, lợi nhuận, số đơn, xu hướng theo tháng, giảm giá, doanh thu theo bang | BQ1 - BQ3 |
| Product and Customer | Danh mục, top sản phẩm, nhóm khách hàng, khách mua lại | BQ4 - BQ6 |
| Operations | Kết quả theo nhân viên, đơn vị vận chuyển, trạng thái đơn | BQ7, BQ8 |

Bộ lọc dùng chung: Order Date, Category, State, Employee. Category không áp dụng cho các
biểu đồ lấy từ `fact_orders`, vì một đơn có thể gồm nhiều danh mục.

Khi không lọc, số liệu đúng là 8.000 đơn và net sales 6.967.074,11.

## Kiểm thử và cảnh báo

- 153 data test và 3 unit test, chạy sau từng tầng. Tầng nào có test lỗi thì pipeline dừng tại đó.
- Pipeline lỗi thì gửi email cho nhóm, nếu đã điền các biến `ALERT_EMAIL_*` trong `.env`.
- Mỗi Pull Request được GitHub Actions chạy lại toàn bộ test.

Chi tiết và danh sách test case: [docs/kiem_thu.md](docs/kiem_thu.md).

## Cấu trúc thư mục

| Đường dẫn | Nội dung |
|---|---|
| `docker-compose.yml` | Toàn bộ service |
| `datasets/`, `nap_postgres.sql` | Dữ liệu nguồn và script nạp vào backend |
| `sinh_du_lieu.py`, `kiem_tra.py` | Sinh và kiểm tra dữ liệu (seed cố định) |
| `mywind/`, `northwind_goc/` | Northwind gốc |
| `dlt_pipeline.py` | Extract-Load 8 bảng vào Staging |
| `init_warehouse.sql` | Tạo schema và tài khoản chỉ đọc |
| `northwind_dbt/` | Model làm sạch, 5 dimension, 2 bảng lịch sử (SCD Type 2), 2 fact, snapshot, test |
| `airflow/` | Image Airflow và 2 DAG |
| `metabase/` | Script khai báo quan hệ và tạo dashboard |
| `docs/` | Tài liệu kiểm thử |
| `scripts/` | Script cập nhật máy chủ sau khi merge |
| `.github/workflows/` | CI chạy dbt test |

## Lệnh thường dùng

```bash
docker compose stop                          # tạm dừng, giữ dữ liệu
docker compose up -d                         # chạy lại
docker compose logs --tail 50 TEN_SERVICE    # xem log
docker compose exec airflow-scheduler bash -c "cd /opt/airflow/project/northwind_dbt && dbt test --profiles-dir /opt/airflow/project"
docker compose down -v                       # XOÁ toàn bộ dữ liệu, kể cả dashboard Metabase
```

Trên Linux, nếu Airflow báo không có quyền ghi file, chạy
`echo "AIRFLOW_UID=$(id -u)" >> .env` rồi `docker compose up -d`.

## Làm việc nhóm

Không push thẳng vào `main`. Mỗi lần sửa:

1. `git switch main`, `git pull`, rồi tạo nhánh mới: `git switch -c ten-viec`.
2. Sửa, commit, push nhánh và tạo Pull Request.
3. Chờ CI xanh, một bạn khác review rồi merge.
4. Trên máy đang chạy Docker cho cả nhóm: `git switch main`, rồi `bash scripts/cap_nhat_server.sh`.
