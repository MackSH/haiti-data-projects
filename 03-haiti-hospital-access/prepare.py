"""Step 1. From raw open data to travel times.

Usage: python prepare.py <raw folder>
Raw files: k.gpkg (Kontur population), paho.xlsx (PAHO/WHO facilities), hf.parquet and roads.parquet
(OpenStreetMap, HOT export), ab/hti_admin2.geojson (CNIGS communes), pop2.csv (2024 commune population).
"""
import json
import sqlite3
import sys
import time
from pathlib import Path

import duckdb
import h3
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.spatial import cKDTree
from shapely import STRtree, from_wkb, get_coordinates, points
from shapely.geometry import shape

RAW, HERE = Path(sys.argv[1]), Path(__file__).resolve().parent
KX, KY = 111.32 * np.cos(np.radians(18.9)), 110.6  # km per degree in Haiti
# Assumed driving speeds in km/h, deliberately low; run.py tests half and 1.5 times these values.
SPEED = {"trunk": 45, "primary": 40, "secondary": 30, "tertiary": 20, "unclassified": 15, "residential": 15, "living_street": 10,
         "service": 10, "road": 12, "track": 8, "path": 4, "footway": 4, "pedestrian": 4, "steps": 2, "bridleway": 4}
WALK, OFFROAD = 4.0, 1.3  # km/h and detour factor to reach the first road
DEPT = {1: "Ouest", 2: "Sud-Est", 3: "Nord", 4: "Nord-Est", 5: "Artibonite", 6: "Centre", 7: "Sud", 8: "Grande'Anse", 9: "Nord-Ouest", 10: "Nippes"}
xy = lambda lon, lat: np.c_[np.asarray(lon) * KX, np.asarray(lat) * KY]


def communes():
    f = json.loads((RAW / "ab/hti_admin2.geojson").read_text())["features"]
    return pd.DataFrame([{"code": x["properties"]["adm2_srcid"], "commune": x["properties"]["adm2_name1"], "dept": DEPT[int(x["properties"]["adm1_srcid"][2:])],
                          "geom": shape(x["geometry"])} for x in f])


def locate(com, lon, lat, near=0.02):
    """Commune of each point (nearest one within about 2 km for points on the shore)."""
    tree, out = STRtree(com.geom.values), np.full(len(lon), -1)
    p = points(lon, lat)
    i, j = tree.query(p, predicate="intersects")
    out[i] = j
    miss = np.where(out < 0)[0]
    if len(miss):
        i, j = tree.query_nearest(p[miss], max_distance=near, all_matches=False)
        out[miss[i]] = j
    return out


def facilities(com):
    p = pd.read_excel(RAW / "paho.xlsx", skiprows=[1]).rename(columns=str.strip)
    p = p.rename(columns={"Institution name": "name", "Catégorie": "cat", "Institution_Code": "id", "LatDD": "lat", "LongDD": "lon"})[["name", "cat", "id", "lat", "lon"]]
    n0, miss = len(p), int(p.lat.isna().sum())
    fix = pd.read_csv(HERE / "data/hospital_fixes.csv")
    for r in fix.itertuples():
        nm, _, code = r.name.partition("|")
        k = (p.name == nm) & ((p.id == float(code)) if code else True)
        assert k.sum() >= 1, nm
        if r.action == "drop":
            p = p[~k]
        else:
            p.loc[k, ["lat", "lon"]] = r.lat, r.lon
    p = p.dropna(subset=["lat", "lon"]).reset_index(drop=True)
    c = locate(com, p.lon.values, p.lat.values)
    p["commune"] = np.where(c >= 0, com.commune.values[c], None); p["dept"] = np.where(c >= 0, com.dept.values[c], None)
    # The first digits of the PAHO code give the department: a mismatch means wrong coordinates.
    want = p.id.map(lambda v: DEPT.get(int(str(int(v))[:2]) if str(int(v)).startswith("10") and len(str(int(v))) == 7 else int(str(int(v))[0])) if v == v else None)
    bad = p.dept.isna() | (want.notna() & (want != p.dept))
    print(f"PAHO: {n0} facilities, {miss} without coordinates, {int(bad.sum())} outside the department of their code"); print(p[bad][["name", "cat", "id", "dept"]].to_string())
    p = p[~bad].reset_index(drop=True)
    p["hospital"] = p.cat.isin(["HU", "HD", "HCR", "Hôpital"])
    p["source"] = "PAHO"
    # The PAHO file leaves out whole communes: general hospitals added from OpenStreetMap after manual review.
    e = pd.read_csv(HERE / "data/hospital_additions.csv")
    c = locate(com, e.lon.values, e.lat.values)
    e = e.assign(cat="Hôpital", hospital=True, source="OpenStreetMap", commune=com.commune.values[c], dept=com.dept.values[c])
    d, _ = cKDTree(xy(e.lon, e.lat)).query(xy(p.lon, p.lat))
    p = p[~((~p.hospital) & (d < 1))]  # same site listed as a health centre
    return pd.concat([p, e], ignore_index=True)


