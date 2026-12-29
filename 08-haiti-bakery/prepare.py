"""Builds the three small input tables from the public files.

Usage: python prepare.py <folder with the HDX downloads>
  hti_admpop_2024.xlsx           population by commune (OCHA COD-PS, CC BY 3.0 IGO)
  points_of_interest.geojson     OpenStreetMap points of interest, HOTOSM export (ODbL)
The market prices are the WFP file already used by project 1.
"""
import json
import shutil
import sys
from pathlib import Path

import pandas as pd
from shapely.geometry import Point, shape
from shapely.strtree import STRtree

HERE = Path(__file__).resolve().parent
src = Path(sys.argv[1])

pop = pd.read_excel(src / "hti_admpop_2024.xlsx", sheet_name="hti_admpop_adm2_2024")
pop[["ADM2_PCODE", "ADM2_FR", "ADM1_FR", "T_TL"]].set_axis(["code", "commune", "department", "population"], axis=1).to_csv(HERE / "data/population.csv", index=False)

communes = json.loads((HERE / "data/communes.geojson").read_text())["features"]
tree = STRtree([shape(f["geometry"]) for f in communes])
rows = []
for f in json.loads((src / "points_of_interest.geojson").read_text())["features"]:
    g = shape(f["geometry"])
    p = g if isinstance(g, Point) else g.representative_point()
    hit = tree.query(p, predicate="intersects")
    if len(hit):
        t = f["properties"]
        kind = "bakery" if t.get("shop") in ("bakery", "pastry") or t.get("craft") == "bakery" else "other"
        rows.append((communes[hit[0]]["properties"]["code"], kind, round(p.y, 5), round(p.x, 5)))
pd.DataFrame(rows, columns=["code", "kind", "lat", "lon"]).to_csv(HERE / "data/points.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
shutil.copy(HERE.parent / "01-haiti-food-prices/data/haiti_market_prices.csv.gz", HERE / "data/prices.csv.gz")
print(len(pop), "communes,", len(rows), "points,", sum(r[1] == "bakery" for r in rows), "bakeries")
