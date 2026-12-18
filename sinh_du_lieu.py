"""Northwind synthetic source data. Run from any directory: python sinh_du_lieu.py.
Uses cloned dalers/mywind SQL files. Python standard library only.
The figures are simulation assumptions, not findings about real customers.
"""
import csv
import re
import random
import calendar
from collections import defaultdict, Counter
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "mywind"
RAW = ROOT / "northwind_goc"
OUT = ROOT / "datasets"
SEED = 42
N_CUSTOMERS = 400
N_ORDERS = 8000
START, END = date(2023, 1, 1), date(2025, 12, 31)
SEGMENTS = [("Loyal", 80, 4162), ("Regular", 160, 3124),
            ("Churned", 100, 654), ("One-time", 60, 60)]
MONTH_WEIGHT = {1:.80, 11:1.35, 12:1.45}
YEAR_WEIGHT = {2023:.85, 2024:1.0, 2025:1.12}
COUNTS = dict(products=45, employees=9, suppliers=10, shippers=3,
              orders_status=4, order_details_status=6, orders_tax_status=2,
              purchase_order_status=4, inventory_transaction_types=4,
              sales_reports=5, strings=62, customers=400, privileges=5,
              employee_privileges=17, orders=8000, order_details=20010,
              invoices=7977, purchase_orders=378, purchase_order_details=1662,
              inventory_transactions=21867)
CENT = Decimal("0.01")
def money(n):
    return Decimal(n).quantize(CENT, rounding=ROUND_HALF_UP)
def timestamp(d, h=12):
    return f"{d.isoformat()} {h:02d}:00:00"
def day(s):
    return date.fromisoformat(str(s)[:10])
def bounded(d):
    return timestamp(d) if d <= END else None

def schema():
    src = (SOURCE / "northwind.sql").read_text(encoding="utf-8-sig")
    cols, pks, fks = {}, {}, []
    for table, body in re.findall(r"CREATE TABLE IF NOT EXISTS `northwind`\.`([^`]+)` \((.*?)\)\s*ENGINE", src, re.S):
        cols[table] = re.findall(r"^\s*`([^`]+)`\s+[A-Z]", body, re.M)
        pk = re.search(r"PRIMARY KEY\s*\(([^)]+)\)", body)
        pks[table] = re.findall(r"`([^`]+)`", pk.group(1))
        for col, parent, parentcol in re.findall(r"FOREIGN KEY\s*\(`([^`]+)`\)\s*REFERENCES\s+`northwind`\.`([^`]+)`\s*\(`([^`]+)`\)", body):
            fks.append((table, col, parent, parentcol))
    if set(cols) != set(COUNTS):
        raise ValueError("Unexpected MyWind schema; check mywind/northwind.sql")
    return cols, pks, fks

TOKEN = re.compile(r"\s*('(?:''|\\.|[^'])*'|NULL|[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)\s*(,|$)", re.I)
def parse_values(s):
    values, pos = [], 0
    while pos < len(s):
        m = TOKEN.match(s, pos)
        if not m:
            raise ValueError(f"Cannot parse SQL value: {s[pos:pos+100]}")
        v = m.group(1)
        if v.upper() == "NULL":
            x = None
        elif v.startswith("'"):
            x = v[1:-1].replace("''", "'")
            x = re.sub(r"\\(.)", lambda z: {"n":"\n","r":"\r","t":"\t","0":"\0"}.get(z[1], z[1]), x)
        elif re.fullmatch(r"[-+]?\d+", v):
            x = int(v)
        else:
            x = Decimal(v)
        values.append(x)
        pos = m.end()
    return values

