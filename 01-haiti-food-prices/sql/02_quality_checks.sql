-- Each row must return 0 violations; run.py stops otherwise.
SELECT 'duplicate market-item-month' AS check_name,
       (SELECT count(*) FROM (SELECT 1 FROM prices GROUP BY month, market, item HAVING count(*) > 1)) AS violations
UNION ALL
SELECT 'historical price above 4x or below 1/4 of national median',
       (SELECT count(*) FROM prices p
        JOIN (SELECT month, item, median(price_htg) med FROM prices GROUP BY 1, 2) m USING (month, item)
        WHERE p.month < '2025-01-01' AND (price_htg / med > 4 OR price_htg / med < 0.25))
UNION ALL
SELECT 'BRH annual average vs World Bank official rate: over 3%',
       (SELECT count(*) FROM (SELECT year(month) y, avg(htg_per_usd) f FROM fx_clean WHERE month < '2025-01-01' GROUP BY 1) a
        JOIN read_csv('{data}/official_fx_annual.csv') o ON o.year = a.y
        WHERE abs(f / o.htg_per_usd - 1) > 0.03)
UNION ALL
SELECT 'missing month in the exchange rate, 2005-2024',
       (SELECT 240 - count(*) FROM fx_clean WHERE month BETWEEN '2005-01-01' AND '2024-12-01')
