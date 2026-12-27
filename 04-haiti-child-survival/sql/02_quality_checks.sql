SELECT 'duplicate country, year, indicator' AS check_name, count(*) AS violations FROM (SELECT 1 FROM world GROUP BY iso, year, indicator HAVING count(*) > 1)
UNION ALL SELECT 'Haiti: missing year in the mortality series', 25 - count(*) FROM world WHERE iso = 'HTI' AND indicator = 'u5'
UNION ALL SELECT 'peer country with a missing year', count(*) FROM (SELECT iso FROM peers JOIN world USING (iso) WHERE indicator = 'u5' GROUP BY iso HAVING count(*) <> 25)
UNION ALL SELECT 'World Bank and WHO disagree on Haiti (over 0.1)', count(*) FROM world w JOIN who_u5 u USING (year) WHERE w.iso = 'HTI' AND w.indicator = 'u5' AND u.wealth = 'TOTL' AND abs(w.value - u.value) > 0.1
UNION ALL SELECT 'estimate outside its own interval', count(*) FROM who_u5 WHERE value NOT BETWEEN low AND high
UNION ALL SELECT 'causes do not add up to deaths, 2024 (over 1%)', count(*) FROM (SELECT sum(deaths) AS s FROM causes WHERE year = 2024), (SELECT u5 * births_rate * pop / 1e6 AS d FROM wide WHERE iso = 'HTI' AND year = 2024) WHERE abs(s / d - 1) > 0.01
UNION ALL SELECT 'DHS: area missing for an indicator', count(*) FROM (SELECT indicator FROM areas GROUP BY indicator HAVING count(*) <> 11);
