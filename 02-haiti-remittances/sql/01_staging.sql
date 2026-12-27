-- Tidy the BRH workbook export. {data} is the data folder.
CREATE TABLE raw AS SELECT * FROM read_csv('{data}/transfers.csv', types = {{'month': 'DATE'}});

-- One row per flow, month and corridor. Two sheets spell Uruguay differently.
CREATE TABLE corridor AS
SELECT flow, month,
       -- the BRH fiscal year runs from October to September
       year(month) + CASE WHEN month(month) >= 10 THEN 1 ELSE 0 END AS fy,
       CASE label WHEN 'URIGUAY' THEN 'URUGUAY' ELSE label END AS corridor,
       value AS usd
FROM raw
WHERE label NOT IN ('TOTAL', 'MOYENNE') AND label NOT LIKE 'NBRE%';

CREATE TABLE monthly AS
SELECT flow, month, year(month) + CASE WHEN month(month) >= 10 THEN 1 ELSE 0 END AS fy,
       max(value) FILTER (WHERE label = 'TOTAL') AS usd,
       max(value) FILTER (WHERE label LIKE 'NBRE%') AS n,
       max(value) FILTER (WHERE label = 'MOYENNE') AS published_avg
FROM raw GROUP BY ALL;

CREATE TABLE fx  AS SELECT * FROM read_csv('{data}/fx_monthly.csv',  types = {{'month': 'DATE'}});
CREATE TABLE cpi AS SELECT * FROM read_csv('{data}/cpi_monthly.csv', types = {{'month': 'DATE'}});

-- Purchasing power: gourdes received, deflated to the prices of the last month available.
CREATE TABLE power AS
SELECT m.month, m.usd, m.n, f.htg_per_usd AS fx, c.cpi,
       m.usd * f.htg_per_usd * (SELECT arg_max(cpi, cpi.month) FROM cpi WHERE cpi.month <= (SELECT max(month) FROM monthly)) / c.cpi AS real_htg
FROM monthly m JOIN fx f USING (month) JOIN cpi c USING (month)
WHERE m.flow = 'received';
