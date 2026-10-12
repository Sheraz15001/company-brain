import React, { useEffect, useState } from 'react';
import { Chart } from 'primereact/chart';
import './Sales.css';

const API = 'http://localhost:8000/sales/kpis';

const money = value => new Intl.NumberFormat('de-DE', {
  style: 'currency', currency: 'EUR', maximumFractionDigits: 0,
}).format(Number(value) || 0);
const compact = value => `${new Intl.NumberFormat('de-DE', {
  notation: 'compact', maximumFractionDigits: 1,
}).format(Number(value) || 0)} €`;
const count = value => new Intl.NumberFormat('de-DE').format(Number(value) || 0);
const axisMoney = value => `${new Intl.NumberFormat('de-DE', {
  notation: 'compact', maximumFractionDigits: 1,
}).format(value)} €`;
const rows = (report, key) => report?.[key]?.rows || [];

const baseOptions = {
  responsive: true,
  maintainAspectRatio: false,
  animation: { duration: 650 },
  plugins: {
    legend: { display: false },
    tooltip: { backgroundColor: '#132038', padding: 12, cornerRadius: 9 },
  },
};

const revenueOptions = {
  ...baseOptions,
  interaction: { mode: 'index', intersect: false },
  plugins: {
    ...baseOptions.plugins,
    tooltip: {
      ...baseOptions.plugins.tooltip,
      callbacks: { label: context => ` Invoiced: ${money(context.parsed.y)}` },
    },
  },
  scales: {
    x: { grid: { display: false }, ticks: { color: '#66768d', maxRotation: 0 } },
    y: {
      beginAtZero: true,
      border: { display: false },
      grid: { color: '#eaf0f5' },
      ticks: { color: '#66768d', callback: axisMoney },
    },
  },
};

const barOptions = {
  ...baseOptions,
  indexAxis: 'y',
  plugins: {
    ...baseOptions.plugins,
    tooltip: {
      ...baseOptions.plugins.tooltip,
      callbacks: { label: context => ` ${money(context.parsed.x)}` },
    },
  },
  scales: {
    x: {
      beginAtZero: true,
      border: { display: false },
      grid: { color: '#eaf0f5' },
      ticks: { color: '#66768d', callback: axisMoney },
    },
    y: { grid: { display: false }, ticks: { color: '#41536a' } },
  },
};

function Panel({ title, eyebrow, children, className = '' }) {
  return (
    <section className={`sales-panel ${className}`}>
      <div className="sales-panel-head">
        <div><span className="sales-eyebrow">{eyebrow}</span><h2>{title}</h2></div>
      </div>
      {children}
    </section>
  );
}

