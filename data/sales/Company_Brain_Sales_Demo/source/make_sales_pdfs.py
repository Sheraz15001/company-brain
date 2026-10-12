"""Make three compact, searchable PDFs for the fictional Company Brain demo."""
from pathlib import Path
import json
import sqlite3
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent if HERE.name == "source" else HERE / "Company_Brain_Sales_Demo"
DOCS = ROOT / "docs"
DOCS.mkdir(exist_ok=True)
NAVY = colors.HexColor("#16304C")
BLUE = colors.HexColor("#276FA0")
LIGHT = colors.HexColor("#EAF1F7")
INK = colors.HexColor("#263849")
pdfmetrics.registerFont(TTFont("DejaVu", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"))
ST = getSampleStyleSheet()
ST.add(ParagraphStyle(name="TitleCB", parent=ST["Title"], fontName="DejaVu-Bold", fontSize=19, leading=23,
                      textColor=NAVY, spaceAfter=12, alignment=0))
ST.add(ParagraphStyle(name="HeadCB", parent=ST["Heading2"], fontName="DejaVu-Bold", fontSize=11.5,
                      leading=15, textColor=BLUE, spaceBefore=11, spaceAfter=4))
ST.add(ParagraphStyle(name="BodyCB", parent=ST["BodyText"], fontName="DejaVu", fontSize=9.3,
                      leading=13.5, textColor=INK, spaceAfter=6))
ST.add(ParagraphStyle(name="TinyCB", parent=ST["BodyText"], fontName="DejaVu", fontSize=8, leading=11, textColor=INK, spaceAfter=5))
ST.add(ParagraphStyle(name="SubCB", parent=ST["BodyText"], fontName="DejaVu", fontSize=9, leading=13,
                      textColor=BLUE, spaceAfter=14))

def P(text, style="BodyCB"):
    return Paragraph(text, ST[style])

def header(canvas, doc):
    canvas.saveState()
    w, h = A4
    canvas.setStrokeColor(colors.HexColor("#BCD1E2"))
    canvas.line(20*mm, h-18*mm, w-20*mm, h-18*mm)
    canvas.setFont("DejaVu", 8)
    canvas.setFillColor(BLUE)
    canvas.drawString(20*mm, h-15*mm, "COMPANY BRAIN  |  SALES DEMO")
    canvas.setFillColor(colors.HexColor("#63798A"))
    canvas.drawString(20*mm, 13*mm, "Fictional demo data  |  11 October 2026")
    canvas.drawRightString(w-20*mm, 13*mm, str(doc.page))
    canvas.restoreState()

def make(name, title, intro, sections):
    doc = SimpleDocTemplate(str(DOCS / name), pagesize=A4, leftMargin=21*mm, rightMargin=21*mm,
                            topMargin=25*mm, bottomMargin=22*mm, title=title, author="Company Brain demo")
    story = [P(escape(title), "TitleCB"), P(intro, "SubCB")]
    for heading, blocks in sections:
        story.append(P(escape(heading), "HeadCB"))
        for block in blocks:
            story.append(P(block))
    doc.build(story, onFirstPage=header, onLaterPages=header)

make("01_sales_operating_procedure.pdf", "Sales operating procedure",
     "Illustrative internal policy for a fictional German B2B packaging and logistics company. Values, approval thresholds and controls below are demo choices, not legal requirements.", [
    ("1. Lead and account setup", [
        "Create one customer ID for each legal account. Store company, city, segment, region, payment terms and account owner. Check for duplicates before opening a quote. Use role access for commercial records; this demo deliberately contains no personal contact names or emails.",
        "Log the campaign source: Direct sales, Website, Trade fair, Referral or Partner. Campaign attribution belongs to the quote and does not prove causal marketing impact."
    ]),
    ("2. Quote to order", [
        "A quote has one or more lines, a validity date and one status: Open, Won, Lost or Expired. A decided win rate uses Won / (Won + Lost). Expired and Open are excluded from that denominator. Do not describe bookings as invoiced revenue.",
        "Example policy: a sales rep may approve line discounts up to 8%; higher discounts need manager review. Confirm SKU, quantity, unit price, delivery window, customer ID, payment terms and VAT treatment before issuing an order. The 8% threshold is an invented company rule."
    ]),
    ("3. Delivery, invoicing and collections", [
        "An order follows a Won quote. One shipment record captures promised and delivered dates. On-time delivery is delivered date <= promised date, among delivered shipments only. Open orders have no shipment record.",
        "After delivery, create one invoice with net amount, VAT and gross amount. Match invoice to order and customer, and reconcile invoice lines to the order. Payment status is measured at the dataset cut-off (30 September 2026): Paid, Open or Overdue. Balance = gross - payments. Escalate a past-due balance under a fictional collections policy; do not infer a legal collection deadline from this demo."
    ]),
    ("4. Quality review and access", [
        "Sales may view their commercial pipeline; finance reviews invoices and payments; operations reviews fulfilment. Enforce permissions in the application and in data queries, not just in the user interface. Keep a change log for actual deployments.",
        "Weekly control: check orphan keys, duplicate quote/order/invoice IDs, payment > gross, dates in the wrong order, VAT differences, unexpected negative margins and missing customer segment. Investigate exceptions before publishing KPIs."
    ]),
    ("5. Metric definitions", [
        "Bookings = sum of order net amount by order date. Invoiced sales = sum of invoice net amount by invoice date. Standard gross margin = sum of delivered order-line net minus standard cost; it excludes freight and overhead. Receivables = sum invoice balance at the as-of date. Targets are monthly bookings targets by sales rep."
    ]),
])

make("02_germany_sales_compliance_reference.pdf", "Germany sales compliance reference",
     "Source-backed orientation for a demo on 11 October 2026. Check current law and an accountant or privacy professional before using these controls with real company records.", [
    ("Electronic invoices (E-Rechnung)", [
        "Since 1 January 2025, in-scope German businesses have generally needed to be able to receive structured e-invoices. Issuing has transition rules. A plain PDF is not by itself the structured German B2B e-invoice. Formats commonly used to meet the required standard include XRechnung and suitable ZUGFeRD profiles based on EN 16931. The exact applicability and exceptions depend on the transaction.",
        "The PDFs in this pack are training and search documents. They are not tax invoices, XRechnung files or valid ZUGFeRD invoices.",
        'Source: <link href="https://www.bundesfinanzministerium.de/Content/DE/FAQ/e-rechnung.html" color="#276FA0">BMF E-Rechnung FAQ</link>; <link href="https://www.gesetze-im-internet.de/ustg_1980/__14.html" color="#276FA0">UStG section 14</link>; <link href="https://www.gesetze-im-internet.de/ustg_1980/__27.html" color="#276FA0">UStG section 27</link>.'
    ]),
    ("VAT and invoice data", [
        "The demo uses the standard 19% German VAT rate for fictional domestic transactions. This is an explicit simplifying assumption; actual rates, exemptions and cross-border cases require transaction-level checks. An invoice workflow should check the mandatory details in section 14(4) UStG and any relevant special provisions before issuance.",
        'Source: <link href="https://www.gesetze-im-internet.de/ustg_1980/__12.html" color="#276FA0">UStG section 12</link>; <link href="https://www.gesetze-im-internet.de/ustg_1980/__14.html" color="#276FA0">UStG section 14</link>.'
    ]),
    ("Records, retention and audit trail", [
        "Section 14b UStG states an eight-year retention requirement for invoice copies and received invoices. Section 147 AO has different retention classes: books and certain records ten years, booking vouchers eight years, other listed documents six years, subject to applicable exceptions and start dates. Do not apply one blanket period to every Sales file.",
        "The GoBD address traceable and orderly electronic record keeping and data access. For a real implementation, retain original structured invoice data, links from quote to payment, audit history and documented export capability. A dashboard screenshot does not substitute for original records.",
        'Sources: <link href="https://www.gesetze-im-internet.de/ustg_1980/__14b.html" color="#276FA0">UStG section 14b</link>; <link href="https://www.gesetze-im-internet.de/ao_1977/__147.html" color="#276FA0">AO section 147</link>; <link href="https://ao.bundesfinanzministerium.de/ao/2026/Anhaenge/BMF-Schreiben-und-gleichlautende-Laendererlasse/Anhang-33/inhalt.html" color="#276FA0">GoBD as updated</link>.'
    ]),
    ("GDPR and company AI", [
        "For real CRM data, identify a lawful basis and purpose; collect only needed fields, set retention rules and limit access. Use appropriate technical and organisational safeguards. This dataset has fictional company names and no personal contact details, but real B2B contact records can still contain personal data.",
        "A local model does not automatically make an application compliant. Permissions, logs, deletion, backups, incident handling and the data flow all matter. Model answers should cite their underlying records and be reviewed for consequential decisions.",
        'Source: <link href="https://eur-lex.europa.eu/eli/reg/2016/679/oj" color="#276FA0">GDPR Articles 5, 6 and 32</link>.'
    ]),
])

con = sqlite3.connect(ROOT / "data" / "company_brain_sales.sqlite")
def one(sql):
    return con.execute(sql).fetchone()[0]
def eur(v): return f"EUR {v:,.2f}"
checks = json.loads((ROOT / "quality_checks.json").read_text())
monthly = con.execute("SELECT substr(invoice_date,1,7) month, round(sum(net_eur),2) FROM invoices GROUP BY 1 ORDER BY 1 DESC LIMIT 6").fetchall()[::-1]
segments = con.execute("SELECT c.segment, round(sum(i.net_eur),2) FROM invoices i JOIN customers c USING(customer_id) GROUP BY 1 ORDER BY 2 DESC").fetchall()
late = one("SELECT count(*) FROM shipments WHERE on_time=0")
overdue = one("SELECT round(sum(balance_eur),2) FROM invoices WHERE status_asof_2026_09_30='Overdue'") or 0
con.close()
make("03_sales_snapshot_and_kpis.pdf", "Sales snapshot and KPI guide",
     "Fictional results as of 30 September 2026. All amounts are simulated EUR; invoice totals use the invoice date and net of VAT.", [
    ("Headline figures", [
        f"5,200 quotes; {checks['row_counts']['orders']:,} won orders; {checks['row_counts']['invoices']:,} invoices. Booked net: {eur(checks['booked_net_eur'])}. Invoiced net: {eur(checks['invoiced_net_eur'])}. Open receivables: {eur(checks['open_receivables_eur'])}.",
        f"Decided-quote win rate: {checks['quote_win_rate_decided_only']:.1%}. On-time rate among delivered shipments: {checks['on_time_delivery_rate']:.1%}; {late:,} shipments were later than promised. Overdue invoice balance: {eur(overdue)}."
    ]),
    ("Monthly invoiced net - latest six months", [
        "; ".join(f"{month}: {eur(v)}" for month,v in monthly) + ".",
        "Aggregate by invoice date for invoiced revenue. For a bookings trend, use orders.order_date instead. An invoice can fall into the following month after an order."
    ]),
    ("Invoiced net by customer segment", [
        "; ".join(f"{s}: {eur(v)}" for s,v in segments) + ".",
        "Customer segment is recorded in customers; join invoices.customer_id to customers.customer_id. This is a snapshot of current customer labels, not a history of reclassifications."
    ]),
    ("Questions the demo should answer", [
        "What were monthly invoiced sales? Which segment contributed most? What is the decided-quote conversion rate? Which delivered shipments missed their promised date? How large is the overdue invoice balance? Which products have the highest standard margin?",
        "For numeric answers, query SQLite or the CSV tables and cite table names plus date filters. Retrieve policy PDFs to explain definitions. Free-form model arithmetic alone is unsuitable for reconcilable KPI answers."
    ]),
])
print("Created PDFs:", *(x.name for x in DOCS.glob("*.pdf")))
