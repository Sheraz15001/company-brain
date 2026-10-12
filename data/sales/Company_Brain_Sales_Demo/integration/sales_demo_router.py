"""Optional FastAPI router for the Company Brain Sales demo.

Copy this file to backend/sales_demo_router.py and the pack's data/ and docs/
folders into backend/sales_demo/. Then add:
  from sales_demo_router import router as sales_router
  app.include_router(sales_router)
to the existing backend/main.py.
"""
from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path

import requests
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/sales", tags=["Sales demo"])
BASE = Path(os.environ.get("SALES_DEMO_DIR", Path(__file__).parent / "sales_demo"))
DB = BASE / "data" / "company_brain_sales.sqlite"
DOCS = BASE / "docs"

class Question(BaseModel):
    question: str

METRICS = {
    "monthly_invoiced": ("SELECT substr(invoice_date,1,7) month, round(sum(net_eur),2) invoiced_net_eur FROM invoices GROUP BY 1 ORDER BY 1", "invoices"),
    "monthly_bookings": ("SELECT substr(order_date,1,7) month, round(sum(order_net_eur),2) booked_net_eur FROM orders GROUP BY 1 ORDER BY 1", "orders"),
    "segment_sales": ("SELECT c.segment, count(*) invoice_count, round(sum(i.net_eur),2) invoiced_net_eur FROM invoices i JOIN customers c ON i.customer_id=c.customer_id GROUP BY c.segment ORDER BY invoiced_net_eur DESC", "invoices + customers"),
    "top_customers": ("SELECT i.customer_id, c.customer_name, round(sum(i.net_eur),2) invoiced_net_eur FROM invoices i JOIN customers c ON i.customer_id=c.customer_id GROUP BY i.customer_id ORDER BY invoiced_net_eur DESC LIMIT 10", "invoices + customers"),
    "quote_conversion": ("SELECT status, count(*) quote_count FROM quotes GROUP BY status ORDER BY status", "quotes; win rate = Won/(Won+Lost)"),
    "overdue": ("SELECT count(*) invoice_count, round(sum(balance_eur),2) overdue_balance_eur FROM invoices WHERE status_asof_2026_09_30='Overdue'", "invoices, as of 2026-09-30"),
    "delivery": ("SELECT count(*) delivered_count, sum(on_time) on_time_count, count(*)-sum(on_time) late_count, round(100.0*sum(on_time)/count(*),1) on_time_pct FROM shipments", "shipments"),
    "product_margin": ("SELECT p.family, round(sum(ol.line_net_eur),2) delivered_net_eur, round(sum(ol.line_net_eur-ol.line_standard_cost_eur),2) standard_margin_eur FROM order_lines ol JOIN orders o ON ol.order_id=o.order_id JOIN products p ON ol.sku=p.sku WHERE o.status='Delivered' GROUP BY p.family ORDER BY standard_margin_eur DESC", "delivered order_lines + products; excludes freight and overhead"),
}

def classify(q: str) -> str | None:
    q = q.lower()
    if any(x in q for x in ("gobd", "gdpr", "dsgvo", "compliance", "e-invoice", "e-rechnung", "invoice rule", "privacy", "retention", "vat law", "procedure", "policy")):
        return None
    if any(x in q for x in ("overdue", "receivable", "unpaid", "past due")):
        return "overdue"
    if any(x in q for x in ("late delivery", "on-time", "on time", "shipment", "delivered")):
        return "delivery"
    if "margin" in q or "profit" in q:
        return "product_margin"
    if "conversion" in q or "win rate" in q or "quote" in q:
        return "quote_conversion"
    if "top customer" in q or "best customer" in q:
        return "top_customers"
    if "segment" in q:
        return "segment_sales"
    if "booking" in q or "order trend" in q:
        return "monthly_bookings"
    if "revenue" in q or "sales" in q or "invoice" in q:
        return "monthly_invoiced"
    return None

def query_metric(key: str):
    if not DB.is_file():
        raise HTTPException(503, f"Missing demo database at {DB}")
    sql, source = METRICS[key]
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        rows = [dict(r) for r in con.execute(sql).fetchall()]
    finally:
        con.close()
    return {"metric": key, "source": source, "as_of": "2026-09-30", "rows": rows}

def search_documents(question: str):
    # Small fixed document set; extracted every call to keep the example simple.
    from pypdf import PdfReader
    if not DOCS.is_dir():
        return []
    terms = set(re.findall(r"[a-zäöüß]{4,}", question.lower())) - {"what", "does", "about", "which", "here", "with"}
    candidates = []
    for pdf in sorted(DOCS.glob("*.pdf")):
        try:
            for page_no, page in enumerate(PdfReader(str(pdf)).pages, 1):
                for passage in (page.extract_text() or "").split("\n"):
                    if len(passage) < 35:
                        continue
                    score = sum(t in passage.lower() for t in terms)
                    if score:
                        candidates.append((score, pdf.name, page_no, passage[:650]))
        except Exception:
            continue
    candidates.sort(reverse=True)
    return [{"document": name, "page": page, "text": text} for score,name,page,text in candidates[:6]]

@router.get("/kpis")
def kpis():
    return {key: query_metric(key) for key in METRICS}

@router.post("/ask")
def ask(item: Question):
    key = classify(item.question)
    metric = query_metric(key) if key else None
    excerpts = search_documents(item.question)
    if not metric and not excerpts:
        return {"answer": "I could not find a supported metric or relevant document passage. Try asking about monthly sales, conversion, margins, delivery, overdue invoices, or German invoicing rules.", "metric": None, "documents": []}
    evidence = str({"metric": metric, "document_passages": excerpts})[:18000]
    prompt = ("You are a B2B Sales analyst. Use ONLY the evidence below. State that all company figures are fictional. "
              "Cite the table source for every numerical claim and document title/page for policy or legal claims. "
              "For legal questions, say this is a source-backed demo orientation, not a compliance decision. "
              "If evidence is insufficient, say so. Do not invent figures or add figures across different grains.\n\n"
              f"Question: {item.question}\nEvidence: {evidence}")
    try:
        res = requests.post("http://127.0.0.1:11434/api/generate",
                            json={"model":"llama3.2","prompt":prompt,"stream":False}, timeout=120)
        res.raise_for_status()
        answer = res.json().get("response", "")
    except requests.RequestException:
        answer = "Ollama is unavailable. The verified evidence is returned below."
    return {"answer": answer, "metric": metric, "documents": excerpts}