def network():
    """Road graph: every vertex is a node, edge weights are driving hours."""
    t = duckdb.sql(f"SELECT highway, geom FROM '{RAW}/roads.parquet'").df()
    t["highway"] = t.highway.str.replace("_link", "")
    t = t[t.highway.isin(SPEED)].reset_index(drop=True)
    pts, line = get_coordinates(from_wkb([bytes(g) for g in t.geom]), return_index=True)
    key = np.round(pts * 1e6).astype(np.int64)
    _, first, node = np.unique(key[:, 0] * 10**10 + key[:, 1], return_index=True, return_inverse=True)
    c = xy(pts[first, 0], pts[first, 1])
    same = line[1:] == line[:-1]
    a, b = node[:-1][same], node[1:][same]
    km = np.hypot(*(c[a] - c[b]).T)
    h = np.maximum(km, 1e-6) / t.highway.map(SPEED).values[line[1:][same]]
    n = len(c)
    # keep the fastest of duplicated edges
    o = np.lexsort((h, np.maximum(a, b), np.minimum(a, b))); lo, hi, h = np.minimum(a, b)[o], np.maximum(a, b)[o], h[o]
    u = np.r_[True, (lo[1:] != lo[:-1]) | (hi[1:] != hi[:-1])] & (lo != hi)
    G = csr_matrix((h[u], (lo[u], hi[u])), shape=(n, n))
    k, lab = connected_components(G, directed=False)
    size = np.bincount(lab)
    keep = np.where(size[lab] >= 500)[0]  # stray fragments are ignored; islands are kept
    print(f"network: {n} nodes, {k} parts, {len(keep) / n:.1%} kept, {km.sum():.0f} km")
    return G[keep][:, keep], c[keep]


def snap(tree, lon, lat):
    d, i = tree.query(xy(lon, lat))
    return i, d * OFFROAD / WALK


if __name__ == "__main__":
    t0 = time.time()
    com = communes()
    pop = pd.read_csv(RAW / "pop2.csv").set_index("ADM2_PCODE").T_TL
    com["pop2024"] = com.code.map(pop)
    assert com.pop2024.notna().all()
    f = facilities(com)
    cells = pd.read_sql("SELECT h3, population AS pop FROM population", sqlite3.connect(RAW / "k.gpkg"))
    ll = np.array([h3.cell_to_latlng(x) for x in cells.h3]); cells["lat"], cells["lon"] = ll[:, 0], ll[:, 1]
    j = locate(com, cells.lon.values, cells.lat.values)
    print("cells outside the country", (j < 0).sum(), cells["pop"][j < 0].sum())
    cells, j = cells[j >= 0].reset_index(drop=True), j[j >= 0]
    cells["code"] = com.code.values[j]
    # Rescale the grid to the official 2024 population of each commune.
    cells["pop"] *= cells.code.map(com.set_index("code").pop2024) / cells.groupby("code")["pop"].transform("sum")

    G, xyn = network(); tree = cKDTree(xyn)
    ci, cw = snap(tree, cells.lon, cells.lat)
    fi, fw = snap(tree, f.lon, f.lat)
    hosp = np.where(f.hospital)[0]
    dh = cKDTree(xy(f.lon[hosp], f.lat[hosp])).query(xy(f.lon, f.lat))[0]
    cand = np.where(~f.hospital & f.cat.isin(["CAL", "CSL"]) & (dh > 3))[0]
    print("hospitals", len(hosp), "candidates", len(cand))
    use = np.r_[hosp, cand]
    T = np.full((len(use), len(cells)), np.inf, dtype=np.float32)
    for k in range(0, len(use), 25):
        T[k:k + 25] = dijkstra(G, directed=False, indices=fi[use[k:k + 25]], limit=12)[:, ci]
    T += cw[None, :]
    T += fw[use][:, None]
    # Walking straight to a facility can beat the road for very close cells.
    D = np.hypot((cells.lon.values[None] - f.lon.values[use][:, None]) * KX, (cells.lat.values[None] - f.lat.values[use][:, None]) * KY)
    T = np.where(D < 3, np.minimum(T, D * OFFROAD / WALK), T)
    out = HERE / "data"
    np.savez_compressed(out / "travel_time.npz", minutes=np.where(np.isfinite(T), np.minimum(np.round(T * 60), 65000), 65535).astype(np.uint16), walk=np.round(cw * 60).astype(np.uint16))
    f.iloc[use].assign(row=range(len(use))).round(5).to_csv(out / "facilities.csv", index=False)
    cells.round({"pop": 2, "lat": 5, "lon": 5}).to_csv(out / "cells.csv.gz", index=False)
    com.drop(columns="geom").to_csv(out / "communes.csv", index=False)
    print(f"{time.time() - t0:.0f} s")
