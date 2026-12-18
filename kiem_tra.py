"""Independent CSV checks for generated Northwind data. Run after sinh_du_lieu.py."""
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import csv
from sinh_du_lieu import ROOT, OUT, START, END, COUNTS, LOC, SEGMENTS, schema, day, money

def check():
    cols, pks, fks = schema()
    files = {p.stem for p in OUT.glob("*.csv")}
    assert files == set(COUNTS), f"Unexpected or missing CSV: {files ^ set(COUNTS)}"
    data = {}
    for t,names in cols.items():
        with (OUT/f"{t}.csv").open(encoding="utf-8",newline="") as f:
            r=csv.DictReader(f)
            assert r.fieldnames==names, f"{t}: wrong columns"
            data[t]=list(r)
        assert len(data[t])==COUNTS[t], f"{t}: wrong row count"
        keys=[tuple(row[k] for k in pks[t]) for row in data[t]]
        assert all(all(k!="" for k in key) for key in keys), f"{t}: missing PK"
        assert len(set(keys))==len(keys), f"{t}: duplicate PK"
    print("PASS: 20 tables, columns, row counts, primary keys")
    extra=[("order_details","purchase_order_id","purchase_orders","id"),
           ("order_details","inventory_id","inventory_transactions","id"),
           ("purchase_orders","approved_by","employees","id"),
           ("purchase_orders","submitted_by","employees","id")]
    for t,c,parent,pc in fks+extra:
        allowed={r[pc] for r in data[parent]}
        assert all(not r[c] or r[c] in allowed for r in data[t]), f"FK violation: {t}.{c}"
    print(f"PASS: {len(fks)} original schema foreign keys + {len(extra)} additional relationships")
    index=lambda table:{r["id"]:r for r in data[table]}
    orders=index("orders"); products=index("products"); customers=index("customers")
    inventory=index("inventory_transactions"); purchases=index("purchase_orders")
    invoices={r["order_id"]:r for r in data["invoices"]}
    assert len(invoices)==len(data["invoices"])
    groups=defaultdict(list)
    revenue=Counter(); bycustomer=Counter(); status=Counter()
    for l in data["order_details"]:
        q=Decimal(l["quantity"]); price=Decimal(l["unit_price"]); disc=Decimal(l["discount"])
        assert l["order_id"] in orders and l["product_id"] in products
        assert q>0 and q==int(q), f"Invalid quantity {l['id']}"
        assert Decimal(0)<=disc<=Decimal(".20")
        assert price==Decimal(products[l["product_id"]]["list_price"])
        assert not l["purchase_order_id"]
        o=orders[l["order_id"]]
        groups[o["id"]].append(l)
        v=q*price*(1-disc)
        revenue[o["order_date"][:4]]+=v
        bycustomer[o["customer_id"]]+=v
        if o["status_id"]=="0":
            assert not l["inventory_id"] and not l["date_allocated"] and l["status_id"]=="0"
        else:
            assert l["inventory_id"] in inventory
            tx=inventory[l["inventory_id"]]
            assert tx["customer_order_id"]==o["id"] and tx["product_id"]==l["product_id"]
            assert Decimal(tx["quantity"])==q
            assert tx["transaction_type"]==("2" if o["shipped_date"] else "3")
            assert tx["transaction_created_date"]==(o["shipped_date"] or l["date_allocated"])
            assert l["status_id"]==("3" if o["shipped_date"] else "2")
    assert len(groups)==len(orders)
    assert len(bycustomer)==400
    for o in orders.values():
        order_date=o["order_date"]
        assert START<=day(order_date)<=END
        c=customers[o["customer_id"]]
        for dest,src in [("ship_city","city"),("ship_state_province","state_province"),("ship_zip_postal_code","zip_postal_code"),("ship_country_region","country_region")]:
            assert o[dest]==c[src]
        inv=invoices.get(o["id"])
        shipped=o["shipped_date"]; paid=o["paid_date"]
        expected="0" if not inv else "1" if not shipped else "2" if not paid else "3"
        assert o["status_id"]==expected
        status[expected]+=1
        assert not shipped or inv and order_date<=inv["invoice_date"]<=shipped
        assert not paid or shipped and inv and shipped<=paid
        if inv:
            assert order_date<=inv["invoice_date"]
            for field in ["invoice_date","due_date"]:
                if inv[field]: assert START<=day(inv[field])<=END
        for d in [shipped,paid]:
            if d: assert START<=day(d)<=END
        goods=sum(Decimal(l["quantity"])*Decimal(l["unit_price"])*(1-Decimal(l["discount"])) for l in groups[o["id"]])
        tax=money(goods*Decimal(o["tax_rate"])); fee=money(goods*Decimal(".035"))
        assert Decimal(o["taxes"])==tax and Decimal(o["shipping_fee"])==fee
        assert o["tax_status_id"]==str(int(Decimal(o["tax_rate"])>0))
        if inv:
            assert Decimal(inv["tax"])==tax and Decimal(inv["shipping"])==fee
            assert Decimal(inv["amount_due"])==money(goods+tax+fee)
    assert status==Counter({"0":23,"1":49,"2":76,"3":7852})
    assert sum(not o["shipped_date"] for o in orders.values())==72
    assert sum(not o["paid_date"] for o in orders.values())==148
    print("PASS: sales amounts, order/invoice/payment dates, 23 new / 49 invoiced / 76 shipped / 7,852 closed")
    for c in customers.values():
        loc=LOC[c["city"]]
        assert c["state_province"]==loc[0] and c["zip_postal_code"]==loc[1]
        assert c["email_address"].endswith("@example.com") and c["business_phone"]
    assert len({c["email_address"] for c in customers.values()})==400
    purchase_amounts=Counter()
    purchased_tx_ids=set()
    for l in data["purchase_order_details"]:
        p=products[l["product_id"]]; po=purchases[l["purchase_order_id"]]
        q=Decimal(l["quantity"]); cost=Decimal(l["unit_cost"])
        assert q==int(q) and q>0 and cost==Decimal(p["standard_cost"])
        assert po["supplier_id"] in p["supplier_ids"].split(";")
        assert l["inventory_id"] in inventory
        tx=inventory[l["inventory_id"]]
        assert tx["transaction_type"]=="1" and tx["purchase_order_id"]==po["id"]
        assert tx["product_id"]==l["product_id"] and Decimal(tx["quantity"])==q
        assert tx["transaction_created_date"]==l["date_received"]
        assert po["creation_date"]<=po["submitted_date"]<=po["approved_date"]<=l["date_received"]<=po["payment_date"]
        assert l["posted_to_inventory"]=="1"
        purchased_tx_ids.add(l["inventory_id"])
        purchase_amounts[po["id"]]+=q*cost
    assert len(purchased_tx_ids)==1662
    for po in purchases.values():
        goods=purchase_amounts[po["id"]]
        assert goods>0
        assert Decimal(po["shipping_fee"])==money(goods*Decimal(".02"))
        assert Decimal(po["taxes"])==money(goods*Decimal(".05"))
        assert Decimal(po["payment_amount"])==money(goods+Decimal(po["shipping_fee"])+Decimal(po["taxes"]))
    stock=Counter()
    for tx in sorted(inventory.values(),key=lambda x:(x["transaction_created_date"],int(x["id"]))):
        q=Decimal(tx["quantity"]); pid=tx["product_id"]
        assert START<=day(tx["transaction_created_date"])<=END
        assert q>0 and q==int(q)
        assert tx["transaction_type"] in ("1","2","3","4")
        stock[pid]+=q if tx["transaction_type"]=="1" else -q
        assert stock[pid]>=0,f"Negative available inventory: {pid} at {tx['transaction_created_date']}"
    print("PASS: customer geographic consistency, purchases and nonnegative available inventory")
    with (ROOT/"dap_an_nhom_khach.csv").open(encoding="utf-8",newline="") as f:
        profiles=list(csv.DictReader(f))
    assert len(profiles)==400 and len({x["customer_id"] for x in profiles})==400
    dates_by_customer=defaultdict(list)
    for o in orders.values():
        dates_by_customer[o["customer_id"]].append(day(o["order_date"]))
    seg=Counter(); seg_n=Counter()
    for r in profiles:
        s=r["segment"]; ds=dates_by_customer[r["customer_id"]]
        assert len(ds)==int(r["expected_orders"])
        seg[s]+=1; seg_n[s]+=len(ds)
        if s=="Loyal": assert min(ds).isoformat()<="2023-09-30" and max(ds).isoformat()>="2025-10-01"
        if s=="Churned": assert max(ds).isoformat()<="2025-06-30"
        if s=="One-time": assert len(ds)==1
    for s,n,k in SEGMENTS:
        assert seg[s]==n and seg_n[s]==k
    print("PASS: all 400 customers have orders; four customer groups match PDF counts")
    total=sum(revenue.values())
    print("\n--- RECONCILIATION (all order lines; excludes tax and shipping) ---")
    print(f"Orders: {len(orders):,} | Customers with orders: {len(bycustomer):,} | Detail rows: {len(data['order_details']):,}")
    print(f"Net order-line amount: {total:,.4f}")
    for y,v in sorted(revenue.items()):
        print(f"  {y}: {v:,.4f}")
    share=sum(sorted(bycustomer.values(),reverse=True)[:80])/total
    print(f"Top 20% customer revenue share: {share:.2%}")
    print("DAT TAT CA / ALL CHECKS PASSED")

if __name__=="__main__":
    check()
