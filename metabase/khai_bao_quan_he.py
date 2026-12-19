"""Khai báo khoá chính, khoá ngoại của star schema trong Metabase.

Chạy:  python3 metabase/khai_bao_quan_he.py
Chỉ dùng thư viện chuẩn của Python. Chạy lại nhiều lần vẫn an toàn.
Mật khẩu chỉ gửi tới Metabase trên máy này và không được lưu lại.
"""
import getpass
import json
import os
import sys
import urllib.error
import urllib.request

URL = os.getenv("METABASE_URL", "http://127.0.0.1:13000")
DATABASE = "Northwind DWH"

PRIMARY_KEYS = {
    "dim_customer": "customer_key",
    "dim_product": "product_key",
    "dim_employee": "employee_key",
    "dim_shipper": "shipper_key",
    "dim_date": "date_key",
    "fact_sales": "sales_key",
    "fact_orders": "order_key",
}

COMMON = {
    "customer_key": "dim_customer",
    "employee_key": "dim_employee",
    "shipper_key": "dim_shipper",
    "order_date_key": "dim_date",
    "shipped_date_key": "dim_date",
    "paid_date_key": "dim_date",
}
FOREIGN_KEYS = {
    "fact_sales": {**COMMON, "product_key": "dim_product"},
    "fact_orders": COMMON,
}


def call(method, path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["X-Metabase-Session"] = token
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(URL + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            raw = response.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as error:
        if path == "/api/session":
            sys.exit("Đăng nhập không được: kiểm tra lại email và mật khẩu Metabase.")
        sys.exit(f"LỖI {error.code} ở {method} {path}: {error.read().decode()[:400]}")
    except urllib.error.URLError as error:
        sys.exit(f"Không kết nối được {URL}: {error.reason}")


def read_fields(db_id, token):
    metadata = call("GET", f"/api/database/{db_id}/metadata", token=token)
    return {
        table["name"]: {field["name"]: field for field in table["fields"]}
        for table in metadata["tables"]
        if table.get("schema") == "marts"
    }


def main():
    email = input("Email Metabase: ").strip()
    password = getpass.getpass("Mật khẩu (không hiện khi gõ): ")
    token = call("POST", "/api/session", {"username": email, "password": password})["id"]

    databases = call("GET", "/api/database", token=token)
    databases = databases["data"] if isinstance(databases, dict) else databases
    db_id = next((d["id"] for d in databases if d["name"] == DATABASE), None)
    if db_id is None:
        sys.exit(f"Không thấy '{DATABASE}'. Đang có: {[d['name'] for d in databases]}")

    tables = read_fields(db_id, token)
    missing = [t for t in PRIMARY_KEYS if t not in tables]
    if missing:
        sys.exit(f"Metabase chưa thấy các bảng: {missing}")

    for table, column in PRIMARY_KEYS.items():
        call("PUT", f"/api/field/{tables[table][column]['id']}",
             {"semantic_type": "type/PK"}, token)

    for table, columns in FOREIGN_KEYS.items():
        for column, dim in columns.items():
            target = tables[dim][PRIMARY_KEYS[dim]]["id"]
            call("PUT", f"/api/field/{tables[table][column]['id']}",
                 {"semantic_type": "type/FK", "fk_target_field_id": target}, token)

    # Đọc lại từ Metabase để chắc chắn đã lưu đúng.
    tables = read_fields(db_id, token)
    ok = total = 0
    for table, columns in FOREIGN_KEYS.items():
        for column, dim in columns.items():
            total += 1
            field = tables[table][column]
            good = (field.get("semantic_type") == "type/FK"
                    and field.get("fk_target_field_id") == tables[dim][PRIMARY_KEYS[dim]]["id"])
            ok += good
            print(f"{'OK ' if good else 'LỖI'}  {table}.{column} -> {dim}.{PRIMARY_KEYS[dim]}")
    print(f"\nHOÀN THÀNH: {ok}/{total} quan hệ")
    if ok != total:
        sys.exit(1)


if __name__ == "__main__":
    main()