export default function Sales() {
  const [report, setReport] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [period, setPeriod] = useState(12);
  const [revision, setRevision] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError('');
    fetch(API, { signal: controller.signal })
      .then(async response => {
        const data = await response.json();
        if (!response.ok) throw new Error(data.detail || `API returned ${response.status}`);
        if (!rows(data, 'monthly_invoiced').length) throw new Error('No invoice data found.');
        setReport(data);
      })
      .catch(err => { if (err.name !== 'AbortError') setError(err.message); })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [revision]);

  if (loading) return (
    <div className="sales-page"><div className="sales-state">
      <i className="pi pi-spin pi-spinner" aria-hidden="true" /> Loading sales intelligence…
    </div></div>
  );
  if (error) return (
    <div className="sales-page"><div className="sales-state sales-state-error">
      <i className="pi pi-exclamation-circle" aria-hidden="true" />
      <div><strong>Sales data could not be loaded</strong><p>{error}</p>
        <small>Check that FastAPI is running and that /sales/kpis appears in localhost:8000/docs.</small>
      </div>
      <button type="button" onClick={() => setRevision(x => x + 1)}>Try again</button>
    </div></div>
  );

  const invoices = rows(report, 'monthly_invoiced');
  const latest = invoices[invoices.length - 1];
  const previous = invoices[invoices.length - 2];
  const latestYear = latest.month.slice(0, 4);
  const ytd = invoices.filter(item => item.month.startsWith(latestYear))
    .reduce((sum, item) => sum + Number(item.invoiced_net_eur || 0), 0);
  const change = previous?.invoiced_net_eur
    ? (Number(latest.invoiced_net_eur) / Number(previous.invoiced_net_eur) - 1) * 100
    : null;
  const quotes = Object.fromEntries(rows(report, 'quote_conversion')
    .map(item => [item.status, Number(item.quote_count) || 0]));
  const decided = (quotes.Won || 0) + (quotes.Lost || 0);
  const winRate = decided ? 100 * (quotes.Won || 0) / decided : 0;
  const overdue = rows(report, 'overdue')[0] || {};
  const segments = rows(report, 'segment_sales');
  const customers = rows(report, 'top_customers').slice(0, 6);
  const margins = rows(report, 'product_margin');
  const marginTotal = margins.reduce((sum, item) => sum + Number(item.standard_margin_eur || 0), 0);
  const revenueMonths = invoices.slice(-period);

  const cards = [
    { icon: 'pi pi-wallet', label: 'Invoiced · latest month', value: compact(latest.invoiced_net_eur), detail: latest.month, full: money(latest.invoiced_net_eur), tone: 'blue' },
    { icon: 'pi pi-chart-line', label: `Invoiced · ${latestYear} YTD`, value: compact(ytd), detail: 'Net, from invoices', full: money(ytd), tone: 'teal' },
    { icon: 'pi pi-check-circle', label: 'Quote win rate', value: `${winRate.toFixed(1)}%`, detail: 'Won / (won + lost)', tone: 'violet' },
    { icon: 'pi pi-file-edit', label: 'Open quotes', value: count(quotes.Open), detail: 'Pipeline count', tone: 'amber' },
    { icon: 'pi pi-clock', label: 'Overdue balance', value: compact(overdue.overdue_balance_eur), detail: `${count(overdue.invoice_count)} invoices`, full: money(overdue.overdue_balance_eur), tone: 'coral' },
    { icon: 'pi pi-box', label: 'Standard margin', value: compact(marginTotal), detail: 'Delivered products', full: money(marginTotal), tone: 'indigo' },
  ];

  const revenueData = {
    labels: revenueMonths.map(item => item.month),
    datasets: [{
      label: 'Invoiced net sales',
      data: revenueMonths.map(item => item.invoiced_net_eur),
      borderColor: '#0b8e8a',
      backgroundColor: 'rgba(20, 184, 166, 0.13)',
      pointBackgroundColor: '#0b8e8a',
      pointRadius: 3,
      pointHoverRadius: 6,
      borderWidth: 3,
      fill: true,
      tension: 0.32,
    }],
  };
  const quoteLabels = ['Won', 'Lost', 'Open', 'Expired'];
  const quoteData = {
    labels: quoteLabels,
    datasets: [{
      data: quoteLabels.map(label => quotes[label] || 0),
      backgroundColor: ['#0b8e8a', '#e57d67', '#d3a349', '#a5b3c4'],
      borderWidth: 4,
      borderColor: '#fff',
      hoverOffset: 7,
    }],
  };
  const segmentData = {
    labels: segments.map(item => item.segment),
    datasets: [{ data: segments.map(item => item.invoiced_net_eur), backgroundColor: '#5775d2', borderRadius: 7 }],
  };
  const customerData = {
    labels: customers.map(item => item.customer_name.length > 25
      ? `${item.customer_name.slice(0, 24)}…` : item.customer_name),
    datasets: [{ data: customers.map(item => item.invoiced_net_eur), backgroundColor: '#10a99b', borderRadius: 7 }],
  };
  const marginData = {
    labels: margins.map(item => item.family),
    datasets: [{ data: margins.map(item => item.standard_margin_eur), backgroundColor: '#a487db', borderRadius: 7 }],
  };

  return (
    <div className="sales-page">
      <header className="sales-header">
        <div>
          <span className="sales-eyebrow">COMMERCIAL INTELLIGENCE / DEMO</span>
          <h1>Sales, in focus<span>.</span></h1>
          <p>From booked opportunities to invoiced revenue and customer performance.</p>
        </div>
        <span className="sales-date"><i className="pi pi-calendar" aria-hidden="true" /> Data through {report.monthly_invoiced.as_of}</span>
      </header>

      <div className="sales-feature">
        <div>
          <span className="sales-feature-label">LATEST INVOICED MONTH · {latest.month}</span>
          <strong>{money(latest.invoiced_net_eur)}</strong>
          <p>Net sales from invoice records</p>
        </div>
        <span className={`sales-change ${change == null ? '' : change >= 0 ? 'up' : 'down'}`}>
          {change == null ? 'No prior month' : `${change >= 0 ? '+' : ''}${change.toFixed(1)}% vs prior month`}
        </span>
      </div>

      <div className="sales-kpis">
        {cards.map(card => <div className={`sales-kpi sales-${card.tone}`} key={card.label} title={card.full || undefined}>
          <div className="sales-kpi-icon"><i className={card.icon} aria-hidden="true" /></div>
          <span>{card.label}</span><strong>{card.value}</strong><small>{card.detail}</small>
        </div>)}
      </div>

      <div className="sales-grid">
        <Panel title="Invoiced sales trend" eyebrow="REVENUE MOVEMENT" className="sales-wide">
          <div className="sales-panel-controls" aria-label="Chart period">
            {[6, 12, 24].map(months => <button type="button" key={months}
              className={period === months ? 'active' : ''} onClick={() => setPeriod(months)}>
              {months} months
            </button>)}
          </div>
          <div className="sales-chart sales-chart-tall"><Chart type="line" data={revenueData} options={revenueOptions} /></div>
          <p className="sales-note">Invoice date · Net EUR · Source: invoices</p>
        </Panel>

        <Panel title="Quote outcomes" eyebrow="CONVERSION">
          <div className="sales-doughnut"><Chart type="doughnut" data={quoteData} options={{
            ...baseOptions, cutout: '72%',
            plugins: { ...baseOptions.plugins, tooltip: {
              ...baseOptions.plugins.tooltip,
              callbacks: { label: context => ` ${context.label}: ${count(context.parsed)} quotes` },
            } },
          }} /></div>
          <div className="sales-quote-legend">{quoteLabels.map((label, i) =>
            <div key={label}><span className={`sales-legend-dot sales-dot-${i}`} />{label}<strong>{count(quotes[label])}</strong></div>
          )}</div>
          <p className="sales-note">Win rate excludes open and expired quotes.</p>
        </Panel>

        <Panel title="Sales by segment" eyebrow="CUSTOMER MIX">
          <div className="sales-chart"><Chart type="bar" data={segmentData} options={barOptions} /></div>
          <p className="sales-note">Net invoiced EUR · Sources: invoices + customers</p>
        </Panel>

        <Panel title="Top customers" eyebrow="ACCOUNT PERFORMANCE">
          <div className="sales-chart"><Chart type="bar" data={customerData} options={barOptions} /></div>
          <p className="sales-note">Top 6 by net invoiced EUR · Sources: invoices + customers</p>
        </Panel>

        <Panel title="Standard margin by product family" eyebrow="PRODUCT PERFORMANCE" className="sales-wide">
          <div className="sales-chart"><Chart type="bar" data={marginData} options={barOptions} /></div>
          <p className="sales-note">Delivered orders only · Standard cost basis; excludes freight and overhead.</p>
        </Panel>
      </div>

      <footer className="sales-footer">
        <i className="pi pi-info-circle" aria-hidden="true" /> All company figures are fictional demo data. Revenue shown here means invoiced net sales, not cash collected.
      </footer>
    </div>
  );
}
