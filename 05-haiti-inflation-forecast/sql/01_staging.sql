CREATE TABLE world AS SELECT series, iso, CAST(month AS DATE) AS month, value FROM read_parquet('{data}/world_monthly.parquet') WHERE value > 0;
CREATE TABLE brh_cpi AS SELECT CAST(month AS DATE) AS month, cpi AS value FROM read_csv('{data}/cpi_monthly.csv');
CREATE TABLE brh_fx AS SELECT CAST(month AS DATE) AS month, htg_per_usd AS value FROM read_csv('{data}/fx_monthly.csv');

-- The World Bank and BRH series are the same index on two bases: one constant factor links them.
CREATE TABLE link AS SELECT median(b.value / w.value) AS k FROM brh_cpi b JOIN world w USING (month) WHERE w.iso = 'HTI' AND w.series = 'cpi';

-- Haiti: World Bank before 2022, BRH after. 1997 has a break in the index, so the series starts in 1998.
CREATE TABLE panel AS
SELECT series, iso, month, value FROM world WHERE iso <> 'HTI'
UNION ALL SELECT 'cpi', 'HTI', month, value * k FROM world, link WHERE iso = 'HTI' AND series = 'cpi' AND month BETWEEN '1998-01-01' AND '2021-12-01'
UNION ALL SELECT 'cpi', 'HTI', month, value FROM brh_cpi
UNION ALL SELECT 'fx', 'HTI', month, value FROM brh_fx;
