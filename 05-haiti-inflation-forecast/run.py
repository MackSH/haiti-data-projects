"""Inflation forecast for Haiti: honest backtest from 2016, comparison with simple methods, forecast and exchange-rate scenario."""
import json
import warnings
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import statsmodels.api as sm
from joblib import Parallel, delayed
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.statespace.sarimax import SARIMAX

from model import FEATURES, GROUPS, QUANTILES, annual, features, fit, tables

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output/haiti-inflation-forecast.json"
HORIZONS, FIRST = (1, 3, 6, 12), 2016
warnings.filterwarnings("ignore")


def backtest(cpi, fx, h, q):
    """One model per year, trained only on what was known on 1 January, then applied to every month of the year."""
    a = features(cpi, fx, h)
    t = a.index.get_level_values(0)
    out = []
    for year in range(FIRST, t.max().year + 1):
        test = a[(t.year == year) & (a.level > 0.25) & a.y.notna()]  # countries above 3% inflation a year
        if len(test):
            z = fit(a, f"{year}-01-01", h, q).predict(test[FEATURES])
            out.append(pd.Series(annual(test, test.pace + z * test.unit), test.index))
    return h, q, pd.concat(out)


def classic(x, t):
    """Two standard methods fitted on Haiti alone, refitted every month."""
    past = x[:t].dropna()
    sarima = SARIMAX(past, order=(1, 0, 1), seasonal_order=(0, 1, 1, 12), concentrate_scale=True).fit(disp=0, maxiter=40).forecast(12)
    f = pd.DataFrame({f"l{k}": x.shift(k) for k in range(3)} | {f"m{k}": x.rolling(k).mean() for k in (3, 6, 12)})
    row = {}
    for h in HORIZONS:
        y = x.rolling(h).sum().shift(-h)
        ok = f.notna().all(axis=1) & y.notna() & (f.index <= t - pd.DateOffset(months=h))
        ar = make_pipeline(StandardScaler(), Ridge(30)).fit(f[ok], y[ok]).predict(f.loc[[t]])[0]
        row[h] = (sarima[:h].sum(), ar)
    return t, row


def scenario(cpi, fx):
    """Distributed lags: effect on prices of a 1% rise in the dollar, up to six months later."""
    x, e = (100 * np.log(cpi.HTI)).diff(), (100 * np.log(fx.HTI)).diff()
    X = pd.concat({f"e{k}": e.shift(k) for k in range(7)}, axis=1)
    M = pd.get_dummies(X.index.month, drop_first=True, dtype=float).set_index(X.index)
    M.columns = [f"m{c}" for c in M]
    d = pd.concat([x.rename("y"), X, M], axis=1).dropna()
    r = sm.OLS(d.y, sm.add_constant(d.drop(columns="y"))).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
    out = []
    for k in range(7):
        w = np.array([1.0 if c in [f"e{j}" for j in range(k + 1)] else 0.0 for c in r.params.index])
        b, se = w @ r.params, np.sqrt(w @ r.cov_params() @ w)
        out.append({"lag": k, "v": 100 * b, "lo": 100 * (b - 1.96 * se), "hi": 100 * (b + 1.96 * se)})
    return out


