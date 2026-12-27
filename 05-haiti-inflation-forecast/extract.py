"""Downloads monthly consumer prices and exchange rates for all countries (World Bank, Global Economic Monitor).

The Haitian series published by the BRH (cpi_monthly.csv, fx_monthly.csv) are already in data/.
"""
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
SERIES = {"CPTOTNSXN": "cpi", "DPANUSLCU": "fx"}


def get(url):
    for attempt in range(3):
        try:
            return json.load(urllib.request.urlopen(url, timeout=90))[1] or []
        except OSError:
            if attempt == 2:
                raise


def fetch(args):
    code, year = args
    rows = get(f"https://api.worldbank.org/v2/country/all/indicator/{code}?source=15&format=json&per_page=20000&date={year}M01:{year + 1}M12")
    return [(SERIES[code], x["countryiso3code"], x["date"].replace("M", "-") + "-01", x["value"]) for x in rows if x["value"] is not None]


def main():
    c = get("https://api.worldbank.org/v2/country?format=json&per_page=400")
    real = {x["id"] for x in c if x["region"]["value"] != "Aggregates"}
    with ThreadPoolExecutor(8) as pool:
        rows = sum(pool.map(fetch, [(s, y) for s in SERIES for y in range(1987, 2027, 2)]), [])
    d = pd.DataFrame(rows, columns=["series", "iso", "month", "value"])
    d = d[d.iso.isin(real)].sort_values(["series", "iso", "month"])
    d.to_parquet(DATA / "world_monthly.parquet", index=False, compression="zstd")
    print(len(d), d.iso.nunique())


if __name__ == "__main__":
    main()
