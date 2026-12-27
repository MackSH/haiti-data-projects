"""Child survival in Haiti: gap to similar countries, causes, areas, and the pace needed to reach the 2030 target."""
import json
from pathlib import Path

import duckdb
import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output/haiti-child-survival.json"
TARGET = 25  # SDG 3.2: under-five deaths per 1,000 live births by 2030
SHOW = {"SEN": "Senegal", "KHM": "Cambodia", "NPL": "Nepal", "TGO": "Togo"}


def main():
    con = duckdb.connect()
    con.execute((HERE / "sql/01_staging.sql").read_text().format(data=HERE / "data"))
    checks = con.execute((HERE / "sql/02_quality_checks.sql").read_text()).df()
    print(checks.to_string(index=False))
    assert checks.violations.sum() == 0, "quality checks failed"
    df = lambda q: con.execute(q).df()

    h = df("SELECT * FROM wide WHERE iso = 'HTI' ORDER BY year").set_index("year")
    path = df("SELECT * FROM peer_path ORDER BY year").set_index("year")
    peers = df("""SELECT p.iso, p.country, p.u5_2000 AS u0, w.u5 AS u1, 100 * ln(p.u5_2000 / w.u5) / 24 AS pace
        FROM peers p JOIN wide w USING (iso) WHERE w.year = 2024 ORDER BY pace DESC""")
    births = h.births_rate * h["pop"] / 1000

    # Haiti's 2000 level on the median path of the peers. 2010 is left out: earthquake deaths are not a health policy gap.
    alt = h.u5[2000] * path.ratio
    extra = ((h.u5 - alt) / 1000 * births).drop([2000, 2010])
    pace = lambda a, b: 100 * np.log(h.u5[a] / h.u5[b]) / (b - a)
    now, u = pace(2014, 2024), h.u5[2024]

    band = df("SELECT year, value, low, high FROM who_u5 WHERE wealth = 'TOTL' ORDER BY year")
    wealth = df("SELECT wealth, value, low, high FROM who_u5 WHERE year = 2024 AND wealth <> 'TOTL' ORDER BY wealth")
    causes = df("SELECT cause, deaths, low, high, deaths / sum(deaths) OVER () * 100 AS share FROM causes WHERE year = 2024 ORDER BY deaths DESC")
    areas = df("SELECT * FROM areas ORDER BY indicator, value")
    cover = df("""SELECT l.indicator, any_value(h.value) AS haiti, any_value(h.year) AS year, median(l.value) AS peers, count(*) AS n,
          min(l.value) AS lo, max(l.value) AS hi
        FROM latest l JOIN peers USING (iso) JOIN (SELECT * FROM latest WHERE iso = 'HTI') h USING (indicator)
        WHERE l.indicator IN ('dtp3', 'measles', 'skilled_birth', 'sanitation', 'water', 'public_health_ppp') GROUP BY l.indicator ORDER BY l.indicator""")
    cause = causes.set_index("cause").share
    facts = {
        "u5_2000": h.u5[2000], "u5": u, "low": band.low.iloc[-1], "high": band.high.iloc[-1], "nmr": h.nmr[2024], "births": births[2024],
        "deaths": u * births[2024] / 1000, "one_in": 1000 / u, "newborn_share": 100 * h.nmr[2024] / u, "pace": now, "pace_all": pace(2000, 2024),
        "pace_needed": 100 * np.log(u / TARGET) / 6, "target_year": 2024 + 100 * np.log(u / TARGET) / now, "peers": len(peers),
        "peers_u5": alt[2024], "extra_total": extra.sum(), "extra_2024": extra[2024], "haiti_rank": int((peers.pace > pace(2000, 2024)).sum()) + 1,
        "pneumonia_diarrhoea": cause["Acute lower respiratory infections"] + cause["Diarrhoeal diseases"],
        "birth_related": cause[["Prematurity", "Birth asphyxia and birth trauma", "Sepsis and other infectious conditions of the newborn"]].sum(),
    }
    names = {iso: df(f"SELECT year, u5 FROM wide WHERE iso = '{iso}' ORDER BY year").u5.tolist() for iso in SHOW}
    out = {"facts": facts, "years": h.index.tolist(), "band": band.to_dict("records"), "alt": alt.tolist(), "countries": names,
           "peers": peers.to_dict("records"), "wealth": wealth.to_dict("records"), "causes": causes.to_dict("records"),
           "areas": areas.drop(columns="period").to_dict("records"), "cover": cover.to_dict("records")}

    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, list):
            return [clean(v) for v in o]
        if isinstance(o, np.generic):
            o = o.item()
        return (None if np.isnan(o) else round(o, 3)) if isinstance(o, float) else o

    OUT.write_text(json.dumps(clean(out), ensure_ascii=False, separators=(",", ":")))
    for k, v in facts.items():
        print(f"{k:22}{v:12.1f}")
    print(peers.round(1).to_string(), wealth.round(1).to_string(), cover.round(1).to_string(), causes.round(1).to_string(), sep="\n")
    print(areas[["indicator", "area", "value", "low", "high"]].to_string())


if __name__ == "__main__":
    main()
