"""Simplifies the 140 commune outlines (CNIGS) for the web map. Usage: python make_map.py <raw folder>"""
import json
import sys
from pathlib import Path

import shapely
from shapely.geometry import mapping, shape
from shapely.geometry.polygon import orient

f = json.loads((Path(sys.argv[1]) / "ab/hti_admin2.geojson").read_text())["features"]
g = shapely.set_precision(shapely.coverage_simplify([shape(x["geometry"]) for x in f], 0.008), 0.0005)


def cw(p):  # D3 expects clockwise outer rings
    parts = [q for q in getattr(p, "geoms", [p]) if q.geom_type == "Polygon" and (q.area > 1e-4 or len(getattr(p, "geoms", [p])) == 1)]
    return shapely.MultiPolygon([orient(q, -1) for q in parts])


out = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"code": x["properties"]["adm2_srcid"]}, "geometry": mapping(cw(p))} for x, p in zip(f, g)]}
dst = Path(__file__).resolve().parents[1] / "output/haiti-communes.json"
dst.write_text(json.dumps(out, separators=(",", ":")))
print(len(f), dst.stat().st_size, sum(p.is_empty for p in g))
