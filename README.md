# Data projects for Haiti and for entrepreneurs

[Version française](README.fr.md)

Eight projects using real public data: six in finance and health on questions Haitian institutions face, and two for entrepreneurs, with Excel and Tableau files. By Mackenson JOSEPH, data analyst. Interactive dashboards and slides: [mack-da.web.app](https://mack-da.web.app/en/portfolio).

![Cholera early warning dashboard](images/haiti-cholera-alert.png)

## Data analysis

| Project | Sector | Main result | Dashboard |
|---|---|---|---|
| [What the gourde does to food prices](01-haiti-food-prices/README.md) | Finance | Food prices rose 4.8-fold between 2015 and 2024 | [View](https://mack-da.web.app/en/projets/haiti-food-prices) |
| [Diaspora transfers and purchasing power](02-haiti-remittances/README.md) | Finance | $5.2 billion received, 31% less purchasing power than in 2022 | [View](https://mack-da.web.app/en/projets/haiti-remittances) |
| [Travel time to the nearest hospital](03-haiti-hospital-access/README.md) | Health | 2.6 million people live over an hour away | [View](https://mack-da.web.app/en/projets/haiti-hospital-access) |
| [Child survival against 18 similar countries](04-haiti-child-survival/README.md) | Health | 73,000 more deaths since 2001 than at their pace | [View](https://mack-da.web.app/en/projets/haiti-child-survival) |

## For entrepreneurs

| Project | Question | Main result | Files | Dashboard |
|---|---|---|---|---|
| [My shop: money and lost customers](07-retail-sales/README.md) | Existing business | 733 regular customers silent for 6 months | [Excel](07-retail-sales/excel/retail-sales.xlsx) · [Tableau](07-retail-sales/tableau/retail-sales.twbx) | [View](https://mack-da.web.app/en/projets/retail-sales) |
| [Where to open a bakery](08-haiti-bakery/README.md) | Before starting | 563 breads a day to break even | [Excel](08-haiti-bakery/excel/haiti-bakery.xlsx) · [Tableau](08-haiti-bakery/tableau/haiti-bakery.twbx) | [View](https://mack-da.web.app/en/projets/haiti-bakery) |

## Data science

| Project | Sector | Main result | Dashboard |
|---|---|---|---|
| [Forecasting inflation](05-haiti-inflation-forecast/README.md) | Finance | Error cut by 21% at one month, no gain from six months on | [View](https://mack-da.web.app/en/projets/haiti-inflation-forecast) |
| [Early warning for cholera surges](06-haiti-cholera-alert/README.md) | Health | 80% of surges caught by watching 5 departments out of 10 | [View](https://mack-da.web.app/en/projets/haiti-cholera-alert) |

## Tools

Python, SQL (DuckDB), pandas, statsmodels, scikit-learn, LightGBM, SciPy, Shapely, D3.js, Excel and Tableau.

## Run a project

Each folder holds its data, SQL, Python code and documentation. For example:

```bash
cd 01-haiti-food-prices
```

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

The script checks data quality, stops if a check fails, then writes its results to `output/`. Those JSON files feed the dashboards.

## Data and licences

Each README lists its sources and their licences. The data stay under the licence of their producers. In particular, the files derived from OpenStreetMap in project 3 are under ODbL. Limits are stated in every project.
