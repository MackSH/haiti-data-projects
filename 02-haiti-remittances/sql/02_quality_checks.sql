-- Every row must return 0 violations.
SELECT 'corridors add up to the published total (0.1%)' AS check_name, count(*) AS violations FROM (
  SELECT m.usd, sum(c.usd) AS s FROM monthly m JOIN corridor c USING (flow, month) GROUP BY flow, month, m.usd HAVING abs(s / m.usd - 1) > 0.001)
UNION ALL SELECT 'published average equals amount / number (0.1%)', count(*) FROM monthly WHERE flow = 'received' AND abs(usd / n / published_avg - 1) > 0.001
UNION ALL SELECT 'no missing month', datediff('month', min(month), max(month)) + 1 - count(*) FROM monthly WHERE flow = 'received'
UNION ALL SELECT 'no duplicate corridor', count(*) FROM (SELECT 1 FROM corridor GROUP BY flow, month, corridor HAVING count(*) > 1)
UNION ALL SELECT 'price index never falls more than 2% in a month', count(*) FROM (SELECT cpi / lag(cpi) OVER (ORDER BY month) AS r FROM cpi) WHERE r < 0.98
UNION ALL SELECT 'purchasing power covers every month since 2022', datediff('month', DATE '2022-01-01', (SELECT max(month) FROM monthly)) + 1 - count(*) FROM power;
