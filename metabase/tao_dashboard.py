"""Tạo dashboard "Northwind Sales Performance" gồm 3 tab, trả lời BQ1 - BQ8.

Chạy:  python3 metabase/tao_dashboard.py
Cần chạy khai_bao_quan_he.py trước. Chỉ dùng thư viện chuẩn của Python.
Chạy lại: script hỏi trước khi chuyển bản cũ vào Thùng rác của Metabase.
"""
import getpass
import sys

from khai_bao_quan_he import DATABASE, URL, call, read_fields

COLLECTION = "Northwind Sales Performance"
BLUE, GREEN = "#509EE3", "#88BF4D"
USD = {"number_style": "currency", "currency": "USD", "currency_style": "symbol", "decimals": 0}
USD2 = {**USD, "decimals": 2}
PERCENT = {"number_style": "percent", "decimals": 1}
DAYS = {"decimals": 2, "suffix": " days"}

# Bộ lọc dùng chung: mã, tên, kiểu, cột trong dimension, khoá ngoại ở bảng fact.
FILTERS = {
    "date": ("f0000001", "Order Date", "date/all-options", "dim_date.full_date", "order_date_key"),
    "category": ("f0000002", "Category", "string/=", "dim_product.category", "product_key"),
    "state": ("f0000003", "State", "string/=", "dim_customer.state_province", "customer_key"),
    "employee": ("f0000004", "Employee", "string/=", "dim_employee.employee_name", "employee_key"),
}

SQL_TOP = """WITH customer_sales AS (
    SELECT marts.fact_sales.customer_key, SUM(marts.fact_sales.net_sales) AS revenue
    FROM marts.fact_sales
    JOIN marts.dim_date ON marts.fact_sales.order_date_key = marts.dim_date.date_key
    JOIN marts.dim_product ON marts.fact_sales.product_key = marts.dim_product.product_key
    JOIN marts.dim_customer ON marts.fact_sales.customer_key = marts.dim_customer.customer_key
    JOIN marts.dim_employee ON marts.fact_sales.employee_key = marts.dim_employee.employee_key
    WHERE 1 = 1
      [[AND {{date}}]] [[AND {{category}}]] [[AND {{state}}]] [[AND {{employee}}]]
    GROUP BY marts.fact_sales.customer_key
),
ranked AS (
    SELECT revenue, NTILE(5) OVER (ORDER BY revenue DESC) AS group_no
    FROM customer_sales
)
SELECT
    CASE group_no WHEN 1 THEN 'Top 20%' WHEN 2 THEN '21-40%' WHEN 3 THEN '41-60%'
                  WHEN 4 THEN '61-80%' ELSE 'Bottom 20%' END AS customer_group,
    SUM(revenue) / SUM(SUM(revenue)) OVER () AS revenue_share
FROM ranked
GROUP BY group_no
ORDER BY group_no"""

SQL_REPEAT = """WITH customer_orders AS (
    SELECT marts.fact_orders.customer_key, COUNT(*) AS order_count
    FROM marts.fact_orders
    JOIN marts.dim_date ON marts.fact_orders.order_date_key = marts.dim_date.date_key
    JOIN marts.dim_customer ON marts.fact_orders.customer_key = marts.dim_customer.customer_key
    JOIN marts.dim_employee ON marts.fact_orders.employee_key = marts.dim_employee.employee_key
    WHERE 1 = 1
      [[AND {{date}}]] [[AND {{state}}]] [[AND {{employee}}]]
    GROUP BY marts.fact_orders.customer_key
)
SELECT
    CASE WHEN order_count > 1 THEN 'Repeat (2+ orders)' ELSE 'One-time (1 order)' END AS customer_type,
    COUNT(*) AS customers
FROM customer_orders
GROUP BY 1
ORDER BY 2 DESC"""


