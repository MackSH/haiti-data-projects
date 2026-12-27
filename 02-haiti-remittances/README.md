# Diaspora: more dollars, less purchasing power

[Version française](README.fr.md) · [Live dashboard and slides](https://mack-da.web.app/en/projets/haiti-remittances)

![Dashboard](../images/haiti-remittances.png)

What does the money sent to Haiti really buy, and how much does it depend on the United States? Could be useful to the central bank (BRH), the finance ministry (MEF), commercial banks and money transfer operators.

## Results

- Haiti received $5.2bn in fiscal year 2025-2026, a record, up 17% in a year.
- Between 2022 and the last 12 months, dollars received rose 58% but total purchasing power fell 31%. An average transfer buys 51% less.
- The United States accounts for 80% of the money, up from 69% in 2017-2018. A 10% fall there means about $419m less a year.
- No visible break after the US 1% tax on cash-funded transfers (January 2026).
- The flat $1.50 fee raises about $43m a year and weighs most on small transfers.

## Run it

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

The script stops if a check in `sql/02_quality_checks.sql` fails. It writes `output/haiti-remittances.json`.

`extract.py` rebuilds the CSV files from the BRH workbook and PDFs, saved in one folder as `tsc.xlsx`, `fx.pdf` and `ipc.pdf`.

## Method

1. Extraction of 10 Excel sheets and 2 PDF tables into tidy tables.
2. Checks: countries add up to the published total in each of the 109 months, and averages match.
3. Purchasing power: gourdes at the official average rate, deflated by the IHSI price index. Both periods are twelve months long, so seasonality cancels out.
4. Exact split of the change into volume, average amount, exchange rate and prices.
5. Seasonality: ratio to a centred twelve-month moving average.

## Limits

The data cover money transfer operators, not cash carried by hand. The calculation assumes conversion at the official rate. Total fees are an estimate (number of transfers times $1.50). The simulator is mechanical and is not a forecast.

## Data

Banque de la République d'Haïti: transfers by country, exchange rate, fee report. IHSI: consumer price index. World Bank: 2024 imports (BM.GSR.GNFS.CD).
