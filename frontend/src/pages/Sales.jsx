import React, { useEffect, useState } from "react";
import { Chart } from "primereact/chart";
import "./Sales.css";

const API = "http://localhost:8000/sales/kpis";

const money = (value) =>
  new Intl.NumberFormat("de-DE", {
    style: "currency",
    currency: "EUR",
    maximumFractionDigits: 0,
  }).format(Number(value) || 0);

const shortMoney = (value) =>
  `${new Intl.NumberFormat("de-DE", {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(Number(value) || 0)} €`;

const number = (value) =>
  new Intl.NumberFormat("de-DE").format(
    Number(value) || 0
  );

const rows = (data, key) =>
  data?.[key]?.rows || [];

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  animation: {
    duration: 650,
  },
  plugins: {
    legend: {
      display: false,
    },
    tooltip: {
      backgroundColor: "#132038",
      padding: 12,
      cornerRadius: 9,
    },
  },
};

const revenueOptions = {
  ...chartOptions,
  interaction: {
    mode: "index",
    intersect: false,
  },
  scales: {
    x: {
      grid: {
        display: false,
      },
      ticks: {
        color: "#66768d",
      },
    },
    y: {
      beginAtZero: true,
      border: {
        display: false,
      },
      grid: {
        color: "#eaf0f5",
      },
      ticks: {
        color: "#66768d",
        callback: (value) =>
          `${Number(value).toLocaleString(
            "de-DE"
          )} €`,
      },
    },
  },
};

const horizontalBarOptions = {
  ...chartOptions,
  indexAxis: "y",
  scales: {
    x: {
      beginAtZero: true,
      border: {
        display: false,
      },
      grid: {
        color: "#eaf0f5",
      },
      ticks: {
        color: "#66768d",
        callback: (value) =>
          `${Number(value).toLocaleString(
            "de-DE"
          )} €`,
      },
    },
    y: {
      grid: {
        display: false,
      },
      ticks: {
        color: "#41536a",
      },
    },
  },
};

function Panel({ title, eyebrow, children }) {
  return (
    <section className="sales-panel">
      <div className="sales-panel-head">
        <div>
          {eyebrow && (
            <span className="sales-eyebrow">
              {eyebrow}
            </span>
          )}

          <h2>{title}</h2>
        </div>
      </div>

      {children}
    </section>
  );
}

