from pathlib import Path
import sqlite3

import pandas as pd
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(title="Company Brain API")


# --------------------------------------------------
# CORS
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

LOGISTICS_DIR = DATA_DIR / "logistics"
SALES_DIR = DATA_DIR / "sales"
MANUFACTURING_DIR = DATA_DIR / "manufacturing"

SALES_BASE = SALES_DIR / "Company_Brain_Sales_Demo"
SALES_DB = SALES_BASE / "data" / "company_brain_sales.sqlite"


# --------------------------------------------------
# GENERAL DATA HELPERS
# --------------------------------------------------

def read_table(file_path: Path) -> pd.DataFrame:
    if not file_path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    extension = file_path.suffix.lower()

    if extension == ".csv":
        return pd.read_csv(
            file_path,
            sep=None,
            engine="python",
            encoding="utf-8-sig",
        )

    if extension in [".xlsx", ".xls"]:
        return pd.read_excel(file_path)

    raise ValueError(
        f"Unsupported file type: {extension}"
    )


def read_csv_from_folder(
    folder: Path,
    filename: str,
) -> pd.DataFrame:
    file_path = folder / filename

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Missing file: {file_path}",
        )

    return pd.read_csv(
        file_path,
        sep=None,
        engine="python",
        encoding="utf-8-sig",
    )


def numeric_column(
    dataframe: pd.DataFrame,
    column: str,
) -> pd.Series:
    if column not in dataframe.columns:
        return pd.Series(
            0,
            index=dataframe.index,
        )

    return pd.to_numeric(
        dataframe[column],
        errors="coerce",
    ).fillna(0)


def sales_query(sql: str):
    if not SALES_DB.exists():
        raise HTTPException(
            status_code=404,
            detail=(
                "Sales database not found: "
                f"{SALES_DB}"
            ),
        )

    connection = sqlite3.connect(
        f"file:{SALES_DB}?mode=ro",
        uri=True,
    )

    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute(sql).fetchall()
        return [dict(row) for row in rows]

    finally:
        connection.close()


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Company Brain backend is running",
        "data_folder": str(DATA_DIR),
        "sales_database": str(SALES_DB),
        "endpoints": [
            "/logistics/dashboard",
            "/sales/kpis",
            "/ask",
        ],
    }


# --------------------------------------------------
# LOGISTICS DASHBOARD
# --------------------------------------------------

