-- Typed staging layer over the WFP market monitor for Haiti.
-- An "item" is a commodity in a given unit: a marmite of maize is never compared with a kilo.
CREATE OR REPLACE TABLE prices AS
SELECT
    date_trunc('month', date)::DATE                       AS month,
    market, admin1, latitude, longitude, commodity, unit,
    commodity || ' | ' || unit                            AS item,
    price_htg, price_usd, ln(price_htg)                   AS lp,
    CASE
        WHEN commodity IN ('Wheat flour (imported)', 'Oil (vegetable, imported)', 'Rice (tchako)',
                           'Rice (imported)', 'Maize meal (imported)', 'Sugar (white)', 'Pasta') THEN 'imported'
        WHEN commodity IN ('Maize meal (local)', 'Rice (local)', 'Beans (black)',
                           'Beans (red)', 'Sorghum') THEN 'local'
    END                                                   AS origin
FROM read_csv('{data}/haiti_market_prices.csv.gz')
WHERE price_htg > 0;

-- Official monthly average rate published by the central bank (BRH).
-- The rate implied by WFP's own HTG and USD columns is not used: it carries a constant 131.7 in
-- several months before 2015 and records the September 2020 appreciation a month late.
CREATE OR REPLACE TABLE fx_clean AS
SELECT month::DATE AS month, htg_per_usd
FROM read_csv('{data}/brh_fx_monthly.csv')
WHERE month >= '2005-01-01' ORDER BY month;

-- Kept only to document the gap between the two rates.
CREATE OR REPLACE TABLE fx_wfp AS
SELECT month, median(price_htg / price_usd) AS htg_per_usd
FROM prices WHERE price_usd >= 2 GROUP BY month ORDER BY month;