export default function Sales() {
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [period, setPeriod] = useState(12);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    const controller = new AbortController();

    async function loadSalesData() {
      try {
        setLoading(true);
        setError("");

        const response = await fetch(API, {
          signal: controller.signal,
        });

        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            data.detail || "Sales API error"
          );
        }

        if (
          !data.monthly_invoiced ||
          !data.monthly_invoiced.rows?.length
        ) {
          throw new Error(
            "No invoice data was found."
          );
        }

        setReport(data);
      } catch (err) {
        if (err.name !== "AbortError") {
          setError(err.message);
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }

    loadSalesData();

    return () => controller.abort();
  }, [reload]);

  if (loading) {
    return (
      <div className="sales-page">
        <div className="sales-state">
          <i className="pi pi-spin pi-spinner" />
          <span>
            Loading sales intelligence...
          </span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="sales-page">
        <div className="sales-state sales-state-error">
          <i className="pi pi-exclamation-circle" />

          <div>
            <strong>
              Sales data could not be loaded
            </strong>

            <p>{error}</p>

            <small>
              Check that FastAPI is running and open:
              <br />
              http://localhost:8000/sales/kpis
            </small>
          </div>

          <button
            type="button"
            onClick={() => setReload((value) => value + 1)}
          >
            Try again
          </button>
        </div>
      </div>
    );
  }

  const invoices = rows(
    report,
    "monthly_invoiced"
  );

  const segments = rows(
    report,
    "segment_sales"
  );

  const customers = rows(
    report,
    "top_customers"
  ).slice(0, 6);

  const margins = rows(
    report,
    "product_margin"
  );

  const overdue =
    rows(report, "overdue")[0] || {};

  const quoteRows = rows(
    report,
    "quote_conversion"
  );

  const quotes = Object.fromEntries(
    quoteRows.map((item) => [
      item.status,
      Number(item.quote_count) || 0,
    ])
  );

  const latest =
    invoices[invoices.length - 1] || {};

  const previous =
    invoices[invoices.length - 2] || {};

  const latestInvoice =
    Number(latest.invoiced_net_eur) || 0;

  const previousInvoice =
    Number(previous.invoiced_net_eur) || 0;

  const latestInvoiceChange =
    previousInvoice > 0
      ? ((latestInvoice - previousInvoice) /
          previousInvoice) *
        100
      : null;

  const latestYear = latest.month
    ? latest.month.slice(0, 4)
    : "";

  const yearToDate = invoices
    .filter((item) =>
      item.month?.startsWith(latestYear)
    )
    .reduce(
      (sum, item) =>
        sum +
        Number(item.invoiced_net_eur || 0),
      0
    );

  const totalRevenue = invoices.reduce(
    (sum, item) =>
      sum +
      Number(item.invoiced_net_eur || 0),
    0
  );

  const decidedQuotes =
    (quotes.Won || 0) + (quotes.Lost || 0);

  const winRate = decidedQuotes
    ? ((quotes.Won || 0) / decidedQuotes) * 100
    : 0;

  const totalMargin = margins.reduce(
    (sum, item) =>
      sum +
      Number(item.standard_margin_eur || 0),
    0
  );

  const revenueMonths = invoices.slice(-period);

  const cards = [
    {
      icon: "pi pi-wallet",
      label: "Latest invoice",
      value: shortMoney(latestInvoice),
      detail: latest.month
        ? `Invoice month: ${latest.month}`
        : "Latest available month",
      tone: "blue",
    },
    {
      icon: "pi pi-chart-line",
      label: "Year-to-date revenue",
      value: shortMoney(yearToDate),
      detail: `${latestYear} invoiced net sales`,
      tone: "teal",
    },
    {
      icon: "pi pi-chart-bar",
      label: "Total invoiced revenue",
      value: shortMoney(totalRevenue),
      detail: "All invoice periods",
      tone: "indigo",
    },
    {
      icon: "pi pi-check-circle",
      label: "Quote win rate",
      value: `${winRate.toFixed(1)}%`,
      detail: "Won / Won + Lost",
      tone: "violet",
    },
    {
      icon: "pi pi-file-edit",
      label: "Open quotes",
      value: number(quotes.Open),
      detail: "Current pipeline",
      tone: "amber",
    },
    {
      icon: "pi pi-clock",
      label: "Overdue balance",
      value: shortMoney(
        overdue.overdue_balance_eur
      ),
      detail: `${number(
        overdue.invoice_count
      )} invoices`,
      tone: "coral",
    },
    {
      icon: "pi pi-box",
      label: "Standard margin",
      value: shortMoney(totalMargin),
      detail: "Delivered products",
      tone: "indigo",
    },
  ];

  const revenueData = {
    labels: revenueMonths.map(
      (item) => item.month
    ),
    datasets: [
      {
        label: "Invoiced net sales",
        data: revenueMonths.map(
          (item) => item.invoiced_net_eur
        ),
        borderColor: "#0b8e8a",
        backgroundColor:
          "rgba(20, 184, 166, 0.13)",
        pointBackgroundColor: "#0b8e8a",
        pointRadius: 3,
        pointHoverRadius: 6,
        borderWidth: 3,
        fill: true,
        tension: 0.32,
      },
    ],
  };

  const quoteLabels = [
    "Won",
    "Lost",
    "Open",
    "Expired",
  ];

  const quoteData = {
    labels: quoteLabels,
    datasets: [
      {
        data: quoteLabels.map(
          (label) => quotes[label] || 0
        ),
        backgroundColor: [
          "#0b8e8a",
          "#e57d67",
          "#d3a349",
          "#a5b3c4",
        ],
        borderWidth: 4,
        borderColor: "#ffffff",
        hoverOffset: 7,
      },
    ],
  };

  const segmentData = {
    labels: segments.map(
      (item) => item.segment
    ),
    datasets: [
      {
        data: segments.map(
          (item) => item.invoiced_net_eur
        ),
        backgroundColor: "#5775d2",
        borderRadius: 7,
      },
    ],
  };

  const customerData = {
    labels: customers.map((item) => {
      const name = item.customer_name || "";

      return name.length > 25
        ? `${name.slice(0, 24)}…`
        : name;
    }),
    datasets: [
      {
        data: customers.map(
          (item) => item.invoiced_net_eur
        ),
        backgroundColor: "#10a99b",
        borderRadius: 7,
      },
    ],
  };

  const marginData = {
    labels: margins.map(
      (item) => item.family
    ),
    datasets: [
      {
        data: margins.map(
          (item) => item.standard_margin_eur
        ),
        backgroundColor: "#a487db",
        borderRadius: 7,
      },
    ],
  };

  return (
    <div className="sales-page">
      <header className="sales-header">
        <div>
          <span className="sales-eyebrow">
            COMMERCIAL INTELLIGENCE / SALES
          </span>

          <h1>
            Sales intelligence
            <span>.</span>
          </h1>

          <p>
            Revenue, customer performance,
            conversion and product margins.
          </p>
        </div>

        <span className="sales-date">
          <i className="pi pi-calendar" />
          Data through{" "}
          {report.monthly_invoiced?.as_of ||
            "latest available data"}
        </span>
      </header>

      {/* Latest invoice KPI */}
      <div className="sales-feature">
        <div>
          <span className="sales-feature-label">
            LATEST INVOICED MONTH ·{" "}
            {latest.month || "AVAILABLE DATA"}
          </span>

          <strong>
            {money(latestInvoice)}
          </strong>

          <p>
            Net sales from invoice records
          </p>
        </div>

        <span
          className={
            latestInvoiceChange === null
              ? "sales-change"
              : latestInvoiceChange >= 0
              ? "sales-change up"
              : "sales-change down"
          }
        >
          {latestInvoiceChange === null
            ? "No previous month"
            : `${
                latestInvoiceChange >= 0
                  ? "+"
                  : ""
              }${latestInvoiceChange.toFixed(
                1
              )}% vs previous month`}
        </span>
      </div>

      {/* KPI cards */}
      <div className="sales-kpis">
        {cards.map((card) => (
          <div
            className={`sales-kpi sales-${card.tone}`}
            key={card.label}
          >
            <div className="sales-kpi-icon">
              <i className={card.icon} />
            </div>

            <span>{card.label}</span>
            <strong>{card.value}</strong>
            <small>{card.detail}</small>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="sales-grid">
        <Panel
          title="Invoiced sales trend"
          eyebrow="REVENUE MOVEMENT"
        >
          <div
            className="sales-panel-controls"
            aria-label="Chart period"
          >
            {[6, 12, 24].map((months) => (
              <button
                type="button"
                key={months}
                className={
                  period === months
                    ? "active"
                    : ""
                }
                onClick={() =>
                  setPeriod(months)
                }
              >
                {months} months
              </button>
            ))}
          </div>

          <div className="sales-chart sales-chart-tall">
            <Chart
              type="line"
              data={revenueData}
              options={revenueOptions}
            />
          </div>

          <p className="sales-note">
            Invoice date · Net EUR · Source:
            invoices
          </p>
        </Panel>

        <Panel
          title="Quote outcomes"
          eyebrow="CONVERSION"
        >
          <div className="sales-doughnut">
            <Chart
              type="doughnut"
              data={quoteData}
              options={{
                ...chartOptions,
                cutout: "72%",
              }}
            />
          </div>

          <div className="sales-quote-legend">
            {quoteLabels.map((label, index) => (
              <div key={label}>
                <span
                  className={`sales-legend-dot sales-dot-${index}`}
                />
                {label}
                <strong>
                  {number(quotes[label])}
                </strong>
              </div>
            ))}
          </div>

          <p className="sales-note">
            Win rate excludes open and expired
            quotes.
          </p>
        </Panel>

        <Panel
          title="Sales by segment"
          eyebrow="CUSTOMER MIX"
        >
          <div className="sales-chart">
            <Chart
              type="bar"
              data={segmentData}
              options={horizontalBarOptions}
            />
          </div>

          <p className="sales-note">
            Net invoiced EUR · Sources: invoices
            and customers
          </p>
        </Panel>

        <Panel
          title="Top customers"
          eyebrow="ACCOUNT PERFORMANCE"
        >
          <div className="sales-chart">
            <Chart
              type="bar"
              data={customerData}
              options={horizontalBarOptions}
            />
          </div>

          <p className="sales-note">
            Top six customers by net invoiced EUR
          </p>
        </Panel>

        <Panel
          title="Standard margin by product family"
          eyebrow="PRODUCT PERFORMANCE"
        >
          <div className="sales-chart">
            <Chart
              type="bar"
              data={marginData}
              options={horizontalBarOptions}
            />
          </div>

          <p className="sales-note">
            Delivered orders only. Excludes freight
            and overhead.
          </p>
        </Panel>
      </div>

      <footer className="sales-footer">
        <i className="pi pi-info-circle" />{" "}
        All company figures are fictional demo
        data. Revenue means invoiced net sales,
        not cash collected.
      </footer>
    </div>
  );
}