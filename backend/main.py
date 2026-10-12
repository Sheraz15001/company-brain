from pathlib import Path
from typing import Any

import pandas as pd
import requests
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sales_demo_router import router as sales_router


app = FastAPI(title="Company Brain API")
app.include_router(sales_router)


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
# DATA FOLDERS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

LOGISTICS_DIR = DATA_DIR / "logistics"
SALES_DIR = DATA_DIR / "sales"
MANUFACTURING_DIR = DATA_DIR / "manufacturing"


# --------------------------------------------------
# GENERAL HELPERS
# --------------------------------------------------

def clean_value(value: Any) -> Any:
    """Convert pandas values into JSON-compatible values."""
    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            pass

    return value


def read_table(file_path: Path) -> pd.DataFrame:
    """Read CSV or Excel files."""
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    suffix = file_path.suffix.lower()

    if suffix == ".csv":
        return pd.read_csv(
            file_path,
            sep=None,
            engine="python",
            encoding="utf-8-sig",
        )

    if suffix in [".xlsx", ".xls"]:
        return pd.read_excel(file_path)

    raise ValueError(f"Unsupported file type: {suffix}")


def find_file(folder: Path, filename: str) -> Path:
    """Find a file recursively inside a department folder."""
    matches = list(folder.rglob(filename))

    if not matches:
        raise HTTPException(
            status_code=404,
            detail=f"{filename} was not found in {folder}",
        )

    return matches[0]


def read_department_file(
    department: str,
    filename: str,
) -> pd.DataFrame:
    """Read a file from logistics, sales, or manufacturing."""
    department_folder = DATA_DIR / department

    if not department_folder.exists():
        raise HTTPException(
            status_code=404,
            detail=f"Department folder not found: {department}",
        )

    try:
        file_path = find_file(department_folder, filename)
        return read_table(file_path)

    except Exception as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )


def get_all_data_files():
    """List every file inside the complete data folder."""
    if not DATA_DIR.exists():
        return []

    result = []

    for file_path in DATA_DIR.rglob("*"):
        if file_path.is_file():
            relative_path = file_path.relative_to(DATA_DIR)
            parts = relative_path.parts

            department = parts[0] if len(parts) > 1 else "shared"

            result.append(
                {
                    "department": department,
                    "filename": file_path.name,
                    "relative_path": str(relative_path),
                    "extension": file_path.suffix.lower(),
                    "size_bytes": file_path.stat().st_size,
                }
            )

    return result


def create_data_context(max_rows: int = 5):
    """
    Create a small context from all CSV and Excel files.
    This allows the local AI to understand the complete company data folder.
    """
    context = []

    for file_info in get_all_data_files():
        extension = file_info["extension"]

        if extension not in [".csv", ".xlsx", ".xls"]:
            continue

        file_path = DATA_DIR / file_info["relative_path"]

        try:
            dataframe = read_table(file_path)

            preview = dataframe.head(max_rows).where(
                pd.notna(dataframe.head(max_rows)),
                None,
            )

            context.append(
                {
                    "department": file_info["department"],
                    "file": file_info["relative_path"],
                    "columns": dataframe.columns.tolist(),
                    "row_count": int(len(dataframe)),
                    "sample_rows": preview.to_dict(orient="records"),
                }
            )

        except Exception as error:
            context.append(
                {
                    "department": file_info["department"],
                    "file": file_info["relative_path"],
                    "error": str(error),
                }
            )

    return context


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():
    return {
        "message": "Company Brain backend is running",
        "data_folder": str(DATA_DIR),
        "available_files": len(get_all_data_files()),
        "departments": [
            "logistics",
            "sales",
            "manufacturing",
        ],
    }


# --------------------------------------------------
# ALL DATA
# --------------------------------------------------

@app.get("/data/files")
def data_files():
    """Show every file connected to Company Brain."""
    return {
        "data_folder": str(DATA_DIR),
        "files": get_all_data_files(),
    }


@app.get("/data/summary")
def data_summary():
    """Show a summary of all supported data files."""
    return {
        "departments": create_data_context(max_rows=3),
    }


# --------------------------------------------------
# LOGISTICS DASHBOARD
# --------------------------------------------------

