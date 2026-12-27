"""Cholera early warning: which departments will see cases double within four weeks? Replay from 2013 to 2018."""
import json
from pathlib import Path

import duckdb
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output/haiti-cholera-alert.json"
YEARS = range(2013, 2019)
GROUPS = {"level": ["l0", "l1", "l2", "m4", "m8"], "growth": ["growth2", "growth4"], "past": ["m26", "m52"], "near": ["near0", "near_growth", "national"],
          "rain": ["r30", "rain_gap", "r60"], "season": ["sin1", "cos1"]}
ALL = sum(GROUPS.values(), [])
PARAMS = dict(n_estimators=120, learning_rate=0.04, num_leaves=5, min_child_samples=40, subsample=0.7, subsample_freq=1, colsample_bytree=0.6, reg_lambda=5, verbose=-1)
SEEDS = range(5)


def boosted(train, cols):
    models = [lgb.LGBMClassifier(random_state=s, **PARAMS).fit(train[cols], train.surge) for s in SEEDS]
    return models, lambda d: np.mean([m.predict_proba(d[cols])[:, 1] for m in models], axis=0)


def logistic(train, cols):
    m = make_pipeline(StandardScaler(), LogisticRegression(C=0.1)).fit(train[cols], train.surge)
    return lambda d: m.predict_proba(d[cols])[:, 1]


def main():
    con = duckdb.connect()
    con.execute((HERE / "sql/01_features.sql").read_text().format(data=HERE / "data"))
    checks = con.execute((HERE / "sql/02_quality_checks.sql").read_text()).df()
    print(checks.to_string(index=False))
    assert checks.violations.sum() == 0, "quality checks failed"
    a = con.execute("SELECT * FROM feat WHERE week >= '2010-12-11' AND next4 IS NOT NULL ORDER BY week, dept").df()
    a["week"] = pd.to_datetime(a.week)
    a["surge"] = ((a.next4 >= 2 * a.last4) & (a.next4 >= 20)).astype(int)

    parts, shap = [], []
    for y in YEARS:  # trained only on weeks whose four-week outcome was known on 1 January
        train = a[a.week < pd.Timestamp(y, 1, 1) - pd.Timedelta(weeks=4)]
        test = a[a.week.dt.year == y].copy()
        models, predict = boosted(train, ALL)
        test["model"] = predict(test)
        test["no_rain"] = boosted(train, [c for c in ALL if c not in GROUPS["rain"]])[1](test)
        test["logit"] = logistic(train, ALL)(test)
        shap.append(np.mean([m.predict(test[ALL], pred_contrib=True)[:, :-1] for m in models], axis=0))
        parts.append(test)
    o = pd.concat(parts, ignore_index=True)
    o["trend"] = o.growth2  # simple rule: rank departments by the rise of the last two weeks

    methods = ["model", "no_rain", "logit", "trend"]
    auc = {m: roc_auc_score(o.surge, o[m]) for m in methods}
    rank = {m: o.groupby("week")[m].rank(ascending=False, method="first") for m in methods}
    total = o.surge.sum()
    capture = [{"k": k, **{m: 100 * o.surge[rank[m] <= k].sum() / total for m in ("model", "trend")}, "chance": 10.0 * k,
                "hit": 100 * o.surge[rank["model"] <= k].mean() if k else 0} for k in range(0, 11)]

    # Uncertainty of the gain: resample blocks of 13 weeks, so that neighbouring weeks stay together.
    weeks = np.sort(o.week.unique())
    block = pd.Series(np.arange(len(weeks)) // 13, index=weeks)
    pieces = [g for _, g in o[["surge", "model", "trend"]].groupby(o.week.map(block))]
    rng, gain = np.random.default_rng(0), []
    for _ in range(1000):
        s = pd.concat([pieces[i] for i in rng.integers(len(pieces), size=len(pieces))])
        gain.append(roc_auc_score(s.surge, s.model) - roc_auc_score(s.surge, s.trend))

    band = pd.cut(o.model, [0, 0.05, 0.1, 0.2, 0.3, 0.5, 1])
    calib = o.groupby(band, observed=True).agg(n=("surge", "size"), said=("model", "mean"), seen=("surge", "mean")).reset_index(drop=True)
    drivers = pd.Series(np.abs(np.vstack(shap)).mean(axis=0), ALL)
    drivers = {g: 100 * drivers[c].sum() / drivers.sum() for g, c in GROUPS.items()}
    by_year = [{"y": int(y), "n": int(g.surge.sum()), "model": roc_auc_score(g.surge, g.model), "trend": roc_auc_score(g.surge, g.trend)} for y, g in o.groupby(o.week.dt.year)]

    depts = con.execute("SELECT * FROM dept ORDER BY code").df()
    wide = lambda c: o.pivot(index="week", columns="dept", values=c)[depts.dept]
    cases = con.execute("SELECT dept, sum(cases) AS n FROM cases GROUP BY dept").df().set_index("dept").n
    quiet = o.model < 0.05
    facts = {"cases": cases.sum(), "surges": total, "base": 100 * o.surge.mean(), "rows": len(o), "auc": auc, "gain": auc["model"] - auc["trend"],
             "gain_lo": np.quantile(gain, 0.025), "gain_hi": np.quantile(gain, 0.975), "quiet_share": 100 * quiet.mean(), "quiet_surge": 100 * o.surge[quiet].mean(),
             "high_n": int((o.model >= 0.5).sum()), "high_surge": 100 * o.surge[o.model >= 0.5].mean()}
    replay = {"weeks": [t.strftime("%Y-%m-%d") for t in wide("model").index], "risk": (100 * wide("model")).round(1).T.values.tolist(),
              "cases": wide("cases").round(0).astype(int).T.values.tolist(), "surge": wide("surge").T.values.tolist()}

    def clean(v):
        if isinstance(v, dict):
            return {k: clean(x) for k, x in v.items()}
        if isinstance(v, list):
            return [clean(x) for x in v]
        if isinstance(v, np.generic):
            v = v.item()
        return round(v, 3) if isinstance(v, float) else v

    out = {"facts": facts, "depts": depts.assign(cases=depts.dept.map(cases)).to_dict("records"), "capture": capture, "calibration": calib.to_dict("records"),
           "drivers": drivers, "years": by_year, "replay": replay}
    OUT.write_text(json.dumps(clean(out), ensure_ascii=False, separators=(",", ":")))
    print(clean(facts))
    for t in (capture, by_year, calib, [drivers]):
        print(pd.DataFrame(t).round(2).to_string())
    print(o[o.week.between("2016-09-24", "2016-10-22") & o.dept.isin(["Sud", "Grand'Anse"])][["week", "dept", "cases", "last4", "next4", "model"]].to_string())
    print(o.groupby("dept").apply(lambda g: pd.Series({"surges": g.surge.sum(), "auc": roc_auc_score(g.surge, g.model)})).round(2).to_string())


if __name__ == "__main__":
    main()
