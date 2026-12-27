SELECT 'duplicate department and week' AS check_name, count(*) AS violations FROM (SELECT 1 FROM raw_cases GROUP BY week, dept HAVING count(*) > 1)
UNION ALL SELECT 'negative or missing cases', count(*) FROM cases WHERE cases IS NULL OR cases < 0
UNION ALL SELECT 'more than 4 filled weeks', CASE WHEN count(DISTINCT week) > 4 THEN 1 ELSE 0 END FROM cases WHERE filled
UNION ALL SELECT 'week without 10 departments', count(*) FROM (SELECT week FROM feat GROUP BY week HAVING count(*) <> 10)
UNION ALL SELECT 'rain used before it was measured (or over 21 days old)', count(*) FROM (SELECT f.week, max(r.ready) AS d FROM feat f JOIN rain r ON r.dept = f.dept AND r.ready <= f.week GROUP BY ALL) WHERE week - d > 21
UNION ALL SELECT 'next four weeks do not match the cases', count(*) FROM feat a JOIN feat b ON a.dept = b.dept AND b.week = a.week + 28 WHERE abs(a.next4 - b.last4) > 0.01;