@app.get("/logistics/dashboard")
def logistics_dashboard():
    try:
        orders = read_department_file("logistics", "orders.csv")
        deliveries = read_department_file("logistics", "deliveries.csv")
        inventory = read_department_file("logistics", "inventory.csv")
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))

    orders.columns = orders.columns.str.strip()
    deliveries.columns = deliveries.columns.str.strip()
    inventory.columns = inventory.columns.str.strip()

    delivery_status_column = "delivery_status"

    if delivery_status_column not in deliveries.columns:
        raise HTTPException(
            status_code=500,
            detail="deliveries.csv must contain delivery_status",
        )

    deliveries["status_clean"] = (
        deliveries[delivery_status_column]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    delivered = deliveries[
        deliveries["status_clean"] == "delivered"
    ]

    delayed = deliveries[
        deliveries["status_clean"] == "delayed"
    ]

    in_transit = deliveries[
        deliveries["status_clean"].isin(
            ["in transit", "in_transit", "at risk", "at-risk"]
        )
    ]

    if "delay_days" in deliveries.columns:
        delay_days = pd.to_numeric(
            deliveries["delay_days"],
            errors="coerce",
        ).fillna(0)
    else:
        delay_days = pd.Series(0, index=deliveries.index)

    delivered_delay_days = delay_days.loc[delivered.index]

    on_time_count = int((delivered_delay_days <= 0).sum())

    on_time_rate = (
        on_time_count / len(delivered) * 100
        if len(delivered) > 0
        else 0
    )

    delayed_rate = (
        len(delayed) / len(deliveries) * 100
        if len(deliveries) > 0
        else 0
    )

    at_risk_rate = (
        len(in_transit) / len(deliveries) * 100
        if len(deliveries) > 0
        else 0
    )

    if "stock_status" in inventory.columns:
        stock_status = (
            inventory["stock_status"]
            .astype(str)
            .str.strip()
            .str.lower()
        )

        low_stock_count = int(
            stock_status.isin(["low stock", "low_stock", "critical"]).sum()
        )
    else:
        low_stock_count = 0

    if "delay_days" in deliveries.columns:
        average_lead_time = float(
            pd.to_numeric(
                deliveries["delay_days"],
                errors="coerce",
            )
            .fillna(0)
            .mean()
        )
    else:
        average_lead_time = 0

    # Delay reasons
    if "delay_reason" in orders.columns:
        delay_reasons = (
            orders["delay_reason"]
            .fillna("")
            .astype(str)
            .str.strip()
        )

        delay_reasons = delay_reasons[delay_reasons != ""]
        delay_reason_counts = delay_reasons.value_counts().head(5)

        delay_reason_labels = delay_reason_counts.index.tolist()
        delay_reason_values = [
            int(value) for value in delay_reason_counts.tolist()
        ]
    else:
        delay_reason_labels = []
        delay_reason_values = []

    # Delayed customers
    top_customer_labels = []
    top_customer_values = []

    if (
        "order_id" in orders.columns
        and "order_id" in deliveries.columns
        and "customer_id" in orders.columns
    ):
        delayed_orders = deliveries[
            deliveries["status_clean"] == "delayed"
        ]

        delayed_orders = delayed_orders.merge(
            orders[["order_id", "customer_id"]],
            on="order_id",
            how="left",
        )

        try:
            customers = read_department_file(
                "logistics",
                "customers.csv",
            )

            if "customer_id" in customers.columns:
                customer_name_column = (
                    "customer_name"
                    if "customer_name" in customers.columns
                    else "customer_id"
                )

                delayed_orders = delayed_orders.merge(
                    customers[
                        ["customer_id", customer_name_column]
                    ],
                    on="customer_id",
                    how="left",
                )

                customer_counts = (
                    delayed_orders[customer_name_column]
                    .fillna("Unknown customer")
                    .value_counts()
                    .head(5)
                )

                top_customer_labels = customer_counts.index.tolist()
                top_customer_values = [
                    int(value)
                    for value in customer_counts.tolist()
                ]

        except Exception:
            pass

    # Monthly delivery data
    monthly_labels = []
    monthly_on_time = []
    monthly_delayed = []

    date_column = None

    for possible_column in [
        "delivery_date",
        "actual_delivery_date",
        "expected_delivery_date",
        "date",
    ]:
        if possible_column in deliveries.columns:
            date_column = possible_column
            break

    if date_column:
        dates = pd.to_datetime(
            deliveries[date_column],
            errors="coerce",
        )

        monthly_data = deliveries.copy()
        monthly_data["month"] = dates.dt.strftime("%b")

        valid_months = monthly_data.dropna(subset=["month"])

        if not valid_months.empty:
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

            grouped = (
                valid_months.groupby(
                    ["month", "status_clean"]
                )
                .size()
                .unstack(fill_value=0)
            )

            used_months = [
                month for month in month_order
                if month in grouped.index
            ]

            monthly_labels = used_months

            monthly_on_time = [
                int(
                    grouped.loc[month].get("delivered", 0)
                )
                for month in used_months
            ]

            monthly_delayed = [
                int(
                    grouped.loc[month].get("delayed", 0)
                )
                for month in used_months
            ]

    return {
        "kpis": {
            "on_time_delivery": f"{on_time_rate:.1f}%",
            "delayed_shipments": f"{delayed_rate:.1f}%",
            "at_risk_shipments": f"{at_risk_rate:.1f}%",
            "open_shipments": str(len(in_transit)),
            "average_lead_time": f"{average_lead_time:.1f} days",
            "total_orders": f"{len(orders):,}",
            "low_stock_items": str(low_stock_count),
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
                max(len(inventory) - low_stock_count, 0),
            ],
        },
        "delay_reasons": {
            "labels": delay_reason_labels,
            "values": delay_reason_values,
        },
        "top_delayed_customers": {
            "labels": top_customer_labels,
            "values": top_customer_values,
        },
        "monthly_delivery": {
            "labels": monthly_labels,
            "on_time": monthly_on_time,
            "delayed": monthly_delayed,
        },
    }


# --------------------------------------------------
# COMPANY BRAIN AI
# --------------------------------------------------

@app.post("/ask")
def ask_company_brain(payload: dict):
    question = str(payload.get("question", "")).strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Please provide a question.",
        )

    try:
        logistics_data = logistics_dashboard()
    except Exception:
        logistics_data = {
            "message": "Logistics dashboard data unavailable."
        }

    all_company_data = create_data_context(max_rows=5)

    prompt = f"""
You are Company Brain, a local company data analyst.

Answer only using the company data provided below.

Rules:
- Be short and precise.
- Use a maximum of 5 bullet points.
- Use exact numbers when available.
- Do not invent data.
- Do not use general internet knowledge.
- If the answer is not available, say:
  "This information is not available in the company data."
- Mention the relevant department when useful.

Question:
{question}

Logistics dashboard:
{logistics_data}

Company data files:
{all_company_data}

Answer:
"""

    try:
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
        result = response.json()

        return {
            "answer": result.get(
                "response",
                "No answer generated.",
            ).strip()
        }

    except requests.exceptions.ConnectionError:
        raise HTTPException(
            status_code=503,
            detail=(
                "Ollama is not running. Start it with: "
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
            detail=f"AI request failed: {str(error)}",
        )
