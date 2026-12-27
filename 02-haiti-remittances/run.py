"""Remittances to Haiti: amounts, corridors, purchasing power and exposure to the United States."""
import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output/haiti-remittances.json"
FEE = 1.50  # flat fee per international transfer, in USD
IMPORTS_2024 = 4.783e9  # goods and services, World Bank BM.GSR.GNFS.CD


def main():
    con = duckdb.connect()
    con.execute((HERE / "sql/01_staging.sql").read_text().format(data=HERE / "data"))
    checks = con.execute((HERE / "sql/02_quality_checks.sql").read_text()).df()
    print(checks.to_string(index=False))
    assert checks.violations.sum() == 0, "quality checks failed"

    m = con.execute("""SELECT m.month, m.fy, m.usd, m.n, c.usd AS us, m.usd - c.usd AS other
        FROM monthly m JOIN corridor c USING (flow, month)
        WHERE flow = 'received' AND corridor = 'USA' ORDER BY month""").df().set_index("month")
    p = con.execute("SELECT * FROM power ORDER BY month").df().set_index("month")
    m["real"] = p.real_htg

    # Purchasing power: calendar 2022 against the last twelve months, both full years, so seasonality cancels out.
    a, b = p[:"2022-12"], p[-12:]
    assert len(a) == len(b) == 12
    s = lambda q: dict(usd=q.usd.sum(), n=q.n.sum(), real=q.real_htg.sum(), fx=(q.usd * q.fx).sum() / q.usd.sum())
    A, B = s(a), s(b)
    for q in (A, B):
        q["deflator"] = q["usd"] * q["fx"] / q["real"]
    part = {"volume": np.log(B["n"] / A["n"]), "ticket": np.log(B["usd"] / B["n"] / (A["usd"] / A["n"])),
            "fx": np.log(B["fx"] / A["fx"]), "prices": -np.log(B["deflator"] / A["deflator"])}
    total = np.log(B["real"] / A["real"])
    assert abs(sum(part.values()) - total) < 1e-9

    roll = p[["usd", "n", "real_htg"]].rolling(12).sum().dropna()
    roll["ticket"] = roll.real_htg / roll.n
    idx = 100 * roll / roll.iloc[0]

    # Seasonality: ratio to a centred 2x12 moving average.
    l = np.log(m.usd); r12 = l.rolling(12).mean()
    season = (l - (r12.shift(-6) + r12.shift(-5)) / 2).dropna()
    g = season.groupby(season.index.month)
    season = [{"m": int(k), "v": 100 * (np.exp(v.mean()) - 1), "lo": 100 * (np.exp(v.min()) - 1), "hi": 100 * (np.exp(v.max()) - 1)} for k, v in g]

    yoy = 100 * (m[["us", "other"]] / m[["us", "other"]].shift(12) - 1)
    fy = con.execute("""SELECT flow, fy, corridor AS c, sum(usd) / 1e6 AS v FROM corridor
        WHERE fy <= 2026 GROUP BY ALL ORDER BY flow, fy, v DESC""").df()
    tot = con.execute("SELECT flow, fy, sum(usd) / 1e6 AS usd, sum(n) / 1e6 AS n FROM monthly WHERE fy <= 2026 GROUP BY ALL ORDER BY flow, fy").df()
    rec = tot[tot.flow == "received"].set_index("fy")
    piv = fy[fy.flow == "received"].pivot(index="fy", columns="c", values="v").fillna(0)
    share = piv.div(piv.sum(axis=1), axis=0)
    sent = fy[fy.flow == "sent"].pivot(index="fy", columns="c", values="v").fillna(0)

    y26 = m["2026-01":"2026-10"]; y25 = m["2025-01":"2025-10"]
    facts = {
        "fy26_bn": rec.usd[2026] / 1e3, "fy25_bn": rec.usd[2025] / 1e3, "fy18_bn": rec.usd[2018] / 1e3,
        "growth_26": 100 * (rec.usd[2026] / rec.usd[2025] - 1), "n26": rec.n[2026], "n25": rec.n[2025], "n22": rec.n[2022],
        "ticket": (rec.usd / rec.n).round(1).to_dict(),
        "us_share": (100 * share["USA"]).round(1).to_dict(), "hhi": (1e4 * (share ** 2).sum(axis=1)).round(0).to_dict(),
        "usd_change": 100 * (B["usd"] / A["usd"] - 1), "real_change": 100 * (np.exp(total) - 1),
        "ticket_real_change": 100 * (idx.ticket.iloc[-1] / 100 - 1), "ticket_usd_change": 100 * (np.exp(part["ticket"]) - 1),
        "fx_change": 100 * (np.exp(part["fx"]) - 1), "price_change": 100 * (np.exp(-part["prices"]) - 1), "volume_change": 100 * (np.exp(part["volume"]) - 1),
        "us_2026": 100 * (y26.us.sum() / y25.us.sum() - 1), "other_2026": 100 * (y26.other.sum() / y25.other.sum() - 1),
        "fee_fy26_m": rec.n[2026] * FEE, "us_last12": m.us[-12:].sum() / 1e6, "other_last12": m.other[-12:].sum() / 1e6,
        "imports_2024": IMPORTS_2024 / 1e6, "avg_ticket_last12": m.usd[-12:].sum() / m.n[-12:].sum(),
        "sent_fy26": tot[(tot.flow == "sent") & (tot.fy == 2026)].usd.iloc[0],
        "sent_dr_share": 100 * (sent["REP DOMINICAINE"] / sent.sum(axis=1)),
        "chile": piv["CHILI"].round(0).to_dict(),
        "period_a": "2022", "period_b": [str(b.index[0])[:7], str(b.index[-1])[:7]],
    }
    facts["sent_dr_share"] = facts["sent_dr_share"].round(1).to_dict()
    mk = lambda i: str(i)[:7]
    data = {
        "facts": facts,
        "monthly": [{"m": mk(i), "usd": r.usd / 1e6, "us": r.us / 1e6, "other": r.other / 1e6, "n": r.n / 1e6, "real": r.real / 1e9} for i, r in m.iterrows()],
        "power": [{"m": mk(i), "usd": r.usd, "real": r.real_htg, "ticket": r.ticket} for i, r in idx.iterrows()],
        "parts": {**{k: 100 * (np.exp(v) - 1) for k, v in part.items()}, "total": 100 * (np.exp(total) - 1)},
        "season": season,
        "yoy": [{"m": mk(i), "us": r.us, "other": r.other} for i, r in yoy.dropna().iterrows()],
        "corridors": {str(y): {r.c: r.v for r in q.itertuples()} for y, q in fy[fy.flow == "received"].groupby("fy")},
        "share": [{"y": int(y), "v": 100 * v} for y, v in share["USA"].items()],
    }
    clean = lambda o: ({k: clean(v) for k, v in o.items()} if isinstance(o, dict) else [clean(v) for v in o] if isinstance(o, list)
                       else (None if np.isnan(o) else round(float(o), 2)) if isinstance(o, (float, np.floating)) else o)
    OUT.write_text(json.dumps(clean(data), separators=(",", ":")))
    print(json.dumps(clean(facts), indent=1)); print(clean(data["parts"])); print(OUT.stat().st_size)


if __name__ == "__main__":
    main()
