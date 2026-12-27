-- Input tables registered by run.py: cells (code, pop, t050, t100, t150: minutes to the nearest hospital
-- when driving speeds are multiplied by 0.5, 1 and 1.5), communes, displaced.
CREATE TABLE long AS
UNPIVOT cells ON t050, t100, t150 INTO NAME speed VALUE minutes;

CREATE TABLE commune_access AS
SELECT c.code, c.commune, c.dept, l.speed, sum(l.pop) AS pop,
       100 * sum(l.pop) FILTER (WHERE minutes <= 60)  / sum(l.pop) AS within60,
       100 * sum(l.pop) FILTER (WHERE minutes <= 120) / sum(l.pop) AS within120,
       coalesce(sum(l.pop) FILTER (WHERE minutes > 60), 0) AS beyond60,
       coalesce(any_value(d.idps), 0) AS idps
FROM long l JOIN communes c USING (code) LEFT JOIN displaced d USING (code)
GROUP BY ALL;

CREATE TABLE department_access AS
SELECT dept, speed, sum(pop) AS pop, sum(beyond60) AS beyond60,
       100 * (1 - sum(beyond60) / sum(pop)) AS within60,
       sum(pop * coalesce(within120, 0)) / sum(pop) AS within120
FROM commune_access GROUP BY ALL;

-- Share of the population by travel time, in steps of 10 minutes.
CREATE TABLE curve AS
SELECT speed, m.minutes, 100 * sum(pop) FILTER (WHERE long.minutes <= m.minutes) / sum(pop) AS share
FROM long, (SELECT unnest(range(0, 250, 10)) AS minutes) m GROUP BY ALL;
