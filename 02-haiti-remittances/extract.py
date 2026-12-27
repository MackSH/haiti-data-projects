"""Turns the BRH workbook (one sheet per fiscal year, months in columns) and two BRH PDF tables into tidy CSVs.

Usage: python extract.py <folder with tsc.xlsx, fx.pdf, ipc.pdf>
Sources: https://www.brh.ht/statistiques/bdp-et-commerce-exterieur/ and https://www.brh.ht/statistiques/secteur-reel/
"""
import datetime as dt
import re
import sys
from pathlib import Path

import openpyxl
import pandas as pd
import pymupdf

SRC, OUT = Path(sys.argv[1]), Path(__file__).resolve().parent / "data"
MONTHS = {m: i for i, ms in enumerate(["jan janv janvier", "feb fev févr fév fevrier février", "mar mars", "apr avr avril", "may mai", "jun juin",
                                       "jul juil juillet", "aug aout août", "sep sept septembre", "oct octobre", "nov novembre",
                                       "dec déc decembre décembre"], 1) for m in ms.split()}


def workbook():
    rows = []
    for ws in openpyxl.load_workbook(SRC / "tsc.xlsx", data_only=True):
        flow, months = None, {}
        for r in ws.iter_rows(values_only=True):
            first = next((str(x).strip() for x in r if x is not None), "")
            if first.upper().startswith("TRANSFERTS"):
                flow = "received" if "REÇUS" in first.upper() else "sent"
                months = {}
                continue
            dates = {i: x for i, x in enumerate(r) if isinstance(x, dt.datetime)}
            if len(dates) >= 6:
                months = dates
                continue
            if not months or not first:
                continue
            for i, m in months.items():
                v = r[i]
                if isinstance(v, (int, float)) and v:
                    rows.append((ws.title.strip(), flow, m.date().replace(day=1), re.sub(r"\s+", " ", first).upper(), float(v)))
    return pd.DataFrame(rows, columns=["sheet", "flow", "month", "label", "value"])


def fx():
    t = "\n".join(p.get_text() for p in pymupdf.open(SRC / "fx.pdf"))
    out = []
    for m, y, avg in re.findall(r"([^\W\d]+)\.?\s?[- ]\s?(?:20)?(\d{2})\s+(n/d|[\d,.]+)\s+[\d,.]+", t):
        k = MONTHS.get(m.lower())
        if k and avg != "n/d":
            y = int(y)
            out.append((dt.date(1900 + y if y >= 90 else 2000 + y, k, 1), float(avg.replace(",", "."))))
    return pd.DataFrame(out, columns=["month", "htg_per_usd"]).drop_duplicates("month").sort_values("month")


def cpi():
    """Consumer price index (IHSI, base 2017-2018 = 100), January 2022 onwards."""
    t = "\n".join(p.get_text() for p in pymupdf.open(SRC / "ipc.pdf"))
    out, year = [], None
    for y, m, v in re.findall(r"(?:(20\d{2}) )?([^\W\d]+)\n([\d.]+)\n-?[\d.]+\n-?[\d.]+", t):
        year = int(y) if y else year
        if m.lower() in MONTHS:
            out.append((dt.date(year, MONTHS[m.lower()], 1), float(v)))
    return pd.DataFrame(out, columns=["month", "cpi"])


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    w = workbook(); w.to_csv(OUT / "transfers.csv", index=False)
    f = fx(); f.to_csv(OUT / "fx_monthly.csv", index=False)
    c = cpi(); c.to_csv(OUT / "cpi_monthly.csv", index=False)
    print("cpi", len(c), c.month.min(), c.month.max())
    print(len(w), w.month.min(), w.month.max(), "| fx", len(f), f.month.min(), f.month.max())
