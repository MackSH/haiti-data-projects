-- Every row must return 0 violations.
SELECT 'population matches the official 2024 total (0.01%)' AS check_name,
       CASE WHEN abs((SELECT sum(pop) FROM cells) / (SELECT sum(pop2024) FROM communes) - 1) > 1e-4 THEN 1 ELSE 0 END AS violations
UNION ALL SELECT 'every commune has population cells', (SELECT count(*) FROM communes WHERE code NOT IN (SELECT code FROM cells))
UNION ALL SELECT 'faster roads never lengthen a trip', (SELECT count(*) FROM cells WHERE t150 > t100 + 1 OR t100 > t050 + 1)
UNION ALL SELECT 'displaced people attached to a known commune', (SELECT count(*) FROM displaced WHERE code NOT IN (SELECT code FROM communes))
UNION ALL SELECT 'hospital listed twice at the same place', (SELECT count(*) FROM (SELECT 1 FROM facilities WHERE hospital GROUP BY lat, lon, name HAVING count(*) > 1));