@app.get("/logistics/dashboard")
def logistics_dashboard():
    orders = read_csv_from_folder(
        LOGISTICS_DIR,
        "orders.csv",
    )

    deliveries = read_csv_from_folder(
        LOGISTICS_DIR,
        "deliveries.csv",
    )

    inventory = read_csv_from_folder(
        LOGISTICS_DIR,
        "inventory.csv",
    )

    customers = read_csv_from_folder(
        LOGISTICS_DIR,
        "customers.csv",
    )

    transport_costs = read_csv_from_folder(
        LOGISTICS_DIR,
        "transport_costs.csv",
    )

    orders.columns = orders.columns.str.strip()
    deliveries.columns = deliveries.columns.str.strip()
    inventory.columns = inventory.columns.str.strip()
    customers.columns = customers.columns.str.strip()
    transport_costs.columns = (
        transport_costs.columns.str.strip()
    )

    if "delivery_status" not in deliveries.columns:
        raise HTTPException(
            status_code=500,
            detail=(
                "deliveries.csv must contain "
                "delivery_status"
            ),
        )

    deliveries["status_clean"] = (
        deliveries["delivery_status"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    deliveries["delay_number"] = numeric_column(
        deliveries,
        "delay_days",
    )

    delivered = deliveries[
        deliveries["status_clean"] == "delivered"
    ]

    delayed = deliveries[
        deliveries["status_clean"] == "delayed"
    ]

    open_shipments = deliveries[
        deliveries["status_clean"].isin(
            [
                "in transit",
                "in_transit",
                "at risk",
                "at-risk",
            ]
        )
    ]

    on_time_deliveries = delivered[
        delivered["delay_number"] <= 0
    ]

    on_time_rate = (
        len(on_time_deliveries)
        / len(delivered)
        * 100
        if len(delivered) > 0
        else 0
    )

    delayed_rate = (
        len(delayed)
        / len(deliveries)
        * 100
        if len(deliveries) > 0
        else 0
    )

    at_risk_rate = (
        len(open_shipments)
        / len(deliveries)
        * 100
        if len(deliveries) > 0
        else 0
    )

    average_lead_time = float(
        deliveries["delay_number"].mean()
    )

    # Low stock
    if "stock_status" in inventory.columns:
        stock_status = (
            inventory["stock_status"]
            .astype(str)
            .str.lower()
            .str.strip()
        )

        low_stock_count = int(
            stock_status.isin(
                [
                    "low stock",
                    "low_stock",
                    "critical",
                ]
            ).sum()
        )
    else:
        low_stock_count = 0

    # Transport cost
    transport_cost = 0

    possible_cost_columns = [
        "transport_cost",
        "transport_cost_eur",
        "cost_eur",
        "total_cost_eur",
        "cost",
    ]

    for column in possible_cost_columns:
        if column in transport_costs.columns:
            transport_cost = float(
                numeric_column(
                    transport_costs,
                    column,
                ).sum()
            )
            break

    # Delay reasons
    if "delay_reason" in orders.columns:
        reasons = (
            orders["delay_reason"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        reasons = reasons[reasons != ""]

        reason_counts = (
            reasons.value_counts()
            .head(5)
        )

        delay_reasons = {
            "labels": reason_counts.index.tolist(),
            "values": [
                int(value)
                for value in reason_counts.tolist()
            ],
        }
    else:
        delay_reasons = {
            "labels": [],
            "values": [],
        }

    # Customers with most delayed deliveries
    customer_delay_data = {
        "labels": [],
        "values": [],
    }

    if (
        "order_id" in orders.columns
        and "customer_id" in orders.columns
        and "order_id" in deliveries.columns
        and "customer_id" in customers.columns
    ):
        delayed_orders = deliveries[
            deliveries["status_clean"] == "delayed"
        ]

        delayed_orders = delayed_orders.merge(
            orders[
                [
                    "order_id",
                    "customer_id",
                ]
            ],
            on="order_id",
            how="left",
        )

        customer_name_column = (
            "customer_name"
            if "customer_name" in customers.columns
            else "customer_id"
        )

        delayed_orders = delayed_orders.merge(
            customers[
                [
                    "customer_id",
                    customer_name_column,
                ]
            ],
            on="customer_id",
            how="left",
        )

        customer_counts = (
            delayed_orders[
                customer_name_column
            ]
            .fillna("Unknown customer")
            .value_counts()
            .head(5)
        )

        customer_delay_data = {
            "labels": customer_counts.index.tolist(),
            "values": [
                int(value)
                for value in customer_counts.tolist()
            ],
        }

    # Monthly delivery performance
    monthly_delivery = {
        "labels": [],
        "on_time": [],
        "delayed": [],
    }

    date_column = None

    for column in [
        "delivery_date",
        "actual_delivery_date",
        "expected_delivery_date",
        "date",
    ]:
        if column in deliveries.columns:
            date_column = column
            break

    if date_column:
        monthly = deliveries.copy()

        monthly["date_clean"] = pd.to_datetime(
            monthly[date_column],
            errors="coerce",
        )

        monthly = monthly.dropna(
            subset=["date_clean"]
        )

        monthly["month"] = (
            monthly["date_clean"]
            .dt.to_period("M")
            .astype(str)
        )

        for month, group in monthly.groupby(
            "month"
        ):
            delivered_group = group[
                group["status_clean"]
                == "delivered"
            ]

            delayed_group = group[
                group["status_clean"]
                == "delayed"
            ]

            if len(delivered_group) > 0:
                on_time_percentage = (
                    (
                        delivered_group[
                            "delay_number"
                        ]
                        <= 0
                    ).sum()
                    / len(delivered_group)
                    * 100
                )
            else:
                on_time_percentage = 0

            delayed_percentage = (
                len(delayed_group)
                / len(group)
                * 100
                if len(group) > 0
                else 0
            )

            monthly_delivery["labels"].append(
                month
            )

            monthly_delivery["on_time"].append(
                round(on_time_percentage, 1)
            )

            monthly_delivery["delayed"].append(
                round(delayed_percentage, 1)
            )

    return {
        "kpis": {
            "on_time_delivery": (
                f"{on_time_rate:.1f}%"
            ),
            "delayed_shipments": (
                f"{delayed_rate:.1f}%"
            ),
            "at_risk_shipments": (
                f"{at_risk_rate:.1f}%"
            ),
            "open_shipments": str(
                len(open_shipments)
            ),
            "average_lead_time": (
                f"{average_lead_time:.1f} days"
            ),
            "total_orders": f"{len(orders):,}",
            "transport_cost": (
                f"€{transport_cost:,.0f}"
            ),
            "low_stock_items": str(
                low_stock_count
            ),
        },
        "delivery_status": {
            "labels": [
                "On time",
                "Delayed",
                "At risk",
            ],
            "values": [
                round(on_time_rate, 1),
                round(delayed_rate, 1),
                round(at_risk_rate, 1),
            ],
        },
        "inventory_status": {
            "labels": [
                "Low stock",
                "Other stock",
            ],
            "values": [
                low_stock_count,
                max(
                    len(inventory)
                    - low_stock_count,
                    0,
                ),
            ],
        },
        "monthly_delivery": monthly_delivery,
        "delay_reasons": delay_reasons,
        "top_delayed_customers": (
            customer_delay_data
        ),
    }


# --------------------------------------------------
# SALES KPI ENDPOINT
# --------------------------------------------------

@app.get("/sales/kpis")
def sales_kpis():
    return {
        "monthly_invoiced": {
            "rows": sales_query(
                """
                SELECT
                    substr(invoice_date, 1, 7)
                    AS month,
                    ROUND(SUM(net_eur), 2)
                    AS invoiced_net_eur
                FROM invoices
                GROUP BY 1
                ORDER BY 1
                """
            ),
            "source": "invoices",
            "as_of": "2026-09-30",
        },
        "monthly_bookings": {
            "rows": sales_query(
                """
                SELECT
                    substr(order_date, 1, 7)
                    AS month,
                    ROUND(SUM(order_net_eur), 2)
                    AS booked_net_eur
                FROM orders
                GROUP BY 1
                ORDER BY 1
                """
            ),
            "source": "orders",
        },
        "segment_sales": {
            "rows": sales_query(
                """
                SELECT
                    c.segment,
                    COUNT(*) AS invoice_count,
                    ROUND(SUM(i.net_eur), 2)
                    AS invoiced_net_eur
                FROM invoices i
                JOIN customers c
                    ON i.customer_id =
                       c.customer_id
                GROUP BY c.segment
                ORDER BY invoiced_net_eur DESC
                """
            ),
            "source": "invoices and customers",
        },
        "top_customers": {
            "rows": sales_query(
                """
                SELECT
                    i.customer_id,
                    c.customer_name,
                    ROUND(SUM(i.net_eur), 2)
                    AS invoiced_net_eur
                FROM invoices i
                JOIN customers c
                    ON i.customer_id =
                       c.customer_id
                GROUP BY
                    i.customer_id,
                    c.customer_name
                ORDER BY invoiced_net_eur DESC
                LIMIT 10
                """
            ),
            "source": "invoices and customers",
        },
        "quote_conversion": {
            "rows": sales_query(
                """
                SELECT
                    status,
                    COUNT(*) AS quote_count
                FROM quotes
                GROUP BY status
                ORDER BY status
                """
            ),
            "source": "quotes",
        },
        "overdue": {
            "rows": sales_query(
                """
                SELECT
                    COUNT(*) AS invoice_count,
                    ROUND(SUM(balance_eur), 2)
                    AS overdue_balance_eur
                FROM invoices
                WHERE status_asof_2026_09_30
                    = 'Overdue'
                """
            ),
            "source": "invoices",
            "as_of": "2026-09-30",
        },
        "product_margin": {
            "rows": sales_query(
                """
                SELECT
                    p.family,
                    ROUND(
                        SUM(ol.line_net_eur),
                        2
                    ) AS delivered_net_eur,
                    ROUND(
                        SUM(
                            ol.line_net_eur
                            - ol.line_standard_cost_eur
                        ),
                        2
                    ) AS standard_margin_eur
                FROM order_lines ol
                JOIN orders o
                    ON ol.order_id = o.order_id
                JOIN products p
                    ON ol.sku = p.sku
                WHERE o.status = 'Delivered'
                GROUP BY p.family
                ORDER BY standard_margin_eur DESC
                """
            ),
            "source": "delivered order lines",
        },
    }


# --------------------------------------------------
# CENTRAL OLLAMA AI
# --------------------------------------------------

@app.post("/ask")
def ask_company_brain(payload: dict):
    question = str(
        payload.get("question", "")
    ).strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question is required.",
        )

    try:
        logistics_data = (
            logistics_dashboard()
        )
    except Exception as error:
        logistics_data = {
            "error": str(error),
        }

    try:
        sales_data = sales_kpis()
    except Exception as error:
        sales_data = {
            "error": str(error),
        }

    prompt = f"""
You are Company Brain, a private company
data analyst.

Use only the logistics and sales data below.

Rules:
- Be short and precise.
- Maximum five bullet points.
- Use exact numbers.
- Do not invent information.
- Do not use internet knowledge.
- Mention the department.
- If unavailable, say:
  "This information is not available
  in the company data."

Question:
{question}

Logistics data:
{logistics_data}

Sales data:
{sales_data}

Answer:
"""

    try:
        response = requests.post(
            "http://127.0.0.1:11434/api/generate",
            json={
                "model": "llama3.2",
                "prompt": prompt,
                "stream": False,
            },
            timeout=120,
        )

        response.raise_for_status()

        return {
            "answer": response.json()
            .get(
                "response",
                "No answer generated.",
            )
            .strip()
        }

    except requests.exceptions.ConnectionError:
        raise HTTPException(
            status_code=503,
            detail=(
                "Ollama is not running. Use: "
                "ollama run llama3.2"
            ),
        )

    except requests.exceptions.Timeout:
        raise HTTPException(
            status_code=504,
            detail="Ollama took too long to respond.",
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error),
        )