# Before I start: where to open a bakery in Haiti?

[Version française](README.fr.md) · [Online dashboard and slides](https://mack-da.web.app/en/projets/haiti-bakery)

![Dashboard](../images/haiti-bakery.png)

Someone wants to open a bakery: where is demand greatest, what does a bread cost to make, how many must be sold a day? This study could be useful to founders, microfinance institutions and incubators.

## Results

- Flour is 82% of ingredient cost.
- The ingredients of one bread cost from HTG 9.6 (Saint-Raphaël) to HTG 20 (Anse-à-Pîtres).
- With the starting assumptions, 563 breads a day are needed to cover costs.
- Arcahaie, Léogâne and Tabarre have the most people per listed bakery (Arcahaie has none listed: probably a gap in the map).
- Imported flour has risen by up to 161% in a year.

## Files to open

- **Excel**: [`excel/haiti-bakery.xlsx`](excel/haiti-bakery.xlsx), with formulas, charts, recommendations and a simulator (yellow cells can be changed). The workbook is in French.
- **Tableau**: [`tableau/haiti-bakery.twbx`](tableau/haiti-bakery.twbx), a ready-to-open dashboard (in French).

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

Bread cost from an assumed recipe and 2026 median prices on 44 markets; each commune is matched to the closest market; ranking of communes of at least 100,000 people that are mapped well enough. `run.py` checks the data and writes `output/haiti-bakery.json`; `excel.py` builds the workbook. `prepare.py` rebuilds the `data/` tables from the public files.

## Limits

OpenStreetMap lists only 254 bakeries: real competition, above all informal, is far higher. Recipe, selling price, costs, investment and yeast price are assumptions. The ranking says where to go and look, not where to invest.

## Data

WFP Global Food Prices, CC BY 3.0 IGO. OCHA, 2024 population by commune, CC BY 3.0 IGO. Commune boundaries: OCHA. © OpenStreetMap contributors (HOTOSM export), ODbL: `data/points.csv.gz` is under this licence.
