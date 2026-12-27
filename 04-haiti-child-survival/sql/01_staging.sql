CREATE TABLE world AS SELECT * FROM read_csv('{data}/world.csv.gz');
CREATE TABLE who_u5 AS SELECT * FROM read_csv('{data}/who_under_five.csv');
CREATE TABLE causes AS SELECT * FROM read_csv('{data}/who_causes.csv');
-- Grande-Anse and Nippes are also published as one area: keep the two departments only.
CREATE TABLE areas AS SELECT * FROM read_csv('{data}/dhs_2016_areas.csv') WHERE area <> 'Grande-Anse/Nippes';

CREATE TABLE wide AS PIVOT world ON indicator USING first(value) GROUP BY iso, country, year;

-- Countries that looked like Haiti in 2000: similar child mortality, income between half and twice Haiti's.
CREATE TABLE peers AS
SELECT a.iso, a.country, a.u5 AS u5_2000, a.gdp AS gdp_2000
FROM wide a, (SELECT gdp FROM wide WHERE iso = 'HTI' AND year = 2000) h
WHERE a.year = 2000 AND a.iso <> 'HTI' AND a.u5 BETWEEN 75 AND 130 AND a.gdp BETWEEN h.gdp / 2 AND h.gdp * 2 AND a.pop > 1e6;

-- Each peer as an index of its 2000 level, then the median country.
CREATE VIEW peer_path AS
SELECT w.year, median(w.u5 / p.u5_2000) AS ratio, median(w.u5) AS u5
FROM wide w JOIN peers p USING (iso) GROUP BY w.year;

CREATE VIEW latest AS
SELECT iso, indicator, arg_max(value, year) AS value, max(year) AS year FROM world GROUP BY ALL;