def extract(cols, pks):
    data = {t: [] for t in cols}
    seen = {t: {} for t in cols}
    sql = (SOURCE / "northwind-data.sql").read_text(encoding="utf-8-sig")
    pattern = r"^INSERT INTO `([^`]+)` \(([^\n]+?)\) VALUES \((.*)\);\s*$"
    for m in re.finditer(pattern, sql, re.M):
        t, c, vs = m.groups()
        names = re.findall(r"`([^`]+)`", c)
        vals = parse_values(vs)
        if len(names) != len(vals):
            raise ValueError(f"{t}: column count mismatch")
        row = dict(zip(names, vals))
        key = tuple(row[k] for k in pks[t])
        if key in seen[t]:
            if row != seen[t][key]:
                raise ValueError(f"Conflicting duplicate key {t}: {key}")
            continue
        seen[t][key] = row
        data[t].append(row)
    if any(not rows for rows in data.values()):
        raise ValueError("At least one source table was not extracted")
    write_tables(RAW, cols, data)
    return data

def write_tables(folder, cols, data):
    folder.mkdir(exist_ok=True)
    for t, names in cols.items():
        with (folder / f"{t}.csv").open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=names)
            w.writeheader()
            for row in data[t]:
                w.writerow(row)

# Reference postal codes for simulated US business addresses.
LOC = {
    "Seattle":("WA","98101",206), "Boston":("MA","02108",617),
    "Los Angeles":("CA","90012",213), "New York":("NY","10001",212),
    "Minneapolis":("MN","55401",612), "Milwaukee":("WI","53202",414),
    "Boise":("ID","83702",208), "Portland":("OR","97201",503),
    "Salt Lake City":("UT","84101",801), "Chicago":("IL","60601",312),
    "Miami":("FL","33130",305), "Las Vegas":("NV","89101",702),
    "Memphis":("TN","38103",901), "Denver":("CO","80202",303),
    "Honolulu":("HI","96813",808), "San Francisco":("CA","94102",415),
}
FIRST = ["Alex","Jordan","Morgan","Taylor","Avery","Casey","Riley","Jamie","Robin","Cameron",
         "Drew","Sam","Charlie","Parker","Hayden","Quinn","Blair","Jesse","Kendall","Reese"]
LAST = ["Carter","Morgan","Reed","Brooks","Gray","Bell","Rivera","Chen","Kim","Patel",
        "Miller","Stone","Young","Hall","Nguyen","Wright","Bennett","Wells","Lee","Flores"]
TYPES = ["Market","Foods","Catering","Cafe","Wholesale","Bistro","Grocer","Restaurant"]

