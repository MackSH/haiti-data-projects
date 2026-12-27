"""Builds data/cases.csv, data/rain.csv and data/departments.csv from the raw downloads.

Raw folder: cholera_weekly.csv (haitipkg, weekly suspected cases by department) and rainfall.csv (WFP CHIRPS, HDX hti-rainfall-subnat-full.csv).
Usage: python prepare.py <raw folder>
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RAW = Path(sys.argv[1])
CODES = {"Ouest": "HT01", "Sud-Est": "HT02", "Nord": "HT03", "Nord-Est": "HT04", "Artibonite": "HT05", "Centre": "HT06", "Sud": "HT07",
         "Grand'Anse": "HT08", "Nord-Ouest": "HT09", "Nippes": "HT10"}

c = pd.read_csv(RAW / "cholera_weekly.csv").rename(columns={"date_saturday": "week", "Sud Est": "Sud-Est", "Nord Est": "Nord-Est", "Nord Ouest": "Nord-Ouest"})
c.melt("week", list(CODES), "dept", "cases").sort_values(["week", "dept"]).to_csv(HERE / "data/cases.csv", index=False)

r = pd.read_csv(RAW / "rainfall.csv", usecols=["date", "adm_level", "PCODE", "rfh", "rfh_avg"], parse_dates=["date"])
r = r[(r.adm_level == 1) & r.date.between("2010-01-01", "2019-03-01")]
r["dept"] = r.PCODE.map({v: k for k, v in CODES.items()})
r = r.rename(columns={"date": "start", "rfh": "rain", "rfh_avg": "normal"})[["start", "dept", "rain", "normal"]]
r.sort_values(["start", "dept"]).to_csv(HERE / "data/rain.csv", index=False, float_format="%.1f")

p = pd.read_csv(HERE.parent / "03-haiti-hospital-access/data/communes.csv")
p = p.assign(dept=p.dept.replace("Grande'Anse", "Grand'Anse")).groupby("dept", as_index=False).pop2024.sum()
p.assign(code=p.dept.map(CODES)).to_csv(HERE / "data/departments.csv", index=False)
print(len(c), len(r), p.to_string())
