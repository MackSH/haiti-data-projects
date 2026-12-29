"""Downloads the public Online Retail II transactions and keeps the columns used here.

Usage: python prepare.py     (writes data/sales.csv.gz)
"""
import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

URL = "https://www.kaggle.com/api/v1/datasets/download/mashlyn/online-retail-ii-uci"
OUT = Path(__file__).resolve().parent / "data/sales.csv.gz"

raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "data-project"})).read()
with zipfile.ZipFile(io.BytesIO(raw)) as z:
    df = pd.read_csv(z.open(z.namelist()[0]), dtype={"Invoice": str, "StockCode": str})
df.columns = ["invoice", "code", "product", "quantity", "date", "price", "customer", "country"]
df["customer"] = df.customer.astype("Int64")
df.to_csv(OUT, index=False, compression={"method": "gzip", "mtime": 0})
print(f"{len(df):,} rows written to {OUT.name}")
