"""Reproducible, entirely fictional B2B sales demo for Company Brain."""
import csv
import json
import random
import sqlite3
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

R = random.Random(41726)
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if HERE.name == "source" else HERE / "Company_Brain_Sales_Demo"
DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)
ASOF = date(2026, 9, 30)
START = date(2025, 1, 1)
REPS = ["REP-01", "REP-02", "REP-03", "REP-04", "REP-05", "REP-06"]
REGIONS = ["North", "West", "South", "East"]
CITIES = [
    ("Hamburg", "Hamburg", "North"), ("Bremen", "Bremen", "North"),
    ("Kiel", "Schleswig-Holstein", "North"), ("Hannover", "Niedersachsen", "North"),
    ("Dusseldorf", "Nordrhein-Westfalen", "West"), ("Cologne", "Nordrhein-Westfalen", "West"),
    ("Dortmund", "Nordrhein-Westfalen", "West"), ("Frankfurt", "Hessen", "West"),
    ("Munich", "Bayern", "South"), ("Stuttgart", "Baden-Wurttemberg", "South"),
    ("Nuremberg", "Bayern", "South"), ("Leipzig", "Sachsen", "East"),
    ("Berlin", "Berlin", "East"), ("Dresden", "Sachsen", "East"),
]
FIRST = ["Nord", "Elbe", "Hanse", "Rhein", "Mittel", "Atlas", "Weser", "Main", "Sued", "Berg", "Prima", "Vario", "Baltic", "Metro", "Kron", "Adler"]
LAST = ["Pack", "Werk", "Transit", "Industrie", "Handel", "Logistik", "Technik", "Supply", "Systems", "Produktion", "Distribution", "Components"]
SEGMENTS = ["Manufacturing", "Wholesale", "Logistics", "Retail supply"]
CAMPAIGNS = ["Direct sales", "Website", "Trade fair", "Referral", "Partner"]

def money(x):
    return round(float(x) + 1e-9, 2)

def iso(d):
    return d.isoformat() if d else ""

def sample_day():
    # Mild seasonal variation and a realistic weekday bias.
    while True:
        d = START + timedelta(days=R.randrange((ASOF - START).days + 1))
        if d.weekday() < 5 and R.random() < (1.25 if d.month in (3, 6, 9, 11) else .9):
            return d

def add_business_days(d, n):
    direction = 1 if n >= 0 else -1
    while n:
        d += timedelta(days=direction)
        if d.weekday() < 5:
            n -= direction
    return d

