"""Global inflation model: one LightGBM quantile model per horizon, trained on every country, applied to Haiti."""
import lightgbm as lgb
import numpy as np
import pandas as pd

QUANTILES = (0.1, 0.25, 0.5, 0.75, 0.9)
PARAMS = dict(objective="quantile", n_estimators=250, learning_rate=0.04, num_leaves=15, min_child_samples=200, subsample=0.7,
              subsample_freq=1, colsample_bytree=0.6, reg_lambda=10, verbose=-1, n_jobs=1, random_state=0)
GROUPS = {"recent": ["l0", "l1", "l2", "m3", "m6"], "trend": ["m24", "m60", "level", "scale", "accel"], "fx": ["fx1", "fx3", "fx6", "fx12"],
          "season": ["s1", "s2", "month"], "world": ["w3", "w12"]}
FEATURES = sum(GROUPS.values(), [])


def tables(panel):
    wide = {s: panel[panel.series == s].pivot(index="month", columns="iso", values="value").asfreq("MS") for s in ("cpi", "fx")}
    cpi = wide["cpi"]
    fx = wide["fx"].reindex(index=cpi.index, columns=cpi.columns)
    fx["HTI"] = fx.HTI.ffill(limit=2)  # the BRH rate is published after the price index
    return cpi, fx


def features(cpi, fx, h):
    """All features use months up to t only. Everything is centred on the last-12-month pace and scaled, so countries are comparable."""
    x = (100 * np.log(cpi)).diff()
    x = x.where(x.abs() < 60)
    e = (100 * np.log(fx)).diff().clip(-60, 60)
    m = lambda n: x.rolling(n, min_periods=n).mean()
    m12 = m(12)
    scale = 0.15 + 0.25 * m12.abs() + x.rolling(24, min_periods=18).std()
    z = lambda t: (t - m12) / scale
    f = {"l0": z(x), "l1": z(x.shift(1)), "l2": z(x.shift(2)), "m3": z(m(3)), "m6": z(m(6)), "m24": z(m(24)),
         "m60": z(x.rolling(60, min_periods=24).mean()), "level": m12, "scale": scale, "accel": (m12 - m12.shift(12)) / scale}
    f |= {f"fx{n}": z(e.rolling(n, min_periods=n).mean()) for n in (1, 3, 6, 12)}
    total = x.rolling(h).sum()
    f["s1"] = z(total.shift(12 - h) / h)  # same months one year earlier
    f["s2"] = (total.shift(24 - h) / h - m12.shift(12)) / scale
    f["y"] = (total.shift(-h) / h - m12) / scale
    f |= {"actual": total.shift(-h), "pace": m12 * h, "unit": scale * h, "known": cpi / cpi.shift(12 - h)}
    a = pd.concat({k: v.stack(future_stack=True) for k, v in f.items()}, axis=1)
    t = a.index.get_level_values(0)
    world = x.where(m12.abs() < 5).median(axis=1)
    a["w3"], a["w12"] = world.rolling(3).mean().reindex(t).values, world.rolling(12).mean().reindex(t).values
    a["month"] = (t.month + h - 1) % 12 + 1
    a.index.names = ["month_t", "iso"]
    return a[a.level.notna() & a.l2.notna()]


def fit(a, before, h, q):
    """Trains on targets fully observed before the given date."""
    t = a.index.get_level_values(0)
    d = a[(t < pd.Timestamp(before) - pd.DateOffset(months=h)) & a.y.notna() & (a.y.abs() < 8)]
    return lgb.LGBMRegressor(alpha=q, **PARAMS).fit(d[FEATURES], d.y)


def annual(a, future):
    """12-month inflation at t+h from the already observed months and the predicted ones."""
    return 100 * (np.exp(future / 100) * a.known - 1)
