# Haiti: spotting cholera surges four weeks ahead

[Version française](README.fr.md) · [Live dashboard and slides](https://mack-da.web.app/en/projets/haiti-cholera-alert)

![Dashboard](../images/haiti-cholera-alert.png)

An early warning model that ranks Haiti's ten departments every week by their risk of a cholera surge, replayed from 2013 to 2018. Could be useful to the health ministry (MSPP / DELR), PAHO, UNICEF, DINEPA and medical NGOs.

## Results

| | Model | Simple rule | At random |
|---|---|---|---|
| Ranking score (AUC) | **0.79** | 0.68 | 0.50 |
| Surges caught, 3 departments watched | **55%** | 49% | 30% |
| Surges caught, 5 departments watched | **80%** | 64% | 50% |

- The gain in score is 0.11 (95% interval: 0.05 to 0.18).
- Below 5% stated risk (one third of the time), a surge follows in 2% of cases. Above 50%, in 46%.
- Rainfall adds nothing once recent cases and season are known (0.79 with or without).
- After hurricane Matthew the model ranked the South, South-East and Grande-Anse on top. All three had a surge. It missed the West.

A surge means that cases over the next four weeks are at least double those of the last four, with at least 20 cases. The simple rule ranks departments by the rise of the last two weeks.

## Run it

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

It takes about ten seconds and writes `output/haiti-cholera-alert.json`. It stops if a check in `sql/02_quality_checks.sql` fails. `prepare.py` rebuilds `data/` from the raw downloads.

## Method

1. `sql/01_features.sql` builds recent cases, trend, neighbouring departments, rain and season with window functions, using only what was measured on the alert date.
2. For each year from 2013 to 2018, LightGBM is trained on previous years only (3,110 predictions in total).
3. Uncertainty comes from resampling 13-week blocks.

## Limits

- The model covers the 2010 to 2019 epidemic. It must be retrained on the one that started in October 2022 before any real use.
- The test assumes cases are known at the end of the week. Reporting delays would shorten the lead time.
- Cases are suspected, not laboratory-confirmed. In 2017 the simple rule did slightly better.

## Data

MSPP suspected cases by week and department, from the R package haitipkg (MIT). WFP rainfall based on CHIRPS, through HDX (CC BY). 2024 population from COD-PS.