def write_table(name, rows):
    if not rows:
        raise ValueError(name)
    with (DATA / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

customers = []
for i in range(1, 321):
    city, state, region = R.choice(CITIES)
    segment = R.choices(SEGMENTS, [42, 27, 22, 9])[0]
    customers.append(dict(customer_id=f"C{i:04d}", customer_name=f"{R.choice(FIRST)} {R.choice(LAST)} {i:03d} GmbH",
                          city=city, state=state, region=region, segment=segment,
                          size_band=R.choices(["Small", "Medium", "Large"], [50, 38, 12])[0],
                          payment_terms_days=R.choice([14, 30, 30, 30, 45]), active_since=iso(START - timedelta(days=R.randrange(20, 1500)))))
customer_by_id = {c["customer_id"]: c for c in customers}

products = []
families = [
    ("Pallet and transport", ["Euro pallet", "Reusable pallet", "Export pallet", "Pallet collar", "Pallet lid", "Anti-slip mat", "Corner guard", "Stretch wrap", "Strapping roll", "Load net"], "piece", (8, 55)),
    ("Industrial packaging", ["Folding crate", "Returnable tote", "ESD container", "Cardboard box M", "Cardboard box L", "Foam insert", "Protective sleeve", "Divider set", "Sealing tape", "Shipping label"], "piece", (2, 75)),
    ("Logistics service", ["Pick-and-pack", "Cross-docking", "Pallet storage", "Express handling", "Reverse logistics", "Quality inspection", "Label application", "Order consolidation", "Shipment preparation", "Inventory count"], "service", (30, 220)),
    ("Warehouse supplies", ["Shelf bin", "Rack guard", "Floor marker", "Barcode label", "Hand scanner stand", "Pallet jack wheel", "Packing station mat", "Safety barrier", "Dunnage bag", "Document pouch"], "piece", (3, 130)),
]
for fam_no, (family, names, unit, bounds) in enumerate(families, 1):
    for j, name in enumerate(names, 1):
        price = money(R.uniform(*bounds))
        products.append(dict(sku=f"SKU-{fam_no}{j:02d}", product_name=name, family=family, unit=unit,
                             list_price_eur=price, standard_cost_eur=money(price * R.uniform(.48, .78)),
                             vat_rate=.19, active=1))
product_by_sku = {p["sku"]: p for p in products}

quotes, quote_lines, orders, order_lines, shipments, invoices, payments, tickets = ([] for _ in range(8))
for i in range(1, 5201):
    qdate = sample_day()
    customer = R.choice(customers)
    campaign = R.choices(CAMPAIGNS, [40, 20, 12, 19, 9])[0]
    valid = qdate + timedelta(days=30)
    if valid > ASOF:
        status, decision = "Open", None
    else:
        status = R.choices(["Won", "Lost", "Expired"], [59, 31, 10])[0]
        decision = qdate + timedelta(days=R.randrange(2, 30)) if status != "Expired" else None
    qid = f"Q{i:06d}"
    line_count = R.choices([1, 2, 3, 4], [34, 39, 21, 6])[0]
    selection = R.sample(products, line_count)
    line_specs = []
    for n, p in enumerate(selection, 1):
        qty = R.randint(1, 12) if p["unit"] == "service" else R.choice([10, 25, 50, 100, 200, 400])
        price, disc = p["list_price_eur"], R.choice([0, 0, .03, .05, .08, .12])
        net = money(qty * price * (1 - disc))
        qline = dict(quote_line_id=f"QL{i:06d}-{n}", quote_id=qid, sku=p["sku"], quantity=qty,
                     unit_price_eur=price, discount_rate=disc, line_net_eur=net)
        quote_lines.append(qline)
        line_specs.append(qline)
    quotes.append(dict(quote_id=qid, quote_date=iso(qdate), valid_until=iso(valid), decision_date=iso(decision),
                       customer_id=customer["customer_id"], sales_rep_id=R.choice(REPS), campaign=campaign,
                       status=status, quote_net_eur=money(sum(x["line_net_eur"] for x in line_specs))))
    if status != "Won":
        continue
    odate = decision
    oid = f"O{i:06d}"
    promised = add_business_days(odate, R.randrange(5, 16))
    delivered = add_business_days(promised, R.choices([-3, -1, 0, 2, 5, 10], [5, 15, 53, 15, 9, 3])[0]) if promised <= ASOF else None
    # Negative add_business_days would not move dates; explicitly choose early delivery.
    if delivered and R.random() < .10:
        delivered = promised - timedelta(days=R.choice([1, 2]))
    if delivered and delivered > ASOF:
        delivered = None
    status_o = "Delivered" if delivered else "Open"
    orders.append(dict(order_id=oid, quote_id=qid, customer_id=customer["customer_id"], order_date=iso(odate),
                       promised_date=iso(promised), status=status_o,
                       order_net_eur=money(sum(x["line_net_eur"] for x in line_specs))))
    for n, ql in enumerate(line_specs, 1):
        p = product_by_sku[ql["sku"]]
        order_lines.append(dict(order_line_id=f"OL{i:06d}-{n}", order_id=oid, sku=p["sku"],
                                quantity=ql["quantity"], unit_price_eur=ql["unit_price_eur"],
                                discount_rate=ql["discount_rate"], line_net_eur=ql["line_net_eur"],
                                line_standard_cost_eur=money(ql["quantity"] * p["standard_cost_eur"])))
    if not delivered:
        continue
    shipped = delivered - timedelta(days=R.choice([1, 2, 3]))
    shipments.append(dict(shipment_id=f"S{i:06d}", order_id=oid, shipped_date=iso(shipped),
                          delivered_date=iso(delivered), promised_date=iso(promised),
                          on_time=int(delivered <= promised), carrier=R.choice(["Carrier A", "Carrier B", "Own fleet"]),
                          freight_cost_eur=money(R.uniform(18, 110))))
    invoice_date = delivered
    due = invoice_date + timedelta(days=customer["payment_terms_days"])
    net = orders[-1]["order_net_eur"]
    vat = money(net * .19)
    gross = money(net + vat)
    iid = f"INV{i:06d}"
    paid = 0.0
    if invoice_date + timedelta(days=8) <= ASOF and R.random() < .87:
        pdate = min(ASOF, invoice_date + timedelta(days=R.randrange(8, customer["payment_terms_days"] + 25)))
        amount = gross if R.random() < .92 else money(gross * R.uniform(.30, .80))
        payments.append(dict(payment_id=f"PAY{i:06d}-1", invoice_id=iid, payment_date=iso(pdate), amount_eur=amount))
        paid = amount
    balance = money(gross - paid)
    invstatus = "Paid" if balance < .005 else ("Overdue" if due < ASOF else "Open")
    invoices.append(dict(invoice_id=iid, order_id=oid, customer_id=customer["customer_id"], invoice_date=iso(invoice_date),
                         due_date=iso(due), currency="EUR", net_eur=net, vat_rate=.19, vat_eur=vat,
                         gross_eur=gross, paid_eur=paid, balance_eur=balance, status_asof_2026_09_30=invstatus))
    if R.random() < .095:
        issue = R.choices(["Late delivery", "Damaged item", "Quantity dispute", "Invoice question"], [35, 18, 17, 30])[0]
        tickets.append(dict(ticket_id=f"T{i:06d}", order_id=oid, customer_id=customer["customer_id"],
                            opened_date=iso(delivered + timedelta(days=R.randrange(1, 7))), category=issue,
                            status=R.choices(["Closed", "In progress"], [85, 15])[0]))

campaign_spend = []
targets = []
for y in (2025, 2026):
    for m in range(1, 13 if y == 2025 else 10):
        month = f"{y}-{m:02d}"
        for c in CAMPAIGNS:
            campaign_spend.append(dict(month=month, campaign=c, spend_eur=money(R.uniform(550, 4200) if c != "Direct sales" else R.uniform(4500, 8500))))
        for rep in REPS:
            targets.append(dict(month=month, sales_rep_id=rep, bookings_target_eur=R.choice([160000, 185000, 210000, 230000])))

tables = dict(customers=customers, products=products, quotes=quotes, quote_lines=quote_lines,
              orders=orders, order_lines=order_lines, shipments=shipments, invoices=invoices,
              payments=payments, support_tickets=tickets, campaign_spend=campaign_spend, sales_targets=targets)
for name, rows in tables.items():
    write_table(name, rows)

db_path = DATA / "company_brain_sales.sqlite"
if db_path.exists():
    db_path.unlink()
con = sqlite3.connect(db_path)
for name, rows in tables.items():
    cols = list(rows[0])
    # SQLite storage preserves decimal/text types from CSV for simple local analytics.
    numeric = {k for k,v in rows[0].items() if isinstance(v, (float, int))}
    con.execute(f'CREATE TABLE "{name}" (' + ', '.join(f'"{k}" {"REAL" if k in numeric else "TEXT"}' for k in cols) + ')')
    con.executemany(f'INSERT INTO "{name}" VALUES (' + ','.join('?' for _ in cols) + ')',
                    [tuple(x[k] for k in cols) for x in rows])
for table,col in [("customers","customer_id"),("products","sku"),("quotes","quote_id"),("orders","order_id"),("invoices","invoice_id")]:
    con.execute(f'CREATE UNIQUE INDEX ix_{table} ON "{table}"("{col}")')
for table,col in [("quotes","customer_id"),("orders","quote_id"),("invoices","order_id"),("payments","invoice_id"),("shipments","order_id"),("order_lines","order_id")]:
    con.execute(f'CREATE INDEX ix_{table}_{col} ON "{table}"("{col}")')
con.commit()
checks = {
    "as_of": iso(ASOF), "synthetic": True, "generator_seed": 41726,
    "row_counts": {k:len(v) for k,v in tables.items()},
    "quoted_net_eur": money(sum(q["quote_net_eur"] for q in quotes)),
    "booked_net_eur": money(sum(o["order_net_eur"] for o in orders)),
    "invoiced_net_eur": money(sum(x["net_eur"] for x in invoices)),
    "open_receivables_eur": money(sum(x["balance_eur"] for x in invoices)),
    "paid_eur": money(sum(x["amount_eur"] for x in payments)),
    "on_time_delivery_rate": round(sum(s["on_time"] for s in shipments) / len(shipments), 4),
    "quote_win_rate_decided_only": round(sum(q["status"]=="Won" for q in quotes) / sum(q["status"] in ("Won","Lost") for q in quotes), 4),
}
(ROOT / "quality_checks.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
con.close()
print(json.dumps(checks, indent=2))
