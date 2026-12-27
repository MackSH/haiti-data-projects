"""Haiti food prices: price index, exchange-rate pass-through and market fragmentation.

Usage: python run.py            (reads ./data, writes ../output/haiti-food-prices.json)
"""
from itertools import combinations
from pathlib import Path
import json

import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output/haiti-food-prices.json"
SOUTH = ["Cayes", "Jacmel", "Jeremie"]
NORTH = ["Cap-Haitien", "Gonaives", "Hinche", "Ouanaminthe", "Port-de-Paix"]
CITIES = NORTH + ["Port-au-Prince"] + SOUTH


def sql(con, name):
    return (HERE / "sql" / name).read_text().replace("{data}", str(HERE / "data"))


def two_way(df, a, b, y="lp", w=None, iters=500, tol=1e-10):
    """Two-way fixed effects by alternating projections. Returns (effects of a, effects of b)."""
    eb = pd.Series(0.0, index=df[b].unique())
    for _ in range(iters):
        ea = (df[y] - df[b].map(eb)).groupby(df[a]).mean()
        new = (df[y] - df[a].map(ea)).groupby(df[b]).mean()
        if (new - eb).abs().max() < tol:
            break
        eb = new
    return ea, eb


def index(df, base="2015"):
    """Time-product-dummy index: compares each market-item only with itself over time."""
    d = df.assign(s=df.market + df["item"], m=df.month.dt.strftime("%Y-%m"))
    t, _ = two_way(d, "m", "s")
    t = t[d.groupby("m").size().reindex(t.index) >= 20]  # too few records make a month meaningless
    return 100 * np.exp(t - t[[i for i in t.index if i.startswith(base)]].mean())


def pass_through(df, fx, lags=6, drop=None, asym=False):
    """Cumulative response of prices to the exchange rate (distributed lags, item-market FE,
    standard errors clustered by month because every market shares the same exchange rate)."""
    s = np.log(fx).diff()
    X = pd.concat({k: s.shift(k) for k in range(lags + 1)}, axis=1)
    d = df.sort_values("month").copy()
    d["dlp"] = d.groupby(["market", "item"]).lp.diff()
    d["gap"] = d.groupby(["market", "item"]).month.diff().dt.days
    d = d[(d.gap <= 31) & (d.month >= "2016-01-01") & (d.month < "2025-01-01")]
    if drop:
        d = d[~d.month.between(*drop)]
    d = d.join(X, on="month").dropna(subset=["dlp"] + list(range(lags + 1)))
    cols = list(range(lags + 1))
    g = d.groupby(["market", "item"])
    z = d[cols + ["dlp"]] - g[cols + ["dlp"]].transform("mean")
    r = sm.OLS(z.dlp, z[cols]).fit(cov_type="cluster", cov_kwds={"groups": d.month.astype(str)})
    V, out = np.asarray(r.cov_params()), []
    for h in cols:
        c = np.array([1.0] * (h + 1) + [0.0] * (lags - h))
        b, se = float(c @ r.params), float(np.sqrt(c @ V @ c))
        out.append({"h": h, "b": round(b, 3), "lo": round(b - 1.96 * se, 3), "hi": round(b + 1.96 * se, 3)})
    return out, int(r.nobs)


