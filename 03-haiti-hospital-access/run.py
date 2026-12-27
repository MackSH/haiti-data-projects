"""Step 2. Who lives far from a hospital in Haiti, and which health centres to upgrade first."""
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output/haiti-hospital-access.json"
SPEEDS = {"t050": 0.5, "t100": 1.0, "t150": 1.5}
N = 10  # health centres to upgrade


def greedy(cur, cand, P, limit, n=N):
    """Pick, one at a time, the centre that brings the most people under the limit."""
    out = []
    for _ in range(n):
        gain = ((cand <= limit) & (cur > limit)) @ P
        j = int(gain.argmax())
        out.append((j, float(gain[j]))); cur = np.minimum(cur, cand[j])
    return out


def main():
    z = np.load(HERE / "data/travel_time.npz")
    T = z["minutes"].astype(np.float32); T[T == 65535] = np.inf
    walk = z["walk"].astype(np.float32)
    f = pd.read_csv(HERE / "data/facilities.csv"); cells = pd.read_csv(HERE / "data/cells.csv.gz")
    communes = pd.read_csv(HERE / "data/communes.csv"); displaced = pd.read_csv(HERE / "data/displaced_july2026.csv")
    P = cells["pop"].values
    H, C = np.where(f.hospital)[0], np.where(~f.hospital)[0]
    scaled = {k: np.maximum(T - walk, 0) / v + np.minimum(walk, T) for k, v in SPEEDS.items()}
    for k, t in scaled.items():
        cells[k] = t[H].min(0)

    con = duckdb.connect()
    facilities = f
    for n in ("cells", "communes", "displaced", "facilities"):
        con.register(n + "_v", locals()[n]); con.execute(f"CREATE TABLE {n} AS SELECT * FROM {n}_v")
    checks = con.execute((HERE / "sql/02_quality_checks.sql").read_text()).df()
    print(checks.to_string(index=False)); assert checks.violations.sum() == 0, "quality checks failed"
    con.execute((HERE / "sql/01_access.sql").read_text())

    share = lambda t, m: float(100 * P[t <= m].sum() / P.sum())
    base = scaled["t100"][H].min(0)
    plan = greedy(base, scaled["t100"][C], P, 60)
    sites = [{**f.iloc[C[j]][["name", "commune", "dept", "lat", "lon"]].to_dict(), "gain": g} for j, g in plan]
    # Would the choice change with other speeds or the two-hour standard?
    alt = {"slow": greedy(scaled["t050"][H].min(0), scaled["t050"][C], P, 60), "fast": greedy(scaled["t150"][H].min(0), scaled["t150"][C], P, 60),
           "two_hours": greedy(base, scaled["t100"][C], P, 120)}
    same = {k: len({j for j, _ in v} & {j for j, _ in plan}) for k, v in alt.items()}
    print("sites in common with the main plan", same, {k: [f.name[C[j]] for j, _ in v] for k, v in alt.items()})

    # Access by commune after 0..N upgrades, for the map.
    code = pd.Categorical(cells.code, categories=communes.code)
    tot = np.bincount(code.codes, P, minlength=len(communes))
    steps = {}
    for k, t in scaled.items():
        cur = t[H].min(0); rows = []
        for i in range(N + 1):
            if i:
                cur = np.minimum(cur, t[C[plan[i - 1][0]]])
            rows.append({"n60": share(cur, 60), "n120": share(cur, 120),
                         "c60": (100 * np.bincount(code.codes, P * (cur <= 60), minlength=len(tot)) / tot).round().astype(int).tolist(),
                         "c120": (100 * np.bincount(code.codes, P * (cur <= 120), minlength=len(tot)) / tot).round().astype(int).tolist()})
        steps[k] = rows
    order = [c for c in communes.code]

    # What the closure of Mirebalais university hospital changes around it.
    mir = [i for i in H if "Mirebalais" in f.name[i]]
    t2 = T[[i for i in H if i not in mir]].min(0); hit = t2 > base
    near = cells.code.eq(communes.set_index("commune").code["Mirebalais"]).values
    w = lambda t, k: float(np.average(np.minimum(t[k], 600), weights=P[k]))
    mirebalais = {"people": float(P[hit].sum()), "before": w(base, hit), "after": w(t2, hit), "commune_before": w(base, near), "commune_after": w(t2, near)}

    q = lambda s: con.execute(s).df()
    dep = q("SELECT * FROM department_access ORDER BY within60"); ca = q("SELECT * FROM commune_access WHERE speed = 't100' ORDER BY beyond60 DESC")
    cu = q("SELECT * FROM curve ORDER BY speed, minutes")
    low = ca[ca.within60.fillna(0) < 50]
    facts = {"pop": float(P.sum()), "hospitals": len(H), "candidates": len(C), "cells": len(cells), "beyond60": float(P[base > 60].sum()), "beyond120": float(P[base > 120].sum()),
             "within60": share(base, 60), "within120": share(base, 120), "slow60": share(scaled["t050"][H].min(0), 60), "fast60": share(scaled["t150"][H].min(0), 60),
             "after60": steps["t100"][N]["n60"], "after120": steps["t100"][N]["n120"], "gain60": sum(g for _, g in plan), "gain_first4": sum(g for _, g in plan[:4]),
             "thiotte_120": float(P[(scaled["t100"][C[plan[0][0]]] <= 120) & (base > 120)].sum()),
             "communes_low": len(low), "idps": int(ca.idps.sum()), "idps_low": int(low.idps.sum()), "mirebalais": mirebalais, "robust": same,
             "paho_only60": share(T[[i for i in H if f.source[i] == "PAHO"]].min(0), 60)}
    data = {"facts": facts, "sites": sites, "communes": [{"code": c, "name": n, "dept": d, "pop": int(p)} for c, n, d, p in zip(order, communes.commune, communes.dept, communes.pop2024)],
            "steps": steps, "dept": dep[["dept", "speed", "pop", "beyond60", "within60", "within120"]].to_dict("records"),
            "top": ca.head(12)[["commune", "dept", "pop", "beyond60", "within60", "idps"]].to_dict("records"),
            "idp": ca.sort_values("idps", ascending=False).head(12)[["commune", "dept", "idps", "within60"]].to_dict("records"),
            "curve": cu.to_dict("records"), "hospitals": f.iloc[H][["name", "commune", "lat", "lon"]].to_dict("records")}
    def clean(o, digits=1):
        if isinstance(o, dict):
            return {k: clean(v, 3 if k in ("lat", "lon") else 1) for k, v in o.items()}
        if isinstance(o, list):
            return [clean(v) for v in o]
        if isinstance(o, np.generic):
            o = o.item()
        return (0 if np.isnan(o) else round(o, digits)) if isinstance(o, float) else o

    OUT.write_text(json.dumps(clean(data), separators=(",", ":"), ensure_ascii=False))
    print(json.dumps(clean(facts), indent=1)); print(pd.DataFrame(sites)); print(dep[dep.speed == "t100"]); print(ca.head(12)); print(low.sort_values("idps").tail(5)); print(OUT.stat().st_size)


if __name__ == "__main__":
    main()
