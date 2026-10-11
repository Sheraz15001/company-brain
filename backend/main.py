from pathlib import Path

import pandas as pd
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Company Brain API")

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

# Project root:
# C:\Users\shera\Documents\AI Brain\company-brain-complete
BASE_DIR = Path(__file__).resolve().parent.parent

# Data folder:
# C:\Users\shera\Documents\AI Brain\company-brain-complete\data\logistics
LOGISTICS_DIR = BASE_DIR / "data" / "logistics"


def read_csv(filename: str) -> pd.DataFrame:
    file_path = LOGISTICS_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    return pd.read_csv(
        file_path,
        sep=None,
        engine="python",
        encoding="utf-8-sig",
    )


def calculate_dashboard():
    orders = read_csv("orders.csv")
    deliveries = read_csv("deliveries.csv")
    inventory = read_csv("inventory.csv")
    customers = read_csv("customers.csv")

    orders["order_status"] = orders["order_status"].astype(str).str.strip()
    deliveries["delivery_status"] = (
        deliveries["delivery_status"].astype(str).str.strip()
    )
    inventory["stock_status"] = (
        inventory["stock_status"].astype(str).str.strip()
    )

    orders["quantity"] = pd.to_numeric(
        orders["quantity"], errors="coerce"
    ).fillna(0)

    orders["unit_price"] = pd.to_numeric(
        orders["unit_price"], errors="coerce"
    ).fillna(0)

    deliveries["delay_days"] = pd.to_numeric(
        deliveries["delay_days"], errors="coerce"
    ).fillna(0)

    deliveries["shipping_cost"] = pd.to_numeric(
        deliveries["shipping_cost"], errors="coerce"
    ).fillna(0)

    total_orders = len(orders)
    total_deliveries = len(deliveries)

    delivered = deliveries[
        deliveries["delivery_status"].str.lower() == "delivered"
    ]

    delayed = deliveries[
        deliveries["delivery_status"].str.lower() == "delayed"
    ]

    in_transit = deliveries[
        deliveries["delivery_status"].str.lower() == "in transit"
    ]

    cancelled = deliveries[
        deliveries["delivery_status"].str.lower() == "cancelled"
    ]

    returned = deliveries[
        deliveries["delivery_status"].str.lower() == "returned"
    ]

    on_time_deliveries = delivered[
        delivered["delay_days"] <= 0
    ]

    on_time_rate = (
        len(on_time_deliveries) / len(delivered) * 100
        if len(delivered) > 0
        else 0
    )

    delayed_rate = (
        len(delayed) / total_deliveries * 100
        if total_deliveries > 0
        else 0
    )

    average_delay = (
        delayed["delay_days"].mean()
        if len(delayed) > 0
        else 0
    )

    average_lead_time = deliveries["delay_days"].mean()

    low_stock = inventory[
        inventory["stock_status"].str.lower() == "low stock"
    ]

    overstock = inventory[
        inventory["stock_status"].str.lower() == "overstock"
    ]

    healthy_stock = inventory[
        inventory["stock_status"].str.lower() == "healthy"
    ]

    total_revenue = (
        orders["quantity"] * orders["unit_price"]
    ).sum()

    total_transport_cost = deliveries["shipping_cost"].sum()

    # Delay reasons
    delayed_orders = orders[
        orders["delay_reason"]
        .fillna("")
        .astype(str)
        .str.strip()
        != ""
    ]

    delay_reasons = (
        delayed_orders["delay_reason"]
        .value_counts()
        .head(5)
    )

    # Delayed customers
    delayed_customer_data = (
        orders.merge(
            deliveries[["order_id", "delivery_status"]],
            on="order_id",
            how="left",
        )
        .merge(
            customers[["customer_id", "customer_name"]],
            on="customer_id",
            how="left",
        )
    )

    delayed_customer_data = delayed_customer_data[
        delayed_customer_data["delivery_status"]
        .astype(str)
        .str.lower()
        == "delayed"
    ]

    top_delayed_customers = (
        delayed_customer_data["customer_name"]
        .value_counts()
        .head(5)
    )

    # Monthly delivery data
    deliveries["planned_delivery_date"] = pd.to_datetime(
        deliveries["planned_delivery_date"],
        errors="coerce",
    )

    deliveries["month"] = deliveries[
        "planned_delivery_date"
    ].dt.strftime("%b")

    deliveries["is_on_time"] = (
        deliveries["delivery_status"].str.lower().eq("delivered")
        & deliveries["delay_days"].le(0)
    )

    deliveries["is_delayed"] = (
        deliveries["delivery_status"].str.lower().eq("delayed")
    )

    month_order = [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    ]

    monthly = (
        deliveries.groupby("month")
        .agg(
            total=("delivery_id", "count"),
            on_time=("is_on_time", "sum"),
            delayed=("is_delayed", "sum"),
            average_delay=("delay_days", "mean"),
        )
        .reindex(month_order)
        .fillna(0)
    )

    monthly_on_time = (
        monthly["on_time"]
        .div(monthly["total"].replace(0, 1))
        .mul(100)
        .round(1)
        .tolist()
    )

    monthly_delayed = (
        monthly["delayed"]
        .div(monthly["total"].replace(0, 1))
        .mul(100)
        .round(1)
        .tolist()
    )

    return {
        "kpis": {
            "on_time_delivery": f"{on_time_rate:.1f}%",
            "delayed_shipments": f"{delayed_rate:.1f}%",
            "at_risk_shipments": str(len(in_transit)),
            "open_shipments": str(len(in_transit) + len(delayed)),
            "average_lead_time": f"{average_lead_time:.1f} days",
            "average_delay": f"{average_delay:.1f} days",
            "total_orders": f"{total_orders:,}",
            "total_revenue": f"€{total_revenue:,.0f}",
            "transport_cost": f"€{total_transport_cost:,.0f}",
            "low_stock_items": str(len(low_stock)),
            "overstock_items": str(len(overstock)),
            "cancelled_orders": str(len(cancelled)),
            "returned_orders": str(len(returned)),
        },

        "delivery_status": {
            "labels": [
                "On time",
                "Delayed",
                "In transit",
                "Cancelled",
                "Returned",
            ],
            "values": [
                len(on_time_deliveries),
                len(delayed),
                len(in_transit),
                len(cancelled),
                len(returned),
            ],
        },

        "inventory_status": {
            "labels": [
                "Healthy",
                "Low stock",
                "Overstock",
            ],
            "values": [
                len(healthy_stock),
                len(low_stock),
                len(overstock),
            ],
        },

        "delay_reasons": {
            "labels": delay_reasons.index.tolist(),
            "values": delay_reasons.tolist(),
        },

        "top_delayed_customers": {
            "labels": top_delayed_customers.index.tolist(),
            "values": top_delayed_customers.tolist(),
        },

        "monthly_delivery": {
            "labels": month_order,
            "on_time": monthly_on_time,
            "delayed": monthly_delayed,
        },

        "data_source": str(LOGISTICS_DIR),
    }


@app.get("/")
def home():
    return {
        "message": "Company Brain backend is running",
        "data_folder": str(LOGISTICS_DIR),
    }


@app.get("/logistics/dashboard")
def logistics_dashboard():
    try:
        return calculate_dashboard()

    except FileNotFoundError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Dashboard error: {error}",
        )


@app.post("/ask")
def ask_company_brain(payload: dict):
    question = payload.get("question", "").strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty.",
        )

    try:
        dashboard = calculate_dashboard()

        prompt = f"""
You are Company Brain, a concise logistics analyst.

Use only the company data below.

Rules:
- Answer in maximum 5 short bullet points.
- Give the direct answer first.
- Use exact numbers.
- Do not give general theory.
- Do not invent information.
- If the data is unavailable, say:
  This information is not available in the uploaded data.

Company logistics data:
{dashboard}

Question:
{question}

Answer:
"""

        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3.2",
                "prompt": prompt,
                "stream": False,
            },
            timeout=120,
        )

        response.raise_for_status()

        return {
            "answer": response.json().get(
                "response",
                "No answer generated.",
            )
        }

    except requests.exceptions.ConnectionError:
        raise HTTPException(
            status_code=503,
            detail="Ollama is not running.",
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"AI error: {error}",
        )