def main():
    con = duckdb.connect()
    con.execute(sql(con, "01_staging.sql"))
    checks = con.sql(sql(con, "02_quality_checks.sql")).df()
    print(checks.to_string(index=False))
    p = con.sql("SELECT * FROM prices").df()
    p["month"] = pd.to_datetime(p.month)
    fx = con.sql("SELECT month, htg_per_usd FROM fx_clean ORDER BY 1").df()
    fx = pd.Series(fx.htg_per_usd.values, index=pd.to_datetime(fx.month))
    fx2026 = con.sql("SELECT month, htg_per_usd FROM fx_clean WHERE month >= '2026-01-01' ORDER BY 1").df()
    h = p[p.month < "2025-01-01"]

    # 1. Indices ------------------------------------------------------------------------------
    idx = {"all": index(h), "imported": index(h[h.origin == "imported"]), "local": index(h[h.origin == "local"])}
    fxm = fx.copy(); fxm.index = fxm.index.strftime("%Y-%m")
    fx15 = fxm[[m for m in fxm.index if m.startswith("2015")]].mean()
    national = [{"m": m, "all": round(v, 1), "imp": round(idx["imported"].get(m, np.nan), 1),
                 "loc": round(idx["local"].get(m, np.nan), 1), "fx": round(fxm[m], 1),
                 "usd": round(v * fx15 / fxm[m], 1)} for m, v in idx["all"].items()]

    # 2. Pass-through -------------------------------------------------------------------------
    pt = {}
    for k, sub in {"all": h, "imported": h[h.origin == "imported"], "local": h[h.origin == "local"]}.items():
        pt[k], n = pass_through(sub, fx)
        print(k, n, pt[k])

    noshock, _ = pass_through(h, fx, drop=("2020-09-01", "2021-06-30"))
    print("without the 2020 shock", noshock)

    # 3. Market premia: price level of each city against the national mean, same item same month
    g = h.assign(im=h["item"] + h.month.astype(str))
    g["rel"] = g.lp - g.groupby("im").lp.transform("mean")
    g = g[g.groupby("im").market.transform("nunique") >= 5]
    g["y"] = g.month.dt.year
    prem = []
    for (y), s in g.groupby("y"):
        a, _ = two_way(s, "market", "im")
        a = a - a.mean()
        prem += [{"y": int(y), "c": c, "v": round(100 * (np.exp(v) - 1), 1)} for c, v in a.items()]
    pf = pd.DataFrame(prem)
    disp = pf.groupby("y").v.std().round(1)

    # 4. Did the closure of the southern road (June 2021) raise prices in the south?
    w = g[(g.month >= "2018-06-01") & (g.market != "Port-au-Prince")].copy()
    w["mi"] = w.market + w["item"]
    w["q"] = w.month.dt.year.astype(str) + np.where(w.month.dt.month <= 6, "H1", "H2")
    w["im"] = w["item"] + w.month.astype(str)
    w["post"] = (w.month >= "2021-07-01").astype(float)

    def did(south, sub=None):
        """South minus north, price relative to the same item in the same month."""
        s = w if sub is None else sub
        m = s.groupby(["market", "item", "post"]).rel.mean().unstack("post").dropna()
        d = (m[1.0] - m[0.0]).groupby("market").mean()
        return float(d[d.index.isin(south)].mean() - d[~d.index.isin(south)].mean())

    eff = did(SOUTH)
    placebo = [did(list(c)) for c in combinations(SOUTH + NORTH, 3)]
    pval = float(np.mean([abs(x) >= abs(eff) - 1e-12 for x in placebo]))
    w24 = w[(w.post == 0) | (w.month >= "2024-01-01")]
    eff24 = did(SOUTH, w24)
    p24 = float(np.mean([abs(did(list(c), w24)) >= abs(eff24) - 1e-12 for c in combinations(SOUTH + NORTH, 3)]))
    loc, imp = (did(SOUTH, w[w.origin == o]) for o in ("local", "imported"))
    b = w.groupby(["market", "item", "q"]).rel.mean().reset_index()
    ref = b[b.q < "2021H2"].groupby(["market", "item"]).rel.mean()
    b["d"] = b.rel - b.set_index(["market", "item"]).index.map(ref)
    b["south"] = b.market.isin(SOUTH)
    ev = b.groupby(["q", "south", "market"]).d.mean().groupby(["q", "south"]).mean().unstack()
    event = [{"q": q, "v": round(float(100 * (np.exp(r[True] - r[False]) - 1)), 1)} for q, r in ev.iterrows()]
    print("DiD", round(eff, 3), "p", round(pval, 3), "local", round(loc, 3), "imported", round(imp, 3)); print(event)

    # 5. 2026 snapshot over 45 markets ----------------------------------------------------------
    z = p[p.month >= "2026-01-01"].copy()
    keep = ["Rice", "Maize meal", "Wheat flour", "Sugar", "Oil (vegetable)", "Beans (black)", "Beans (red)"]
    z = z[z.commodity.isin(keep)]
    z["im"] = z["item"] + z.month.astype(str)
    a, _ = two_way(z, "market", "im"); a = a - a.mean()
    info = z.groupby("market").agg(dep=("admin1", "first"), lat=("latitude", "first"), lon=("longitude", "first"), n=("lp", "size"))
    snap = [{"c": c, "dep": r.dep, "lat": r.lat, "lon": r.lon, "n": int(r.n), "v": round(100 * (np.exp(a[c]) - 1), 1)}
            for c, r in info.iterrows() if r.n >= 15]
    last = z[z.month >= "2026-06-01"]
    items = [{"i": i, "med": round(s.price_htg.median(), 0), "lo": round(s.price_htg.quantile(.1), 0),
              "hi": round(s.price_htg.quantile(.9), 0), "u": s.unit.iloc[0]} for i, s in last.groupby("commodity")]

    A = idx["all"]
    yr = lambda y: float(A[[m for m in A.index if m.startswith(str(y))]].mean())
    facts = {
        "observations": len(p), "markets_hist": h.market.nunique(), "markets_2026": len(snap),
        "x_2005_2024": round(yr(2024) / yr(2005), 2), "x_2015_2024": round(yr(2024) / yr(2015), 2),
        "x_2019_2024": round(yr(2024) / yr(2019), 2), "fx_x_2015_2024": round(fxm[[m for m in fxm.index if m[:4] == "2024"]].mean() / fx15, 2),
        "usd_2024_vs_2015": round(yr(2024) / yr(2015) * fx15 / fxm[[m for m in fxm.index if m[:4] == "2024"]].mean(), 2),
        "appreciation_2020": {"fx_from": round(fxm["2020-08"], 1), "fx_to": round(fxm["2020-10"], 1),
                              "price_aug": round(A["2020-08"], 1), "price_min": round(A["2020-10":"2021-06"].min(), 1),
                              "month_min": A["2020-10":"2021-06"].idxmin(),
                              "price_dec21": round(A.get("2021-12", np.nan), 1), "fx_dec21": round(fxm["2021-12"], 1)},
        "did_pct": round(100 * (np.exp(eff) - 1), 1), "did_p": round(pval, 3), "did_permutations": len(placebo),
        "did_2024_pct": round(100 * (np.exp(eff24) - 1), 1), "did_2024_p": round(p24, 3),
        "pass_through_without_2020": noshock[3],
        "did_local": round(100 * (np.exp(loc) - 1), 1), "did_imported": round(100 * (np.exp(imp) - 1), 1),
        "dispersion": {int(k): float(v) for k, v in disp.items()},
        "wfp_fx_months_off_25pct": int(con.execute("SELECT count(*) FROM fx_clean JOIN fx_wfp w USING (month) WHERE abs(w.htg_per_usd / fx_clean.htg_per_usd - 1) > 0.25").fetchone()[0]),
    }
    assert checks.violations.sum() == 0, "quality checks failed"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    clean = lambda o: json.loads(pd.Series([o]).to_json(orient="values"))[0]
    OUT.write_text(json.dumps(clean({
        "facts": facts, "national": national, "passThrough": pt, "premium": prem, "event": event,
        "snapshot": snap, "items": items,
        "fx2026": [round(v, 1) for v in fx2026.htg_per_usd]}), separators=(",", ":")))
    print(json.dumps(facts, indent=1)); print(pf[pf.y.isin([2006, 2012, 2018, 2020, 2022, 2024])].pivot(index="c", columns="y", values="v"))
    print(sorted([(s["v"], s["c"], s["dep"]) for s in snap])); print(items); print(OUT.stat().st_size)


if __name__ == "__main__":
    main()
