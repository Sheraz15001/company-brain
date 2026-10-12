-- Run with sqlite3 data/company_brain_sales.sqlite < example_queries.sql
-- All company data is fictional. Amounts in EUR; date cut-off 2026-09-30.

SELECT substr(invoice_date,1,7) AS month,
       ROUND(SUM(net_eur),2) AS invoiced_net_eur
FROM invoices GROUP BY month ORDER BY month;

SELECT SUM(status='Won') AS won,
       SUM(status='Lost') AS lost,
       ROUND(100.0*SUM(status='Won')/NULLIF(SUM(status IN ('Won','Lost')),0),1) AS win_rate_pct
FROM quotes;

SELECT c.segment, ROUND(SUM(i.net_eur),2) AS invoiced_net_eur
FROM invoices i JOIN customers c ON i.customer_id=c.customer_id
GROUP BY c.segment ORDER BY invoiced_net_eur DESC;

SELECT ROUND(SUM(balance_eur),2) AS overdue_balance_eur
FROM invoices WHERE status_asof_2026_09_30='Overdue';

SELECT ROUND(100.0*SUM(on_time)/COUNT(*),1) AS on_time_pct
FROM shipments;

SELECT p.family, ROUND(SUM(ol.line_net_eur-ol.line_standard_cost_eur),2) AS standard_margin_eur
FROM order_lines ol JOIN orders o ON ol.order_id=o.order_id
JOIN products p ON ol.sku=p.sku
WHERE o.status='Delivered'
GROUP BY p.family ORDER BY standard_margin_eur DESC;
