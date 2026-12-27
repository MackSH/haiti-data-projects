# Haiti: what the gourde does to the price of a meal

[Version française](README.fr.md) · [Live dashboard and slides](https://mack-da.web.app/en/projets/haiti-food-prices)

![Dashboard](../images/haiti-food-prices.png)

How much of an exchange-rate move reaches food prices in Haiti, how quickly, and where does the same food cost more? Could be useful to the central bank (BRH), the finance ministry (MEF) and food-security agencies (CNSA, WFP).

## Results

- Food prices rose 4.8-fold between 2015 and 2024, the dollar 2.6-fold. In dollars, food costs 86% more than in 2015.
- Pass-through is 35% in the same month and 67% after three months (95% interval: 51 to 83%).
- The price drop of late 2020 (−25%) had vanished by December 2021.
- In 2026, border and island markets pay 13 to 18% more than the average of 59 markets.
- The effect of the southern road blockade (June 2021) is +4.4% and not statistically established (p = 0.16).

## Run it

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

The script stops if a check in `sql/02_quality_checks.sql` fails. It writes `output/haiti-food-prices.json`.

## Method

1. `sql/01_staging.sql`: typing, local/imported classification, official monthly exchange rate from the BRH. The rate implied by the WFP data is not used: it is off by more than 25% in 9 months and records the 2020 appreciation a month late.
2. Time-product-dummy price index, so missing products and local units do not bias the trend.
3. Distributed-lag regression for pass-through, 2016 to 2024, errors clustered by month.
4. Difference-in-differences with a permutation test for the road blockade.

## Limits

The index covers 12 equally weighted staples and does not replace the official CPI. Without the 2020 shock, three-month pass-through is 79%, with a wide interval (44 to 114%). The 2026 records use other units and are only used to compare places.

## Data

WFP Global Food Prices, CC BY 3.0 IGO (Haiti extract, 18,663 records). Banque de la République d'Haïti, monthly average exchange rate. World Bank, official exchange rate (PA.NUS.FCRF), CC BY 4.0.
