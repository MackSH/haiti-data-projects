# Haiti: how long does it take to reach a hospital?

[Version française](README.fr.md) · [Live dashboard and slides](https://mack-da.web.app/en/projets/haiti-hospital-access)

![Dashboard](../images/haiti-hospital-access.png)

Estimated travel time by road from 37,983 inhabited areas to the nearest hospital, and the ten health centres to upgrade first. Could be useful to the health ministry (MSPP), PAHO, UNICEF, IOM and medical NGOs.

## Results

- 78% of people are within one hour of a hospital at best; 2.6 million are not, and 840,000 are beyond two hours.
- Only 39% of the South-East is within one hour, against 91% of the West.
- Upgrading ten existing centres would bring 616,000 more people within one hour. Thiotte and Thomassique are picked in every scenario tested.
- If roads are twice as slow, coverage falls to 58%.
- Without the Mirebalais university hospital, 280,000 people go from 53 to 79 minutes on average.

## Run it

```bash
pip install -r requirements.txt
```

```bash
python run.py
```

`run.py` uses the files in `data/` and writes `output/haiti-hospital-access.json`. It stops if a check in `sql/02_quality_checks.sql` fails.

To rebuild everything from the raw sources (about 80 seconds), save them in one folder with the names listed at the top of `prepare.py`, then:

```bash
python prepare.py <raw folder>
```

`make_map.py` simplifies the commune outlines for the web map.

## Method

1. Hospitals: 64 from the PAHO file and 20 added from OpenStreetMap after review (`data/hospital_additions.csv`). Wrong positions are corrected or dropped with a reason (`data/hospital_fixes.csv`).
2. Travel time: Dijkstra shortest paths on 46,000 km of OpenStreetMap roads and paths, 45 km/h on main roads down to 4 km/h on foot, plus the walk to the first road.
3. Population: 400 m Kontur grid scaled to the official 2024 population of each commune.
4. Sites: greedy selection among 117 health centres, repeated with half speed, 1.5 times the speed and a two-hour limit.

## Limits

- Speeds are assumptions. At half speed, only 2 of the 10 sites stay the same.
- The list describes registered hospitals, not those open today. Mirebalais has been reported closed since April 2025 and the general hospital only partly reopened in December 2026.
- OpenStreetMap mentions hospitals in Thiotte and Belle-Anse that no other source confirms. They are not counted. If the one in Thiotte works, coverage in the South-East would be about 53% instead of 39%.
- Roadblocks, transport costs, quality of care and Dominican hospitals are not taken into account.

## Data

PAHO/WHO health facilities (CC BY). OpenStreetMap contributors, HOT export of December 2026 (ODbL; derived files in `data/` keep that licence). Kontur Population (CC BY). COD-PS and COD-AB, 2024 population and CNIGS boundaries (CC BY-IGO). IOM DTM, round 14, July 2026.
