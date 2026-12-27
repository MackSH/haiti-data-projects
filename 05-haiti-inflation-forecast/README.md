# Haiti: forecasting inflation, and knowing when to doubt

[Version française](README.fr.md) · [Live dashboard and slides](https://mack-da.web.app/en/projets/haiti-inflation-forecast)

![Dashboard](../images/haiti-inflation-forecast.png)

A global model trained on 172 countries forecasts Haitian inflation 1 to 12 months ahead, with a strict backtest since 2016. Could be useful to the central bank (BRH), the finance ministry (MEF), the statistics office (IHSI) and companies.

## Results

| Average error, points of inflation (Haiti, 2016 to 2026) | 1 month | 3 months | 6 months | 12 months |
|---|---|---|---|---|
| Global model (LightGBM) | **0.76** | **2.34** | 4.63 | 8.79 |
| Simple method (last-12-month pace goes on) | 0.96 | 2.58 | 4.69 | **8.25** |
| Autoregressive | 0.81 | 2.54 | 4.74 | 8.55 |
| SARIMA | 0.86 | 2.54 | 5.06 | 9.68 |

- Only the one-month gain over the simple method is statistically established (p = 0.04).
- In 94 other countries with inflation of 10 to 60%, the model cuts the error by 15 to 27% at every horizon.
- Forecast: about 20% in February and March 2027, then 16% in November 2027 (80% range: 8 to 25%).
- A 10% rise in the dollar adds about 2.3 points to prices within six months (95% interval: 0.9 to 3.7).

## Run it

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

It takes about one minute on 4 cores and writes `output/haiti-inflation-forecast.json`. It stops if a check in `sql/02_quality_checks.sql` fails. `python extract.py` downloads fresh world data.

## Method

1. `sql/01_staging.sql` links the World Bank and BRH price series of Haiti, which are the same index up to a constant factor.
2. `model.py`: one LightGBM quantile model per horizon. Every feature is centred on the last-12-month pace and divided by the country's own volatility.
3. Backtest: the model is retrained every January on earlier data only, then applied to each month of the year. Settings were not tuned on Haiti.
4. Dollar effect: distributed-lag regression on Haiti, 1998 to 2026, HAC standard errors.

## Limits

- At 12 months the 80% range held the true value only 60% of the time in Haiti, and surprises are mostly upward.
- No method tested saw the 2022 peak coming. Pump prices, insecurity and political decisions are not in the model.
- The backtest uses today's series, not their first release.

## Data

BRH and IHSI consumer price index and exchange rate. World Bank, Global Economic Monitor (CC BY 4.0).
