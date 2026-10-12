# Company Brain - Sales demo pack

**This is a fictional, reproducible B2B dataset.** Every customer name, transaction, target, cost and policy threshold was generated for demonstration. It does not contain real customer or employee personal data. It represents a German company selling industrial packaging, warehouse supplies and logistics services to business customers.

**Period:** 1 January 2025 to 30 September 2026. **As-of date:** 30 September 2026. **Currency:** EUR. **Tax assumption:** 19% domestic VAT on every demo line. **Generator seed:** 41726.

## What is included

| File / table | Grain | Link or purpose |
| --- | --- | --- |
| `customers.csv` | 320 fictional companies | `customer_id`, city, region, segment, payment terms |
| `products.csv` | 40 SKUs | Product family, list price, standard unit cost, VAT |
| `quotes.csv` | 5,200 quotes | Customer, rep, source campaign, dates, status, net |
| `quote_lines.csv` | One row per quote/SKU | Quantity, price, discount, quoted net |
| `orders.csv` | One row per Won quote | Booking date, promised date, net, status |
| `order_lines.csv` | One row per order/SKU | Net and standard cost; margin input |
| `shipments.csv` | One delivered order | Promised and actual delivery, on-time flag, freight |
| `invoices.csv` | One delivered order | Net, VAT, gross, due, paid, balance, as-of status |
| `payments.csv` | One payment event | Invoice link, payment date, amount |
| `support_tickets.csv` | One service issue | Order link and issue category |
| `campaign_spend.csv` | Month x source campaign | Fictional spend; do not infer attribution causality |
| `sales_targets.csv` | Month x sales rep | Bookings target |
| `company_brain_sales.sqlite` | Same linked data in SQLite | Fast numeric queries for Ollama-grounded answers |

All CSV files are UTF-8 with comma delimiter, ISO dates and `.` decimals. IDs are text. Numeric amounts are in EUR unless named otherwise. Null date fields are blank in CSV and null in SQLite. SQLite stores money as REAL for this demo; production accounting should use integer cents or an exact decimal type.

## Join path and metric rules

`customers.customer_id → quotes.customer_id → orders.quote_id → shipments.order_id / invoices.order_id → payments.invoice_id`.

`products.sku → quote_lines.sku / order_lines.sku`. Join `orders.order_id → order_lines.order_id` before product analysis. **Never join two one-to-many detail tables together and sum amounts without pre-aggregation.** That duplicates totals.

- **Decided quote win rate** = Won / (Won + Lost). Open and Expired excluded.
- **Bookings** = sum `orders.order_net_eur` by `order_date`, excluding VAT.
- **Invoiced sales** = sum `invoices.net_eur` by `invoice_date`, excluding VAT.
- **Standard margin** = delivered order-line net less delivered order-line standard cost. It excludes freight, overhead and actual cost variance.
- **On-time delivery** = delivered shipments with `delivered_date <= promised_date` / all delivered shipments.
- **Receivables** = sum invoice balance at the 2026-09-30 snapshot; **overdue** requires status `Overdue`.
- **Campaign** is a quote's recorded origin. Campaign spend and attributed bookings can be compared, but this is not a causal ROI estimate.

## Quick use with the current website

The current backend's `/upload` only acknowledges filenames and `/ask` sends the bare question to Ollama. It cannot analyze an uploaded CSV yet. The included `integration/sales_demo_router.py` is an optional drop-in bridge that performs **fixed SQL calculations first**, retrieves relevant PDF passages, and asks Ollama to explain only the returned evidence.

1. Copy `data/` and `docs/` to `backend/sales_demo/` in your cloned project.
2. Copy `integration/sales_demo_router.py` to `backend/sales_demo_router.py`.
3. Add the following to your existing `backend/main.py` after `app = FastAPI(...)`:

   ```python
   from sales_demo_router import router as sales_router
   app.include_router(sales_router)
   ```

4. Keep Ollama running with `llama3.2`, and start FastAPI as before. Open `http://localhost:8000/docs`, then call `POST /sales/ask` with `{"question":"What were monthly invoiced sales?"}`. `GET /sales/kpis` returns all built-in metrics without the model. The existing website chat must call `/sales/ask` instead of `/ask` to use this dataset.

The router deliberately supports a small set of question types. It does not give an LLM raw SQL execution access or claim free-form accounting analysis. Build access control before connecting real company data.

## Example questions

1. What are invoiced net sales by month?
2. Which customer segment brings the most invoiced sales?
3. What is the decided-quote win rate?
4. How many deliveries missed the promised date?
5. How much invoice balance is overdue at 30 September 2026?
6. Which product family has the highest standard margin on delivered orders?
7. What does the sales operating procedure say about discount approval?
8. What is a German structured e-invoice, and is an ordinary PDF enough?

## Documents

`01_sales_operating_procedure.pdf` is an **illustrative internal SOP**. `02_germany_sales_compliance_reference.pdf` summarizes official German/EU sources with direct links and identifies legal requirements separately from sample controls. `03_sales_snapshot_and_kpis.pdf` gives verified figures and definitions for retrieval tests. These PDFs are text-searchable training material and are **not valid tax invoices**.

## Reproduction and checks

Run `python source/build_sales_demo.py` then `python source/make_sales_pdfs.py` from this folder to regenerate the fictional data and PDFs. Rebuilding replaces the demo database and CSV files. `quality_checks.json` contains baseline totals and row counts. Data integrity was checked for unique keys, referential joins, amount reconciliation, date ordering and PDF text extraction. See `example_queries.sql` for query patterns. The workbook is a read-only overview snapshot; regenerate it separately after changing data.