def main():
    con = duckdb.connect()
    con.execute((HERE / "sql/01_staging.sql").read_text().format(data=HERE / "data"))
    checks = con.execute((HERE / "sql/02_quality_checks.sql").read_text()).df()
    print(checks.to_string(index=False))
    assert checks.violations.sum() == 0, "quality checks failed"
    panel = con.execute("SELECT * FROM panel").df()
    panel["month"] = pd.to_datetime(panel.month)
    cpi, fx = tables(panel)
    last = cpi.HTI.last_valid_index()
    x = (100 * np.log(cpi.HTI)).diff()

    with Parallel(4) as pool:
        runs = pool(delayed(backtest)(cpi, fx, h, q) for h in HORIZONS for q in (0.1, 0.5, 0.9))
        origins = [t for t in x[f"{FIRST}-01":].index if t < last]
        simple = dict(pool(delayed(classic)(x, t) for t in origins))

    scores, coverage, history = [], [], []
    for h in HORIZONS:
        a = features(cpi, fx, h)
        b = pd.concat({q: s for hh, q, s in runs if hh == h}, axis=1).join(a[["actual", "pace", "known", "level"]])
        b["truth"], b["flat"] = annual(b, b.actual), annual(b, b.pace)
        hti = b.xs("HTI", level="iso").copy()
        for i, name in enumerate(("sarima", "ar")):
            hti[name] = annual(hti, pd.Series({t: simple[t][h][i] for t in hti.index}))
        err = {k: (hti[k] - hti.truth).abs() for k in (0.5, "flat", "sarima", "ar")}
        d = err[0.5] - err["flat"]  # Diebold-Mariano test on absolute errors
        p = sm.OLS(d, np.ones(len(d))).fit(cov_type="HAC", cov_kwds={"maxlags": max(h, 3)}).pvalues.iloc[0]
        peers = b[(b.level.between(0.8, 4)) & (b.index.get_level_values("iso") != "HTI")]  # roughly 10 to 60% a year
        e1, e0 = (peers[0.5] - peers.truth).abs(), (peers["flat"] - peers.truth).abs()
        scores.append({"h": h, "n": len(hti), "model": err[0.5].mean(), "flat": err["flat"].mean(), "sarima": err["sarima"].mean(), "ar": err["ar"].mean(), "p": p,
                       "peer_model": e1.mean(), "peer_flat": e0.mean(), "peer_n": len(peers), "peer_countries": peers.index.get_level_values("iso").nunique()})
        inside = lambda g: 100 * ((g.truth >= g[0.1]) & (g.truth <= g[0.9])).mean()
        others = b[b.index.get_level_values("iso") != "HTI"]
        coverage.append({"h": h, "haiti": inside(hti), "others": inside(others), "above": 100 * (hti.truth > hti[0.9]).mean(), "below": 100 * (hti.truth < hti[0.1]).mean()})
        for t, r in hti.iterrows():
            history.append({"h": h, "m": (t + pd.DateOffset(months=h)).strftime("%Y-%m"), "y": r.truth, "v": r[0.5], "lo": r[0.1], "hi": r[0.9]})

    # Forecast from the last published month, with a model trained on everything known today.
    def final(h, q):
        a = features(cpi, fx, h)
        now = a.loc[[(last, "HTI")]]
        m = fit(a, last + pd.DateOffset(months=1), h, q)
        c = m.predict(now[FEATURES], pred_contrib=True)[0] if q == 0.5 else None
        return h, q, float(annual(now, now.pace + m.predict(now[FEATURES])[0] * now.unit).iloc[0]), c, float(now.unit.iloc[0])

    res = Parallel(4)(delayed(final)(h, q) for h in range(1, 13) for q in QUANTILES)
    future = []
    for h in range(1, 13):
        v = sorted(r[2] for r in res if r[0] == h)  # quantiles must not cross
        future.append({"m": (last + pd.DateOffset(months=h)).strftime("%Y-%m"), **dict(zip(("lo", "q25", "v", "q75", "hi"), v))})
    # What moves the forecast away from the last-12-month pace, in points of price change over the horizon.
    drivers = []
    for h in HORIZONS:
        c, unit = next((r[3], r[4]) for r in res if r[0] == h and r[1] == 0.5)
        s = dict(zip(FEATURES, c * unit))
        drivers.append({"h": h, **{g: sum(s[f] for f in fs) for g, fs in GROUPS.items()}})

    yoy = 100 * (cpi.HTI / cpi.HTI.shift(12) - 1)
    fxs = scenario(cpi, fx)
    facts = {"last": last.strftime("%Y-%m"), "now": yoy[last], "countries": int(cpi.notna().any().sum()), "rows": int(cpi.notna().sum().sum()),
             "months": int(cpi.HTI.notna().sum()), "peak": yoy[f"{FIRST}":].max(), "peak_month": yoy[f"{FIRST}":].idxmax().strftime("%Y-%m"), "pass6": fxs[-1]["v"],
             "fx_now": fx.HTI[last]}
    out = {"facts": facts, "scores": scores, "coverage": coverage, "history": history, "future": future, "drivers": drivers, "fx": fxs,
           "yoy": [{"m": t.strftime("%Y-%m"), "v": v} for t, v in yoy["2016":last].items()]}

    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, list):
            return [clean(v) for v in o]
        if isinstance(o, np.generic):
            o = o.item()
        return round(o, 3) if isinstance(o, float) else o

    OUT.write_text(json.dumps(clean(out), separators=(",", ":")))
    print(facts)
    for k in ("scores", "coverage", "future", "drivers", "fx"):
        print(pd.DataFrame(out[k]).round(2).to_string())


if __name__ == "__main__":
    main()