class Builder:
    def __init__(self, db_id, table_ids, fields):
        self.db, self.table_ids, self.fields = db_id, table_ids, fields

    def col(self, table, name):
        """Cột nằm ngay trong bảng fact."""
        return ["field", self.fields[table][name]["id"], None]

    def dim(self, table, target, key, **options):
        """Cột của dimension, đi qua khoá ngoại của bảng fact."""
        dim_table, name = target.split(".")
        return ["field", self.fields[dim_table][name]["id"],
                {"source-field": self.fields[table][key]["id"], **options}]

    def query(self, table, aggregations, breakout=None, order=None, limit=None):
        q = {"source-table": self.table_ids[table],
             "aggregation": [["aggregation-options", expr, {"name": name, "display-name": label}]
                             for name, label, expr in aggregations]}
        if breakout:
            q["breakout"] = [breakout]
        if order:
            q["order-by"] = order
        if limit:
            q["limit"] = limit
        return {"database": self.db, "type": "query", "query": q}

    def native(self, sql, filters):
        tags = {}
        for number, key in enumerate(filters, 1):
            _, label, kind, target, _ = FILTERS[key]
            dim_table, name = target.split(".")
            tags[key] = {"id": f"a0000000-0000-4000-8000-00000000000{number}", "name": key,
                         "display-name": label, "type": "dimension",
                         "dimension": ["field", self.fields[dim_table][name]["id"], None],
                         "widget-type": kind}
        return {"database": self.db, "type": "native",
                "native": {"query": sql, "template-tags": tags}}

    def mappings(self, table, card_id, native, filters):
        result = []
        for key in filters:
            param_id, _, _, target, fk = FILTERS[key]
            where = (["dimension", ["template-tag", key]] if native
                     else ["dimension", self.dim(table, target, fk), {"stage-number": 0}])
            result.append({"parameter_id": param_id, "card_id": card_id, "target": where})
        return result


def chart(dimension, metrics, formats, colors=None, labels=True):
    """Thiết lập hiển thị cho biểu đồ."""
    colors = colors or [BLUE]
    return {"graph.dimensions": [dimension], "graph.metrics": metrics,
            "graph.show_values": labels, "graph.x_axis.labels_enabled": False,
            "graph.y_axis.labels_enabled": False,
            "series_settings": {m: {"color": c} for m, c in zip(metrics, colors)},
            "column_settings": formats}


def fmt(name, style):
    return {f'["name","{name}"]': style}


