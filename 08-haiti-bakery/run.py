"""Where to open a bakery in Haiti, and how many breads a day pay the bills?

Usage: python run.py        (reads ./data, writes ../output/haiti-bakery.json)
"""
import json
import math
from pathlib import Path

import pandas as pd
from shapely.geometry import shape

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output/haiti-bakery.json"

# Working assumptions. They are not data: an entrepreneur replaces them with their own.
RECIPE = {"flour_kg": 5.0, "sugar_kg": 0.30, "salt_kg": 0.10, "oil_l": 0.25, "yeast_kg": 0.07}   # 100 small breads
ASSUME = {"yeast_htg_kg": 800, "price_htg": 25, "days": 26, "investment": 750000,
          "fixed": {"rent": 30000, "salaries": 90000, "energy": 55000, "other": 20000}}
LITRES_PER_GALLON = 3.785
MIN_POP, MIN_MAPPED = 100_000, 20      # enough people, and mapped well enough to say something (points per 10,000 people)
ITEMS = {"Wheat flour": "flour", "Sugar": "sugar", "Salt": "salt", "Oil (vegetable)": "oil"}


def batch_cost(p):
    """Ingredient cost of 100 breads at the prices of one market."""
    return (RECIPE["flour_kg"] * p["flour"] + RECIPE["sugar_kg"] * p["sugar"] + RECIPE["salt_kg"] * p["salt"]
            + RECIPE["oil_l"] * p["oil"] / LITRES_PER_GALLON + RECIPE["yeast_kg"] * ASSUME["yeast_htg_kg"])


def km(a, b):
    la, lo, lb, lp = map(math.radians, (*a, *b))
    return 12742 * math.asin(math.sqrt(math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin((lp - lo) / 2) ** 2))


def breakeven(unit_cost, price=ASSUME["price_htg"], fixed=None):
    fixed = fixed or sum(ASSUME["fixed"].values())
    margin = price - unit_cost
    return math.ceil(fixed / ASSUME["days"] / margin) if margin > 0 else None


