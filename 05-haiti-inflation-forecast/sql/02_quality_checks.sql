SELECT 'duplicate series, country, month' AS check_name, count(*) AS violations FROM (SELECT 1 FROM panel GROUP BY series, iso, month HAVING count(*) > 1)
UNION ALL SELECT 'BRH and World Bank disagree (over 0.1%)', count(*) FROM brh_cpi b JOIN world w USING (month), link WHERE w.iso = 'HTI' AND w.series = 'cpi' AND abs(b.value / w.value / k - 1) > 0.001
UNION ALL SELECT 'Haiti: missing month', date_diff('month', min(month), max(month)) + 1 - count(*) FROM panel WHERE iso = 'HTI' AND series = 'cpi'
UNION ALL SELECT 'Haiti: monthly change over 15%', count(*) FROM (SELECT value / lag(value) OVER (ORDER BY month) - 1 AS g FROM panel WHERE iso = 'HTI' AND series = 'cpi') WHERE abs(g) > 0.15
UNION ALL SELECT 'fewer than 150 countries', CASE WHEN count(DISTINCT iso) < 150 THEN 1 ELSE 0 END FROM panel WHERE series = 'cpi';
