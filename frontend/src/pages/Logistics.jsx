import React, { useEffect, useState } from "react";
import { Card } from "primereact/card";
import { Chart } from "primereact/chart";
import { ProgressSpinner } from "primereact/progressspinner";

const API_URL = "http://localhost:8000";

export default function Logistics() {
  const [dashboard, setDashboard] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    loadDashboard();
  }, []);

  async function loadDashboard() {
    try {
      setError("");

      const response = await fetch(
        `${API_URL}/logistics/dashboard`
      );

      if (!response.ok) {
        throw new Error(
          `Backend returned status ${response.status}`
        );
      }

      const result = await response.json();
      setDashboard(result);
    } catch (err) {
      setError(err.message);
    }
  }

  if (error) {
    return (
      <Card className="error-card">
        <h2>Unable to load logistics data</h2>
        <p>{error}</p>

        <p>
          Check that FastAPI is running at:
          <br />
          <code>http://localhost:8000</code>
        </p>

        <button
          className="reload-button"
          onClick={loadDashboard}
        >
          Try again
        </button>
      </Card>
    );
  }

  if (!dashboard) {
    return (
      <div className="loading-container">
        <ProgressSpinner />
        <p>Loading logistics data...</p>
      </div>
    );
  }

  const kpis = [
    ["On-time delivery", dashboard.kpis.on_time_delivery],
    ["Delayed shipments", dashboard.kpis.delayed_shipments],
    ["At-risk shipments", dashboard.kpis.at_risk_shipments],
    ["Open shipments", dashboard.kpis.open_shipments],
    ["Average lead time", dashboard.kpis.average_lead_time],
    ["Total orders", dashboard.kpis.total_orders],
    ["Transport cost", dashboard.kpis.transport_cost],
    ["Low-stock items", dashboard.kpis.low_stock_items],
  ];

  const deliveryStatusData = {
    labels: dashboard.delivery_status.labels,
    datasets: [
      {
        data: dashboard.delivery_status.values,
        backgroundColor: [
          "#16a34a",
          "#f59e0b",
          "#2563eb",
          "#64748b",
          "#dc2626",
        ],
        borderWidth: 0,
      },
    ],
  };

  const inventoryData = {
    labels: dashboard.inventory_status.labels,
    datasets: [
      {
        data: dashboard.inventory_status.values,
        backgroundColor: [
          "#16a34a",
          "#f59e0b",
          "#64748b",
        ],
        borderWidth: 0,
      },
    ],
  };

  const monthlyData = {
    labels: dashboard.monthly_delivery.labels,
    datasets: [
      {
        label: "On-time delivery %",
        data: dashboard.monthly_delivery.on_time,
        borderColor: "#2563eb",
        backgroundColor: "rgba(37, 99, 235, 0.12)",
        fill: true,
        tension: 0.35,
      },
      {
        label: "Delayed delivery %",
        data: dashboard.monthly_delivery.delayed,
        borderColor: "#f97316",
        backgroundColor: "rgba(249, 115, 22, 0.10)",
        fill: true,
        tension: 0.35,
      },
    ],
  };

  const delayReasonsData = {
    labels: dashboard.delay_reasons.labels,
    datasets: [
      {
        label: "Delayed shipments",
        data: dashboard.delay_reasons.values,
        backgroundColor: [
          "#2563eb",
          "#7c3aed",
          "#f59e0b",
          "#ef4444",
          "#14b8a6",
        ],
        borderRadius: 6,
      },
    ],
  };

  const topCustomersData = {
    labels: dashboard.top_delayed_customers.labels,
    datasets: [
      {
        label: "Delayed deliveries",
        data: dashboard.top_delayed_customers.values,
        backgroundColor: "#dc2626",
        borderRadius: 6,
      },
    ],
  };

  const lineOptions = {
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: {
          usePointStyle: true,
        },
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        max: 100,
      },
    },
  };

  const chartOptions = {
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: {
          usePointStyle: true,
        },
      },
    },
  };

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">Operations overview</p>

          <h1>Logistics Intelligence</h1>

          <p className="subtitle">
            Monitor delivery performance, shipment risk,
            inventory and logistics costs.
          </p>
        </div>

        <span className="data-source">
          Live data from logistics folder
        </span>
      </div>

      <div className="kpis logistics-kpis">
        {kpis.map(([label, value]) => (
          <Card key={label} className="kpi-card">
            <small>{label}</small>
            <strong>{value}</strong>
          </Card>
        ))}
      </div>

      <div className="dashboard-grid">
        <Card title="Monthly delivery performance">
          <Chart
            type="line"
            data={monthlyData}
            options={lineOptions}
            className="chart"
          />
        </Card>

        <Card title="Delivery status">
          <Chart
            type="doughnut"
            data={deliveryStatusData}
            options={chartOptions}
            className="chart small-chart"
          />
        </Card>

        <Card title="Main delay reasons">
          <Chart
            type="bar"
            data={delayReasonsData}
            options={{
              ...chartOptions,
              indexAxis: "y",
              scales: {
                x: {
                  beginAtZero: true,
                },
              },
            }}
            className="chart"
          />
        </Card>

        <Card title="Customers with most delays">
          <Chart
            type="bar"
            data={topCustomersData}
            options={{
              ...chartOptions,
              indexAxis: "y",
              scales: {
                x: {
                  beginAtZero: true,
                },
              },
            }}
            className="chart"
          />
        </Card>

        <Card title="Inventory health">
          <Chart
            type="doughnut"
            data={inventoryData}
            options={chartOptions}
            className="chart small-chart"
          />
        </Card>
      </div>

      <Card title="Management insights" className="insights-card">
        <div className="insight-list">
          <div className="insight-item">
            <span className="insight-dot green"></span>
            <p>
              On-time delivery is currently{" "}
              <strong>
                {dashboard.kpis.on_time_delivery}
              </strong>
              .
            </p>
          </div>

          <div className="insight-item">
            <span className="insight-dot orange"></span>
            <p>
              Delayed shipments represent{" "}
              <strong>
                {dashboard.kpis.delayed_shipments}
              </strong>
              .
            </p>
          </div>

          <div className="insight-item">
            <span className="insight-dot blue"></span>
            <p>
              There are{" "}
              <strong>
                {dashboard.kpis.at_risk_shipments}
              </strong>{" "}
              shipments currently in transit.
            </p>
          </div>

          <div className="insight-item">
            <span className="insight-dot red"></span>
            <p>
              <strong>
                {dashboard.kpis.low_stock_items}
              </strong>{" "}
              products are below their reorder level.
            </p>
          </div>
        </div>
      </Card>
    </>
  );
}