def define_cards(b):
    """Mỗi dòng: tab, tên, kiểu, bảng, truy vấn, hiển thị, vị trí (cột, hàng, rộng, cao), bộ lọc."""
    s, o = "fact_sales", "fact_orders"
    revenue = ("revenue", "Revenue", ["sum", b.col(s, "net_sales")])
    profit = ("gross_profit", "Gross Profit", ["sum", b.col(s, "gross_profit")])
    margin = ("gross_margin", "Gross Margin",
              ["/", ["sum", b.col(s, "gross_profit")], ["sum", b.col(s, "net_sales")]])
    orders = ("orders", "Orders", ["distinct", b.col(s, "order_id")])
    o_revenue = ("revenue", "Revenue", ["sum", b.col(o, "net_sales")])
    o_aov = ("avg_order_value", "Average Order Value", ["avg", b.col(o, "net_sales")])
    days = ("avg_days", "Average Days to Ship", ["avg", b.col(o, "days_to_ship")])
    fee = ("avg_fee", "Average Shipping Fee", ["avg", b.col(o, "shipping_fee")])
    count = ("orders", "Orders", ["count"])
    desc = [["desc", ["aggregation", 0]]]
    by_month = b.dim(s, "dim_date.full_date", "order_date_key", **{"temporal-unit": "month"})
    season = b.dim(s, "dim_date.full_date", "order_date_key", **{"temporal-unit": "month-of-year"})
    every = ["date", "category", "state", "employee"]
    no_cat = ["date", "state", "employee"]

    def employee():
        return b.dim(o, "dim_employee.employee_name", "employee_key")

    def shipper():
        return b.dim(o, "dim_shipper.company", "shipper_key")

    return [
        # ---- Tab 1: Sales Overview ----
        (0, "Total Revenue", "scalar", s, b.query(s, [revenue]),
         {"column_settings": fmt("revenue", USD)}, (0, 0, 6, 3), every),
        (0, "Gross Profit", "scalar", s, b.query(s, [profit]),
         {"column_settings": fmt("gross_profit", USD)}, (6, 0, 6, 3), every),
        (0, "Gross Margin", "scalar", s, b.query(s, [margin]),
         {"column_settings": fmt("gross_margin", PERCENT)}, (12, 0, 6, 3), every),
        (0, "Total Orders", "scalar", s, b.query(s, [orders]), {}, (18, 0, 6, 3), every),
        (0, "BQ1. Revenue and gross profit by month", "line", s, b.query(s, [revenue, profit], by_month),
         chart("full_date", ["revenue", "gross_profit"],
               {**fmt("revenue", USD), **fmt("gross_profit", USD)}, [BLUE, GREEN], False),
         (0, 3, 24, 7), every),
        (0, "BQ1. Seasonality: revenue by calendar month, all years", "bar", s, b.query(s, [revenue], season),
         chart("full_date", ["revenue"], fmt("revenue", USD)), (0, 10, 24, 6), every),
        (0, "BQ2. Gross margin by discount rate", "bar", s,
         b.query(s, [margin], b.col(s, "discount_rate")),
         {**chart("discount_rate", ["gross_margin"],
                  {**fmt("gross_margin", PERCENT), **fmt("discount_rate", {"number_style": "percent"})},
                  [GREEN]), "graph.x_axis.scale": "ordinal"}, (0, 16, 12, 8), every),
        (0, "BQ3. Revenue by customer state", "row", s,
         b.query(s, [revenue], b.dim(s, "dim_customer.state_province", "customer_key"), desc),
         chart("state_province", ["revenue"], fmt("revenue", USD)), (12, 16, 12, 8), every),

        # ---- Tab 2: Product and Customer ----
        (1, "BQ4. Revenue by category (click a bar to filter)", "row", s,
         b.query(s, [revenue], b.dim(s, "dim_product.category", "product_key"), desc),
         chart("category", ["revenue"], fmt("revenue", USD)), (0, 0, 12, 10), every),
        (1, "BQ4. Top 10 products", "table", s,
         b.query(s, [revenue, profit, margin], b.dim(s, "dim_product.product_name", "product_key"), desc, 10),
         {"column_settings": {**fmt("revenue", USD), **fmt("gross_profit", USD),
                              **fmt("gross_margin", PERCENT)}}, (12, 0, 12, 10), every),
        (1, "BQ5. Share of revenue by customer group", "bar", None, b.native(SQL_TOP, every),
         {**chart("customer_group", ["revenue_share"], fmt("revenue_share", PERCENT)),
          "graph.x_axis.scale": "ordinal"}, (0, 10, 12, 7), every),
        (1, "BQ6. Repeat versus one-time customers", "pie", None, b.native(SQL_REPEAT, no_cat),
         {"pie.dimension": "customer_type", "pie.metric": "customers",
          "pie.percent_visibility": "inside", "pie.show_total": True}, (12, 10, 12, 7), no_cat),
        (1, "BQ5. Top 10 customers", "table", s,
         b.query(s, [revenue, orders, profit], b.dim(s, "dim_customer.company", "customer_key"), desc, 10),
         {"column_settings": {**fmt("revenue", USD), **fmt("gross_profit", USD)}}, (0, 17, 24, 7), every),

        # ---- Tab 3: Operations ----
        (2, "Average Order Value", "scalar", o, b.query(o, [o_aov]),
         {"column_settings": fmt("avg_order_value", USD2)}, (0, 0, 8, 3), no_cat),
        (2, "Average Days to Ship", "scalar", o, b.query(o, [days]),
         {"column_settings": fmt("avg_days", DAYS)}, (8, 0, 8, 3), no_cat),
        (2, "Average Shipping Fee", "scalar", o, b.query(o, [fee]),
         {"column_settings": fmt("avg_fee", USD2)}, (16, 0, 8, 3), no_cat),
        (2, "BQ7. Revenue by employee", "row", o, b.query(o, [o_revenue], employee(), desc),
         chart("employee_name", ["revenue"], fmt("revenue", USD)), (0, 3, 12, 8), no_cat),
        (2, "BQ7. Average order value by employee", "row", o, b.query(o, [o_aov], employee(), desc),
         chart("employee_name", ["avg_order_value"], fmt("avg_order_value", USD), [GREEN]),
         (12, 3, 12, 8), no_cat),
        (2, "BQ8. Average days to ship by shipper", "bar", o, b.query(o, [days], shipper()),
         chart("company", ["avg_days"], fmt("avg_days", {"decimals": 2})), (0, 11, 8, 7), no_cat),
        (2, "BQ8. Average shipping fee by shipper", "bar", o, b.query(o, [fee], shipper()),
         chart("company", ["avg_fee"], fmt("avg_fee", USD2), [GREEN]), (8, 11, 8, 7), no_cat),
        (2, "Orders by status", "row", o, b.query(o, [count], b.col(o, "order_status"), desc),
         chart("order_status", ["orders"], {}), (16, 11, 8, 7), no_cat),
    ]


