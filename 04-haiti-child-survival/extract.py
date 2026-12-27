"""Downloads the public data used by run.py into data/. Takes about one minute.

World Bank API (UN IGME, WHO/UNICEF, JMP series), WHO Global Health Observatory, DHS Program through HDX.
"""
import json
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parent / "data"
WB = {
    "u5": "SH.DYN.MORT", "nmr": "SH.DYN.NMRT", "births_rate": "SP.DYN.CBRT.IN", "pop": "SP.POP.TOTL", "gdp": "NY.GDP.PCAP.PP.KD",
    "dtp3": "SH.IMM.IDPT", "measles": "SH.IMM.MEAS", "skilled_birth": "SH.STA.BRTC.ZS", "sanitation": "SH.STA.BASS.ZS",
    "water": "SH.H2O.BASW.ZS", "public_health_ppp": "SH.XPD.GHED.PP.CD",
}
GHO = "https://ghoapi.azureedge.net/api/"
HDX = "https://data.humdata.org/dataset/92f1962a-f7ff-45a6-9ae1-32200a316bd5/resource/"
DHS = {
    "mobile": HDX + "9dbe58a6-7014-48e8-9de6-52c115d28461/download/dhs-mobile_subnational_hti.csv",
    "mortality": HDX + "e5a26dbd-60f5-4bf8-976d-a2e89cc1d331/download/child-mortality-rates_subnational_hti.csv",
}


def get(url):
    for attempt in range(3):
        try:
            return json.load(urllib.request.urlopen(url, timeout=80))
        except OSError:
            if attempt == 2:
                raise


def world_bank(key):
    r = get(f"https://api.worldbank.org/v2/country/all/indicator/{WB[key]}?format=json&per_page=10000&date=2000:2024")[1]
    return [(x["countryiso3code"], int(x["date"]), key, x["value"]) for x in r if x["value"] is not None and x["countryiso3code"]]


def who(code):
    q = urllib.parse.quote("SpatialDim eq 'HTI'")
    return pd.DataFrame(get(f"{GHO}{code}?$filter={q}")["value"])


def main():
    DATA.mkdir(exist_ok=True)
    c = get("https://api.worldbank.org/v2/country?format=json&per_page=400")[1]
    c = pd.DataFrame([(x["id"], x["name"]) for x in c if x["region"]["value"] != "Aggregates"], columns=["iso", "country"])
    with ThreadPoolExecutor(6) as pool:
        rows = sum(pool.map(world_bank, WB), [])
    w = pd.DataFrame(rows, columns=["iso", "year", "indicator", "value"]).merge(c, on="iso")
    w.sort_values(["indicator", "iso", "year"]).to_csv(DATA / "world.csv.gz", index=False, float_format="%.6g")

    u = who("MDG_0000000007")
    u = u[u.Dim1.eq("SEX_BTSX") & u.TimeDim.ge(2000)].rename(columns={"TimeDim": "year", "Dim3": "wealth", "NumericValue": "value", "Low": "low", "High": "high"})
    u["wealth"] = u.wealth.str.removeprefix("WEALTHQUINTILE_")
    u[["year", "wealth", "value", "low", "high"]].sort_values(["year", "wealth"]).to_csv(DATA / "who_under_five.csv", index=False, float_format="%.3f")

    names = {x["Code"]: x["Title"] for x in get(GHO + "DIMENSION/CHILDCAUSE/DimensionValues")["value"]}
    m = who("MORT_100").rename(columns={"TimeDim": "year", "NumericValue": "deaths", "Low": "low", "High": "high"})
    m["cause"] = m.Dim3.map(names)
    m[["year", "cause", "deaths", "low", "high"]].sort_values(["year", "cause"]).to_csv(DATA / "who_causes.csv", index=False)

    keep = {"Under-five mortality rate": "u5", "Neonatal mortality rate": "nmr", "Place of delivery: Health facility": "facility_birth", "Fully vaccinated (8 basic antigens)": "full_vaccination"}
    d = pd.concat([pd.read_csv(DHS[k], low_memory=False) for k in DHS])
    d = d[d.Indicator.isin(keep) & d.SurveyYear.astype(str).eq("2016")]
    d = d[~d.Indicator.str.contains("mortality") | d.ByVariableLabel.eq("Ten years preceding the survey")]
    d = d.assign(indicator=d.Indicator.map(keep), low=pd.to_numeric(d.CILow), high=pd.to_numeric(d.CIHigh), value=pd.to_numeric(d.Value))
    d = d.rename(columns={"Location": "area", "ByVariableLabel": "period"}).sort_values(["indicator", "area", "low"])
    d.drop_duplicates(["indicator", "area"])[["indicator", "area", "value", "low", "high", "period"]].to_csv(DATA / "dhs_2016_areas.csv", index=False)


if __name__ == "__main__":
    main()
