# My shop: where does the money come from, and which customers am I losing?

[Version française](README.fr.md) · [Online dashboard and slides](https://mack-da.web.app/en/projets/retail-sales)

![Dashboard](../images/retail-sales.png)

A shop owner sees sales stall and wants to know what carries them, who is leaving and what to stock. No Haitian shop publishes its sales, so this study uses those of a British online retailer. The method could be useful to any business that records its sales.

## Results

- Sales grew by only 1.6% from one year to the next.
- 22% of products and 24% of identified customers make 80% of sales.
- 733 regular customers have not ordered for 6 months; they were worth £1.25 million the year before.
- Of the 100 best sellers of one autumn, 53 stay in the top 100 the next.
- 38% of yearly sales happen from September to November.

## Files to open

- **Excel**: [`excel/retail-sales.xlsx`](excel/retail-sales.xlsx), with formulas, charts, recommendations and a simulator (yellow cells can be changed). The workbook is in French.
- **Tableau**: [`tableau/retail-sales.twbx`](tableau/retail-sales.twbx), a ready-to-open dashboard (in French).

## Run it

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

```bash
python excel.py
```

## Method

Cleaning (duplicated days, fees and adjustments, orders cancelled in full), segments by recency, frequency and value, cohorts by month of first order, a next-season test. `run.py` checks the data and writes `output/retail-sales.json`; `excel.py` builds the workbook. `prepare.py` rebuilds `data/sales.csv.gz` from the original file.

## Limits

This is not a Haitian shop and the data dates from 2009 to 2011. The file holds no costs or margins: the simulator's margin is an assumption.

## Data

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (Daqing Chen), 1,067,371 invoice lines, CC BY 4.0.
