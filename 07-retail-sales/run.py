"""Where does the turnover of a shop come from, and which customers is it losing?

Usage: python run.py        (reads ./data, writes ../output/retail-sales.json)
"""
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "output/retail-sales.json"
END = pd.Timestamp("2011-12-10")


def clean(raw):
    """Returns (sales lines, returned lines) and what was removed."""
    log = {"rows": len(raw)}
    # The source file has two yearly sheets that both contain 1-9 December 2010
    overlap = raw.date.between("2010-12-01", "2010-12-10") & raw.duplicated()
    raw = raw[~overlap]
    log["overlap"] = int(overlap.sum())
    # Postage, fees, manual adjustments and tests are not products
    product = raw.code.str.match(r"^\d{5}", na=False)
    log["not_products"] = int((~product).sum())
    d = raw[product & (raw.price > 0)].copy()
    log["free_or_stock"] = int(product.sum() - len(d))
    cancel = d.invoice.str.startswith("C")
    sales, returns = d[~cancel & (d.quantity > 0)], d[cancel]
    # An order entered then cancelled in full is a typing mistake, not a sale and a return
    big = returns[(returns.quantity <= -1000) & returns.customer.notna()]
    key = ["customer", "code", "quantity"]
    mistakes = sales.merge(big.assign(quantity=-big.quantity)[key], on=key)[key].drop_duplicates()
    drop_s = sales.set_index(key).index.isin(mistakes.set_index(key).index)
    drop_r = returns.assign(quantity=-returns.quantity).set_index(key).index.isin(mistakes.set_index(key).index)
    log["mistakes"] = int(drop_s.sum())
    sales, returns = sales[~drop_s].copy(), returns[~drop_r].copy()
    for x in (sales, returns):
        x["value"] = x.quantity.abs() * x.price
    sales["month"] = sales.date.dt.to_period("M")
    log["kept"] = len(sales)
    return sales, returns, log


def segments(sales):
    """Recency, frequency, value: one row per identified customer."""
    c = sales.dropna(subset=["customer"]).groupby("customer").agg(
        last=("date", "max"), first=("date", "min"), orders=("invoice", "nunique"), value=("value", "sum"))
    c["days"] = (END - c["last"]).dt.days
    recent_year = sales[sales.date >= END - pd.Timedelta(days=365)].groupby("customer").value.sum()
    before = sales[sales.date < END - pd.Timedelta(days=365)].groupby("customer").value.sum()
    c["last12"], c["before"] = recent_year.reindex(c.index).fillna(0), before.reindex(c.index).fillna(0)
    q = c.value.quantile(0.8)

    def label(r):
        if r.days <= 90 and r.orders >= 5 and r.value >= q:
            return "champions"
        if r.days <= 90 and r.orders >= 2:
            return "loyal"
        if r.days <= 90:
            return "new"
        if r.days <= 180:
            return "cooling"
        if r.orders >= 3:
            return "at_risk"
        return "lost"
    c["segment"] = c.apply(label, axis=1)
    return c


def share_for(values, target=0.8):
    s = values.sort_values(ascending=False).cumsum() / values.sum()
    return 100 * (int((s < target).sum()) + 1) / len(s)


def season_test(sales, n=100):
    """Would last autumn's best sellers have been the right stock for this autumn?"""
    def autumn(y):
        a = sales[sales.date.between(f"{y}-09-01", f"{y}-11-30 23:59")]
        return a.groupby("code").value.sum().sort_values(ascending=False)
    a, b = autumn(2010), autumn(2011)
    top = a.head(n).index
    return {"n": n, "in_top100": int(top.isin(b.head(100).index).sum()), "in_top300": int(top.isin(b.head(300).index).sum()),
            "gone": int((~top.isin(b.index)).sum()), "share_next": round(100 * b.reindex(top).fillna(0).sum() / b.sum(), 1),
            "share_then": round(100 * a.head(n).sum() / a.sum(), 1)}