def main():
    prices = pd.read_csv(HERE / "data/prices.csv.gz", parse_dates=["date"])
    now = prices[(prices.date >= "2026-01-01") & prices.commodity.isin(ITEMS)]
    assert set(now[now.commodity == "Oil (vegetable)"].unit) == {"Gallon"} and set(now[now.commodity == "Wheat flour"].unit) == {"KG"}
    m = now.groupby(["market", "commodity"]).price_htg.median().unstack().rename(columns=ITEMS).dropna()
    m = m.join(now.groupby("market")[["latitude", "longitude"]].first())
    m["batch"] = m.apply(batch_cost, axis=1)
    m["unit"] = m.batch / 100

    pop = pd.read_csv(HERE / "data/population.csv")
    pts = pd.read_csv(HERE / "data/points.csv.gz")
    geo = json.loads((HERE / "data/communes.geojson").read_text())["features"]
    centre = {f["properties"]["code"]: (lambda p: (p.y, p.x))(shape(f["geometry"]).representative_point()) for f in geo}
    bakeries, mapped = pts[pts.kind == "bakery"].code.value_counts(), pts.code.value_counts()
    rows = []
    for r in pop.itertuples():
        name, dist = min(((n, km(centre[r.code], (x.latitude, x.longitude))) for n, x in m.iterrows()), key=lambda t: t[1])
        b, total = int(bakeries.get(r.code, 0)), int(mapped.get(r.code, 0))
        density = 1e4 * total / r.population
        rows.append({"code": r.code, "commune": r.commune, "dept": r.department, "pop": int(r.population), "bakeries": b,
                     "per_bakery": round(r.population / (b + 1)), "mapped": round(density, 1),
                     "status": "small" if r.population < MIN_POP else ("thin" if density < MIN_MAPPED else "ok"),
                     "market": name, "market_km": round(dist), "flour": round(float(m.loc[name, "flour"]), 1),
                     "unit": round(float(m.loc[name, "unit"]), 2), "breakeven": breakeven(float(m.loc[name, "unit"]))})
    ranked = sorted((r for r in rows if r["status"] == "ok"), key=lambda r: -r["per_bakery"])

    # History is recorded per "marmite" (the local tin) up to 2024; 2026 is per kilo. The two are not joined.
    flour = prices[(prices.commodity == "Wheat flour (imported)") & (prices.unit == "Marmite")]
    hist = flour.groupby(flour.date.dt.to_period("M")).agg(htg=("price_htg", "median"), usd=("price_usd", "median"), n=("price_htg", "size"))
    hist = hist[hist.n >= 5]
    calendar = hist.htg.reindex(pd.period_range(hist.index.min(), hist.index.max(), freq="M"))
    change = (100 * (calendar / calendar.shift(12) - 1)).dropna()
    hist = hist[hist.index >= pd.Period("2015-01")]
    nat = now.groupby("commodity").price_htg.median().rename(ITEMS).to_dict()
    unit = batch_cost(nat) / 100
    fixed = sum(ASSUME["fixed"].values())
    month_profit = lambda sold, price=ASSUME["price_htg"], cost=unit: sold * ASSUME["days"] * (price - cost) - fixed

    sens_p, sens_f = [18, 20, 22, 25, 28, 30], [0.8, 0.9, 1.0, 1.15, 1.3, 1.5]
    sens = [{"price": p, "flour": round(nat["flour"] * k), "breads": breakeven(batch_cost({**nat, "flour": nat["flour"] * k}) / 100, p)} for p in sens_p for k in sens_f]
    cheap, dear = m.batch.idxmin(), m.batch.idxmax()
    out = {
        "facts": {"communes": len(rows), "markets": int(len(m)), "bakeries": int(bakeries.sum()), "unit": round(unit, 2),
                  "flour_share": round(100 * RECIPE["flour_kg"] * nat["flour"] / (unit * 100), 1), "breakeven": breakeven(unit),
                  "cheap_market": cheap, "cheap_unit": round(float(m.unit.min()), 2), "dear_market": dear, "dear_unit": round(float(m.unit.max()), 2),
                  "spread": round(100 * (m.unit.max() / m.unit.min() - 1)), "eligible": len(ranked),
                  "thin": sum(r["status"] == "thin" for r in rows), "profit_800": round(month_profit(800)),
                  "payback_800": round(ASSUME["investment"] / month_profit(800), 1) if month_profit(800) > 0 else None,
                  "flour_max_change": round(float(change.max())), "flour_max_month": str(change.idxmax()), "flour_2015": round(float(hist.htg[hist.index.year == 2015].median())), "flour_2024": round(float(hist.htg[hist.index.year == 2024].median())),
                  "flour_usd_2015": round(float(hist.usd[hist.index.year == 2015].median()), 2), "flour_usd_2024": round(float(hist.usd[hist.index.year == 2024].median()), 2),
                  "last_month": str(hist.index.max())},
        "assumptions": {**ASSUME, "recipe": RECIPE},
        "national": {k: round(float(v), 1) for k, v in nat.items()},
        "communes": rows,
        "top": ranked[:10],
        "markets": [{"name": n, "lat": round(float(x.latitude), 3), "lon": round(float(x.longitude), 3), "flour": round(float(x.flour), 1),
                     "sugar": round(float(x.sugar), 1), "salt": round(float(x.salt), 1), "oil": round(float(x.oil), 1),
                     "unit": round(float(x.unit), 2), "breakeven": breakeven(float(x.unit))} for n, x in m.sort_values("unit").iterrows()],
        "flour": [{"m": str(i), "htg": round(float(r.htg), 1), "usd": round(float(r.usd), 2)} for i, r in hist.iterrows()],
        "sensitivity": sens,
    }
    assert len(rows) == 140 and len(out["markets"]) >= 40 and ranked
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False))
    print(json.dumps(out["facts"], indent=1, ensure_ascii=False))
    print(out["national"])
    for r in ranked[:10]:
        print(r["commune"], r["pop"], r["bakeries"], r["per_bakery"], r["mapped"], r["unit"], r["breakeven"], r["market"], r["market_km"])


if __name__ == "__main__":
    main()
