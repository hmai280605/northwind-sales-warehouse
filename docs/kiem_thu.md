# Kiểm thử Data Warehouse

## Các loại test

| Loại | Câu hỏi | Cách làm trong dự án |
|---|---|---|
| Generic data test | Dữ liệu có đúng ràng buộc không? | `unique`, `not_null`, `relationships`, `accepted_values`, `in_range` trong các file `.yml` |
| Ground truth | Tổng doanh thu có khớp nguồn không? | Các file `tests/assert_*.sql` |
| Black box (unit test) | Input cho trước có ra đúng output không? | `models/marts/unit_tests.yml` |
| White box | Logic SQL bên trong có đúng không? | Đọc và review SQL khi duyệt Pull Request |

Tổng cộng 153 data test và 3 unit test.

## Test chạy lúc nào

DAG `build_dimension_and_fact_tables`:

```
source_freshness → test_staging → cleaning → test_cleaning → snapshot
→ dimensions → test_dimensions → fact_sales → fact_orders → dbt_test (toàn bộ)
```

Tầng nào có test lỗi thì DAG dừng tại đó và gửi email cảnh báo (nếu đã đặt các biến `ALERT_EMAIL_*` trong `.env`). Mỗi Pull Request cũng chạy lại toàn bộ trên GitHub Actions.

## Test case

| Mã | Yêu cầu | Input | Kết quả mong đợi | Test |
|---|---|---|---|---|
| TC01 | Khóa chính không trùng, không rỗng | Mọi bảng | 0 dòng lỗi | `unique`, `not_null` |
| TC02 | Khóa ngoại trỏ tới bản ghi có thật | orders, order_details, 2 fact | 0 dòng lỗi | `relationships` |
| TC03 | Trạng thái, hình thức thanh toán đúng danh mục | Giá trị lạ, ví dụ `Bitcoin` | Báo lỗi | `accepted_values` |
| TC04 | Số lượng > 0; giá, phí ≥ 0; giảm giá từ 0 đến 1 | discount = 1.5 | Báo lỗi | `in_range` |
| TC05 | Tính doanh thu, lợi nhuận | 10 × 20, giảm 10%, giá vốn 12 | net 180, lợi nhuận 60 | `ut_fact_sales_amounts` |
| TC06 | Sản phẩm không tồn tại | product_id = 999 | product_key = -1, không mất dòng | `ut_fact_sales_amounts` |
| TC07 | Phí ship, thuế chỉ cộng một lần mỗi đơn | Đơn 2 dòng 180 + 20, ship 15, thuế 5 | order_total = 220 | `ut_fact_orders_totals` |
| TC08 | Đơn chưa giao, chưa thanh toán | shipped_date, paid_date rỗng | days_to_ship, days_to_pay là NULL | `ut_fact_orders_totals` |
| TC09 | Đổi cờ ngừng bán | discontinued = 0 và 1 | false và true | `ut_products_discontinued_to_boolean` |
| TC10 | Doanh thu theo bang, nhân viên, danh mục khớp nguồn | Toàn bộ dữ liệu | Không lệch | `assert_revenue_ground_truth` |
| TC11 | Tổng fact khớp Staging | Toàn bộ dữ liệu | Không lệch | `assert_fact_*_reconciles` |
| TC12 | Ngày giao, thanh toán nằm trong lịch | Đơn 2025 giao tháng 1/2026 | Key ngày khác -1 | `assert_date_keys_match` |
| TC13 | Dòng fact rơi vào Unknown | Khách không có trong danh mục | Cảnh báo, không dừng pipeline | `assert_no_unknown_keys` |
| TC14 | Các phiên bản lịch sử không chồng thời gian | Sản phẩm đổi giá bán | 2 dòng: bản cũ đã đóng, bản mới đang hiệu lực | `assert_history_no_overlap` |

## Lệnh thường dùng

Chạy trong `/opt/airflow/project/northwind_dbt` của container `airflow-scheduler`, thêm `--profiles-dir /opt/airflow/project`:

```bash
dbt test                              # toàn bộ
dbt test --select test_type:unit      # chỉ black box
dbt test --select fact_sales          # test liên quan một bảng
```

## Phiên bản dữ liệu

`snapshots.snap_customers` và `snapshots.snap_products` giữ mọi phiên bản kể từ lần chạy đầu tiên.
Dòng hiện hành có `dbt_valid_to` là NULL.

`marts.dim_customer_history` và `marts.dim_product_history` là dimension SCD Type 2 dựng từ snapshot:
mỗi phiên bản một dòng, có `valid_from`, `valid_to`, `is_current`. Dùng để tra lịch sử.

## Giới hạn hiện tại

- Hai bảng fact nối với dimension SCD Type 1 (giá trị mới nhất). Lịch sử chỉ có từ ngày chạy snapshot đầu tiên
  (12/2026), còn đơn hàng thuộc 2023-2025, nên chưa thể nối fact với phiên bản tại thời điểm đặt hàng.
  Khi có đủ lịch sử, phải nối theo ID gốc và khoảng ngày hiệu lực; nếu chỉ nối theo ID gốc, doanh thu sẽ bị cộng lặp.
- Surrogate key sinh bằng `ROW_NUMBER()` nên có thể đổi giữa các lần dựng lại. Fact được dựng lại cùng dimension
  nên số liệu không sai, nhưng không nên lưu key này ở hệ thống khác.

## Đưa code lên máy chủ

Sau khi Pull Request đã merge, chạy trên máy chủ:

```bash
bash scripts/cap_nhat_server.sh
```