def main():
    email = input("Email Metabase: ").strip()
    password = getpass.getpass("Mật khẩu (không hiện khi gõ): ")
    token = call("POST", "/api/session", {"username": email, "password": password})["id"]

    databases = call("GET", "/api/database", token=token)
    databases = databases["data"] if isinstance(databases, dict) else databases
    db_id = next((d["id"] for d in databases if d["name"] == DATABASE), None)
    if db_id is None:
        sys.exit(f"Không thấy database '{DATABASE}' trong Metabase.")
    fields = read_fields(db_id, token)
    metadata = call("GET", f"/api/database/{db_id}/metadata", token=token)
    table_ids = {t["name"]: t["id"] for t in metadata["tables"] if t.get("schema") == "marts"}
    if fields["fact_sales"]["product_key"].get("semantic_type") != "type/FK":
        sys.exit("Chưa khai báo quan hệ. Hãy chạy metabase/khai_bao_quan_he.py trước.")

    old = [c for c in call("GET", "/api/collection", token=token)
           if c.get("name") == COLLECTION and not c.get("archived")]
    if old:
        answer = input(f"Đã có bộ sưu tập '{COLLECTION}'. Chuyển bản cũ vào Thùng rác và tạo lại? (y/n): ")
        if answer.strip().lower() != "y":
            sys.exit("Đã dừng, không thay đổi gì.")
        for c in old:
            call("PUT", f"/api/collection/{c['id']}", {"archived": True}, token)

    collection = call("POST", "/api/collection", {"name": COLLECTION}, token)["id"]
    b = Builder(db_id, table_ids, fields)
    dashcards, results, failed = [], {}, []
    for index, (tab, name, display, table, query, settings, box, filters) in enumerate(define_cards(b), 1):
        card = call("POST", "/api/card",
                    {"name": name, "display": display, "dataset_query": query,
                     "visualization_settings": settings, "collection_id": collection}, token)
        answer = call("POST", f"/api/card/{card['id']}/query", {}, token)
        rows = (answer.get("data") or {}).get("rows") or []
        good = answer.get("status") == "completed" and bool(rows)
        results[name] = rows
        print(f"{'OK ' if good else 'LỖI'}  {name}  ({len(rows)} dòng)")
        if not good:
            failed.append(name)
            print("     ", str(answer.get("error"))[:400])
        card_settings = {}
        if "click a bar" in name:
            pid = FILTERS["category"][0]
            card_settings["click_behavior"] = {"type": "crossfilter", "parameterMapping": {
                pid: {"id": pid, "source": {"type": "column", "id": "category", "name": "Category"},
                      "target": {"type": "parameter", "id": pid}}}}
        col, row, width, height = box
        dashcards.append({"id": -index, "card_id": card["id"], "dashboard_tab_id": -(tab + 1),
                          "col": col, "row": row, "size_x": width, "size_y": height,
                          "parameter_mappings": b.mappings(table, card["id"], table is None, filters),
                          "visualization_settings": card_settings})

    parameters = [{"id": pid, "name": label, "slug": key, "type": kind,
                   "sectionId": "date" if kind.startswith("date") else "string"}
                  for key, (pid, label, kind, _, _) in FILTERS.items()]
    tabs = [{"id": -1, "name": "Sales Overview"}, {"id": -2, "name": "Product and Customer"},
            {"id": -3, "name": "Operations"}]
    dashboard = call("POST", "/api/dashboard", {"name": COLLECTION, "collection_id": collection}, token)["id"]
    call("PUT", f"/api/dashboard/{dashboard}",
         {"parameters": parameters, "tabs": tabs, "dashcards": dashcards}, token)

    saved = call("GET", f"/api/dashboard/{dashboard}", token=token)
    print(f"\nĐã lưu: {len(saved.get('tabs') or [])}/3 tab, "
          f"{len(saved.get('dashcards') or [])}/{len(dashcards)} biểu đồ, "
          f"{len(saved.get('parameters') or [])}/4 bộ lọc")

    def number(name):
        rows = results.get(name)
        return float(rows[0][-1]) if rows else float("nan")
    print("\nĐối chiếu với DWH:")
    for name, expected in (("Total Revenue", 6967074.11), ("Total Orders", 8000)):
        match = abs(number(name) - expected) < 0.01
        print(f"{'ĐÚNG' if match else 'SAI '}  {name}: {number(name):,.2f} (chuẩn {expected:,.2f})")
        if not match:
            failed.append(name)

    print(f"\nMở dashboard: {URL}/dashboard/{dashboard}")
    print("HOÀN THÀNH" if not failed else f"CÓ LỖI Ở: {failed}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
