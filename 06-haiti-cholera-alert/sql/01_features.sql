CREATE TABLE dept AS SELECT * FROM read_csv('{data}/departments.csv');
CREATE TABLE raw_cases AS SELECT CAST(week AS DATE) AS week, dept, cases FROM read_csv('{data}/cases.csv');
CREATE TABLE neighbour AS SELECT * FROM (VALUES
  ('Ouest','Sud-Est'),('Ouest','Artibonite'),('Ouest','Centre'),('Ouest','Nippes'),('Nord','Nord-Est'),('Nord','Artibonite'),('Nord','Nord-Ouest'),('Nord','Centre'),
  ('Nord-Est','Centre'),('Artibonite','Nord-Ouest'),('Artibonite','Centre'),('Sud','Grand''Anse'),('Sud','Nippes'),('Grand''Anse','Nippes')) t(a, b);

-- Every Saturday for every department. Four weeks are missing in the source: they take the mean of the weeks around them.
CREATE TABLE cases AS
WITH grid AS (SELECT w.week, d.dept FROM (SELECT CAST(unnest(generate_series(min(week), max(week), INTERVAL 7 DAY)) AS DATE) AS week FROM raw_cases) w, dept d)
SELECT g.week, g.dept, coalesce(c.cases, (lag(c.cases) OVER s + lead(c.cases) OVER s) / 2.0) AS cases, c.cases IS NULL AS filled
FROM grid g LEFT JOIN raw_cases c USING (week, dept) WINDOW s AS (PARTITION BY g.dept ORDER BY g.week);

-- Rain comes in ten-day blocks. A block is used 11 days after it starts, once it is over.
CREATE TABLE rain AS
SELECT CAST(start AS DATE) + 11 AS ready, dept, sum(rain) OVER (s ROWS 2 PRECEDING) AS r30, sum(normal) OVER (s ROWS 2 PRECEDING) AS n30, sum(rain) OVER (s ROWS 5 PRECEDING) AS r60
FROM read_csv('{data}/rain.csv') WINDOW s AS (PARTITION BY dept ORDER BY start);

CREATE TABLE near AS
SELECT c.week, n.a AS dept, sum(c.cases) AS nb FROM (SELECT a, b FROM neighbour UNION ALL SELECT b, a FROM neighbour) n JOIN cases c ON c.dept = n.b GROUP BY ALL;

-- One row per department and week. Columns before next4 only use what was known that week.
CREATE TABLE feat AS
SELECT c.week, c.dept, c.cases,
  sum(c.cases) OVER (w ROWS 3 PRECEDING) AS last4,
  ln(1 + c.cases) AS l0, ln(1 + lag(c.cases, 1) OVER w) AS l1, ln(1 + lag(c.cases, 2) OVER w) AS l2,
  ln(1 + avg(c.cases) OVER (w ROWS 3 PRECEDING)) AS m4, ln(1 + avg(c.cases) OVER (w ROWS 7 PRECEDING)) AS m8,
  ln(1 + avg(c.cases) OVER (w ROWS 25 PRECEDING)) AS m26, ln(1 + avg(c.cases) OVER (w ROWS 51 PRECEDING)) AS m52,
  ln(1 + avg(c.cases) OVER (w ROWS 1 PRECEDING)) - ln(1 + avg(c.cases) OVER (w ROWS BETWEEN 5 PRECEDING AND 2 PRECEDING)) AS growth2,
  ln(1 + avg(c.cases) OVER (w ROWS 3 PRECEDING)) - ln(1 + avg(c.cases) OVER (w ROWS BETWEEN 7 PRECEDING AND 4 PRECEDING)) AS growth4,
  ln(1 + n.nb) AS near0, ln(1 + avg(n.nb) OVER (w ROWS 1 PRECEDING)) - ln(1 + avg(n.nb) OVER (w ROWS BETWEEN 5 PRECEDING AND 2 PRECEDING)) AS near_growth,
  ln(1 + sum(c.cases) OVER (PARTITION BY c.week)) AS national,
  r.r30, ln((r.r30 + 5) / (r.n30 + 5)) AS rain_gap, r.r60,
  sin(2 * pi() * dayofyear(c.week) / 365.25) AS sin1, cos(2 * pi() * dayofyear(c.week) / 365.25) AS cos1,
  CASE WHEN count(*) OVER (w ROWS BETWEEN 1 FOLLOWING AND 4 FOLLOWING) = 4 THEN sum(c.cases) OVER (w ROWS BETWEEN 1 FOLLOWING AND 4 FOLLOWING) END AS next4
FROM cases c JOIN near n USING (week, dept) ASOF JOIN rain r ON r.dept = c.dept AND c.week >= r.ready
WINDOW w AS (PARTITION BY c.dept ORDER BY c.week);