def generate():
    rng = random.Random(SEED)
    cols, pks, fks = schema()
    data = extract(cols, pks)
    print("Extracted",len(data),"original tables in northwind_goc/")
    for t in ["orders","order_details","invoices","purchase_orders","purchase_order_details","inventory_transactions"]:
        data[t] = []
    for p in data["products"]:
        if p["category"].lower() == "dairy products":
            p["category"] = "Dairy Products"
    for e in data["employees"]:
        if e["web_page"]:
            e["web_page"] = next((x for x in e["web_page"].split("#") if x.startswith("http")), None)
    for s in data["suppliers"]:
        s["email_address"] = f"supplier{s['id']}@example.com"
    for s in data["order_details_status"]:
        if s["id"] == 0:
            s["status_name"] = "Not Allocated"
    queries = {
        "Category":"SELECT DISTINCT category FROM products ORDER BY category;",
        "country_region":"SELECT DISTINCT country_region FROM customers ORDER BY country_region;",
        "Customer ID":"SELECT DISTINCT company FROM customers ORDER BY company;",
        "employee_id":"SELECT DISTINCT first_name || ' ' || last_name AS employee_name FROM employees ORDER BY employee_name;",
        "Product ID":"SELECT DISTINCT product_name FROM products ORDER BY product_name;",
    }
    for s in data["sales_reports"]:
        s["filter_row_source"] = queries[s["group_by"]]
    for s in data["strings"]:
        s["string_data"] = s["string_data"].replace("customers Extended","customers").replace("employees Extended","employees")
    for i, name in [(1,"Sales Orders"),(3,"Inventory Management"),(4,"Sales Reports"),(5,"Purchasing")]:
        data["privileges"].append(dict(id=i,privilege_name=name))
    assignments = {(2,2)}
    assignments.update((i,1) for i in range(1,10))
    assignments.update([(2,3),(2,4),(2,5),(5,2),(5,4),(8,4),(8,5)])
    data["employee_privileges"] = [dict(employee_id=e,privilege_id=p) for e,p in sorted(assignments)]

    people = data["customers"]
    for i in range(30,N_CUSTOMERS+1):
        people.append(dict.fromkeys(cols["customers"]) | dict(
            id=i, company=f"NW {rng.choice(TYPES)} {i:03d}", first_name=rng.choice(FIRST),
            last_name=rng.choice(LAST), job_title=rng.choice(["Owner","Purchasing Manager","Buyer"]),
            address=f"{i} Example Street", city=rng.choice(list(LOC)), country_region="USA"))
    for c in people:
        if c["city"] == "Los Angelas":
            c["city"] = "Los Angeles"
        state, zipcode, area = LOC[c["city"]]
        c.update(state_province=state, zip_postal_code=zipcode, email_address=f"customer{c['id']}@example.com",
                 business_phone=f"({area})555-01{c['id']%100:02d}", notes=None, attachments=None)
    c_by_id = {c["id"]: c for c in people}
    emp_ids = [e["id"] for e in data["employees"]]
    ship_ids = [s["id"] for s in data["shippers"]]
    products = [p for p in data["products"] if not p["discontinued"]]
    categories = sorted({p["category"] for p in products})
    p_by_id = {p["id"]:p for p in products}
    ids = sorted(c_by_id)
    rng.shuffle(ids)
    profiles, schedule = {}, []
    dates = [START+timedelta(days=i) for i in range((END-START).days+1)]
    def weight(d):
        return MONTH_WEIGHT.get(d.month, 1)*YEAR_WEIGHT[d.year]*(.36 if d.weekday()>=5 else 1)
    def sample(a,b,k):
        ds = dates[(a-START).days:(b-START).days+1]
        return rng.choices(ds,weights=[weight(d) for d in ds],k=k)
    offset=0
    for seg, size, total in SEGMENTS:
        members = ids[offset:offset+size]; offset+=size
        # Distribute counts with at least one order per customer.
        base = 8 if seg=="Loyal" else 2 if seg in ("Regular","Churned") else 1
        counts = Counter(rng.choices(members,weights=[rng.uniform(.45,1.55) for _ in members],k=total-base*size))
        for cid in members:
            n = counts[cid]+base
            profiles[cid] = dict(customer_id=cid,segment=seg,expected_orders=n,
                                 employee_id=rng.choice(emp_ids), prefs=rng.sample(categories,3))
            if seg=="Loyal":
                first=START+timedelta(days=rng.randrange(273))
                dd=[first]+sample(first, END,n-2)+sample(date(2025,10,1),END,1)
            elif seg=="Regular":
                first=START+timedelta(days=rng.randrange(0,820))
                dd=[first]+sample(first,END,n-1)
            elif seg=="Churned":
                first=START+timedelta(days=rng.randrange(0,540))
                dd=[first]+sample(first,date(2025,6,30),n-1)
            else:
                dd=sample(START,END,1)
            schedule.extend((d,cid) for d in dd)
    schedule.sort()
    assert len(schedule)==N_ORDERS
    line_counts=[1]*1200+[2]*2800+[3]*2790+[4]*1210
    rng.shuffle(line_counts)
    ranking=products.copy(); rng.shuffle(ranking)
    popularity={p["id"]:1/(i+1)**.40 for i,p in enumerate(ranking)}
    line_id=0
    for i,(d,cid) in enumerate(schedule,1):
        c=c_by_id[cid]; pr=profiles[cid]
        # Exact snapshot counts; latest orders have unfinished events.
        status=0 if i>N_ORDERS-23 else 1 if i>N_ORDERS-72 else 2 if i>N_ORDERS-148 else 3
        invoice_d=min(d+timedelta(days=rng.randint(0,2)),END) if status>=1 else None
        shipped_d=min(invoice_d+timedelta(days=rng.randint(1,5)),END) if status>=2 else None
        paid_d=min(shipped_d+timedelta(days=rng.randint(0,12)),END) if status==3 else None
        item_pool=products.copy()
        subtotal=Decimal("0")
        for _ in range(line_counts[i-1]):
            def pw(p):
                name=p["product_name"].lower(); cat=p["category"]
                seasonal=1.0
                if d.month in (11,12) and cat in ("Candy","Dried Fruit & Nuts"): seasonal*=1.8
                if d.month in (12,1,2) and cat=="Soups": seasonal*=1.6
                if d.month in (6,7,8) and ("beer" in name or "tea" in name or "chai" in name): seasonal*=1.7
                return popularity[p["id"]]*seasonal*(3.0 if cat in pr["prefs"] else .7)
            p=rng.choices(item_pool,weights=[pw(p) for p in item_pool],k=1)[0]
            item_pool.remove(p)
            qty=max(1,round(rng.triangular(2,42,10)*(1.45 if pr["segment"]=="Loyal" else .8 if pr["segment"]=="Churned" else 1)))
            prob=.12+.25*(qty>=35)+.12*(d.month==11)+.15*(pr["segment"]=="Loyal")
            disc=Decimal(str(rng.choice([.05,.10,.15,.20]))) if rng.random()<prob else Decimal(0)
            price=Decimal(p["list_price"])
            subtotal+=qty*price*(1-disc)
            line_id+=1
            data["order_details"].append(dict(id=line_id,order_id=i,product_id=p["id"],quantity=qty,
                unit_price=price,discount=disc,status_id=0 if status==0 else 2 if status==1 else 3,
                date_allocated=timestamp(d) if status else None,purchase_order_id=None,inventory_id=None))
        # Synthetic flat tax rate; exemptions and fee scale are modeling assumptions.
        rate=Decimal("0") if rng.random()<.12 else Decimal("0.07")
        tax=money(subtotal*rate); ship=money(subtotal*Decimal("0.035"))
        e=pr["employee_id"] if rng.random()<.85 else rng.choice([x for x in emp_ids if x!=pr["employee_id"]])
        row=dict(id=i,employee_id=e,customer_id=cid,order_date=timestamp(d),
            shipped_date=timestamp(shipped_d) if shipped_d else None,shipper_id=rng.choice(ship_ids),
            ship_name=c["company"],ship_address=c["address"],ship_city=c["city"],ship_state_province=c["state_province"],
            ship_zip_postal_code=c["zip_postal_code"],ship_country_region=c["country_region"],
            shipping_fee=ship,taxes=tax,payment_type=rng.choice(["Credit Card","Check","Bank Transfer"]) if paid_d else None,
            paid_date=timestamp(paid_d) if paid_d else None,notes=None,tax_rate=rate,tax_status_id=int(rate>0),status_id=status)
        data["orders"].append(row)
        if invoice_d:
            data["invoices"].append(dict(id=len(data["invoices"])+1,order_id=i,invoice_date=timestamp(invoice_d),
                due_date=bounded(invoice_d+timedelta(days=30)),tax=tax,shipping=ship,amount_due=money(subtotal+tax+ship)))

    # Build inventory demand from actual shipment/hold events, then restock monthly.
    order_by_id={o["id"]:o for o in data["orders"]}
    events=[]
    for line in data["order_details"]:
        o=order_by_id[line["order_id"]]
        if o["status_id"]==0:
            continue
        date_str=o["shipped_date"] if o["shipped_date"] else line["date_allocated"]
        typ=2 if o["shipped_date"] else 3
        events.append(dict(transaction_type=typ,transaction_created_date=date_str, transaction_modified_date=date_str,
            product_id=line["product_id"],quantity=line["quantity"],purchase_order_id=None,customer_order_id=o["id"],comments=None,
            _line=line))
    waste_count=COUNTS["inventory_transactions"]-COUNTS["purchase_order_details"]-len(events)
    assert waste_count>=0
    for _ in range(waste_count):
        d=rng.choice(dates)
        events.append(dict(transaction_type=4,transaction_created_date=timestamp(d,20),transaction_modified_date=timestamp(d,20),
            product_id=rng.choice(products)["id"],quantity=rng.randint(1,4),purchase_order_id=None,customer_order_id=None,
            comments="Simulated damaged/expired stock"))
    demand=Counter()
    for ev in events:
        demand[(ev["transaction_created_date"][:7],ev["product_id"])]+=ev["quantity"]
    sales=Counter()
    for line in data["order_details"]:
        sales[line["product_id"]]+=line["quantity"]
    for p in products:
        p["reorder_level"]=max(1,round(sales[p["id"]]/36*.25))
        p["target_level"]=max(2,round(sales[p["id"]]/36*.5))
    # One PO per supplier/month (360) plus 18 extra POs carrying 42 split receipts.
    suppliers=defaultdict(list)
    for p in products:
        suppliers[int(str(p["supplier_ids"]).split(";")[0])].append(p)
    months=[date(y,m,1) for y in (2023,2024,2025) for m in range(1,13)]
    extra={(months[i*2],1 if i%2==0 else 6): (3 if i<6 else 2) for i in range(18)}
    stock=Counter()
    def purchase(received,supplier,lines):
        po_id=len(data["purchase_orders"])+1
        subtotal=sum(Decimal(p["standard_cost"])*q for p,q in lines)
        fee=money(subtotal*Decimal(".02")); tax=money(subtotal*Decimal(".05"))
        data["purchase_orders"].append(dict(id=po_id,supplier_id=supplier,created_by=8,submitted_date=timestamp(received,5),
            creation_date=timestamp(received,4),status_id=3,expected_date=timestamp(received,7),shipping_fee=fee,taxes=tax,
            payment_date=timestamp(received,8),payment_amount=money(subtotal+fee+tax),payment_method="Bank Transfer",
            notes=None,approved_by=2,approved_date=timestamp(received,6),submitted_by=8))
        for p,q in lines:
            detail=dict(id=len(data["purchase_order_details"])+1,purchase_order_id=po_id,product_id=p["id"],
                quantity=q,unit_cost=p["standard_cost"],date_received=timestamp(received,7),posted_to_inventory=1,inventory_id=None)
            data["purchase_order_details"].append(detail)
            events.append(dict(transaction_type=1,transaction_created_date=timestamp(received,7),transaction_modified_date=timestamp(received,7),
                product_id=p["id"],quantity=q,purchase_order_id=po_id,customer_order_id=None,comments=None,_line=detail))
    for d in months:
        month=d.isoformat()[:7]
        for sid, ps in sorted(suppliers.items()):
            main, second=[],[]
            split={p["id"] for p in ps[:extra.get((d,sid),0)]}
            for p in ps:
                pid=p["id"]; need=demand[month,pid]
                q=max(2 if pid in split else 1,need+p["target_level"]-stock[pid])
                if pid in split:
                    q2=q//2; main.append((p,q-q2)); second.append((p,q2))
                else: main.append((p,q))
                stock[pid]+=q-need
            purchase(d,sid,main)
            if second: purchase(d,sid,second)
    events.sort(key=lambda x:(x["transaction_created_date"],x["transaction_type"],x["product_id"]))
    for i,ev in enumerate(events,1):
        if "_line" in ev:
            ev.pop("_line")["inventory_id"]=i
        ev["id"]=i
    data["inventory_transactions"]=events
    assert {t:len(rows) for t,rows in data.items()}==COUNTS, {t:len(rows) for t,rows in data.items()}
    write_tables(OUT,cols,data)
    with (ROOT/"dap_an_nhom_khach.csv").open("w",encoding="utf-8",newline="") as f:
        fields=["customer_id","segment","expected_orders","employee_id","preferred_categories"]
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for cid,pr in sorted(profiles.items()):
            w.writerow(dict(customer_id=cid,segment=pr["segment"],expected_orders=pr["expected_orders"],
                            employee_id=pr["employee_id"],preferred_categories=";".join(pr["prefs"])))
    print("\nGenerated datasets/ (20 CSV tables)")
    for t,n in COUNTS.items(): print(f"{t:30} {n:>7,}")
    print("\nRun: python kiem_tra.py")

if __name__=="__main__":
    generate()