def main():
    raw = pd.read_csv(HERE / "data/sales.csv.gz", parse_dates=["date"], dtype={"invoice": str, "code": str})
    sales, returns, log = clean(raw)
    assert sales.value.gt(0).all() and sales.date.max() < END and len(sales) > 900_000
    total = sales.value.sum()
    year = lambda a, b: float(sales[sales.date.between(a, b)].value.sum())
    y1, y2 = year("2009-12-01", "2010-11-30 23:59"), year("2010-12-01", "2011-11-30 23:59")

    monthly = sales.groupby("month").agg(value=("value", "sum"), orders=("invoice", "nunique"), customers=("customer", "nunique"))
    monthly = monthly[monthly.index < pd.Period("2011-12")]
    names = sales.sort_values("date").groupby("code")["product"].last().str.strip().str.title()
    prod = sales.groupby("code").value.sum().sort_values(ascending=False)
    ret = returns.groupby("code").value.sum()
    cust = segments(sales)
    known = sales.customer.notna()

    seg = cust.groupby("segment").agg(customers=("value", "size"), value=("value", "sum"), last12=("last12", "sum"), days=("days", "median"))
    at_risk = cust[cust.segment == "at_risk"].sort_values("value", ascending=False)

    # Cohorts: of the customers who first bought in a month, how many order again later
    k = sales[known][["customer", "month"]].drop_duplicates()
    first = k.groupby("customer").month.min().rename("first")
    k = k.join(first, on="customer")
    k["age"] = (k.month - k["first"]).apply(lambda o: o.n)
    size = k[k.age == 0].groupby("first").size()
    coh = k.groupby(["first", "age"]).size()
    cohorts = [{"cohort": str(c), "age": int(a), "pct": round(100 * n / size[c], 1), "size": int(size[c])}
               for (c, a), n in coh.items() if pd.Period("2010-01") <= c <= pd.Period("2011-06") and 1 <= a <= 12 and c + a < pd.Period("2011-12")]
    ages = pd.DataFrame(cohorts).groupby("age").pct.mean()

    countries = sales.groupby("country").value.sum().sort_values(ascending=False)
    autumn = lambda y: sales[sales.date.between(f"{y}-09-01", f"{y}-11-30 23:59")].value.sum()
    top_autumn = sales[sales.date.between("2011-09-01", "2011-11-30 23:59")].groupby("code").agg(value=("value", "sum"), units=("quantity", "sum"))

    out = {
        "facts": {
            "clean": log, "total": round(total), "year1": round(y1), "year2": round(y2), "growth": round(100 * (y2 / y1 - 1), 1),
            "orders": int(sales.invoice.nunique()), "customers": int(len(cust)), "products": int(len(prod)),
            "products_80": round(share_for(prod), 1), "customers_80": round(share_for(cust.value), 1),
            "unknown_share": round(100 * sales[~known].value.sum() / total, 1),
            "return_share": round(100 * returns.value.sum() / total, 1),
            "repeat_share": round(100 * (cust.orders > 1).mean(), 1),
            "autumn_share": round(100 * autumn(2011) / y2, 1),
            "basket": round(float(sales.groupby("invoice").value.sum().median()), 1),
            "month1": round(float(ages.loc[1]), 1), "month12": round(float(ages.loc[12]), 1),
            "at_risk_n": int(len(at_risk)), "at_risk_year": round(float(at_risk.before.sum())),
            "uk_share": round(100 * countries.iloc[0] / countries.sum(), 1),
        },
        "monthly": [{"m": str(m), "value": round(float(r.value)), "orders": int(r.orders), "customers": int(r.customers)} for m, r in monthly.iterrows()],
        "segments": [{"key": s, "customers": int(r.customers), "value": round(float(r.value)), "last12": round(float(r.last12)), "days": int(r.days)} for s, r in seg.iterrows()],
        "products": [{"code": c, "name": names[c], "value": round(float(v)), "share": round(100 * v / total, 2),
                      "returned_pct": round(100 * float(ret.get(c, 0)) / v, 1)} for c, v in prod.head(20).items()],
        "pareto": [{"pct_products": p, "pct_sales": round(100 * float(prod.head(max(1, round(len(prod) * p / 100))).sum() / prod.sum()), 1)} for p in range(0, 101, 5)],
        "at_risk": [{"customer": int(i), "value": round(float(r.value)), "orders": int(r.orders), "days": int(r.days)} for i, r in at_risk.head(25).iterrows()],
        "cohorts": cohorts,
        "countries": [{"country": c, "value": round(float(v))} for c, v in countries.head(8).items()],
        "stock": [{"code": c, "name": names[c], "value": round(float(r.value)), "units": int(r.units)} for c, r in top_autumn.sort_values("value", ascending=False).head(20).iterrows()],
        "season_test": season_test(sales),
    }
    out["pareto"][0]["pct_sales"] = 0.0
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False))
    print(json.dumps(out["facts"], indent=1))
    for k_ in ("segments", "season_test"):
        print(k_, out[k_])
    print([(p["name"], p["share"], p["returned_pct"]) for p in out["products"][:8]])


if __name__ == "__main__":
    main()
