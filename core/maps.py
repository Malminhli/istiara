"""خرائط المدينة المنورة: حدود الأحياء الحقيقية، واختيار الحي، وتحديد نقطة التسليم."""
import json
import math
from functools import lru_cache
from pathlib import Path

import folium
from folium.plugins import LocateControl

DATA = Path(__file__).resolve().parent.parent / "data" / "madinah.json"
HARAM = "الحرم الشريف"
CENTER = (24.4672, 39.6111)

STREETS = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
SATELLITE = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"


@lru_cache(maxsize=1)
def districts():
    """يرجّع قائمة الأحياء بإحداثيات (خط عرض، خط طول) بدل الكيلومترات المخزنة في الملف."""
    raw = json.loads(DATA.read_text(encoding="utf-8"))
    m = raw["meta"]

    def to_ll(x, y):
        return (m["lat0"] - y / m["ky"], m["lon0"] + x / m["kx"])

    out = []
    for d in raw["d"]:
        rings = [[to_ll(x, y) for x, y in r] for r in d["r"]]
        lats = [p[0] for r in rings for p in r]
        lons = [p[1] for r in rings for p in r]
        out.append({"name": d["n"], "area": d["a"], "rings": rings, "label": to_ll(d["lx"], d["ly"]),
                    "bbox": (min(lats), min(lons), max(lats), max(lons))})
    return out


def names():
    return sorted((d["name"] for d in districts() if d["name"] != HARAM))


def _inside(lat, lon, ring):
    c = False
    j = len(ring) - 1
    for i in range(len(ring)):
        yi, xi = ring[i]
        yj, xj = ring[j]
        if (yi > lat) != (yj > lat) and lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
            c = not c
        j = i
    return c


def which_hood(lat, lon):
    for d in districts():
        if d["name"] != HARAM and any(_inside(lat, lon, r) for r in d["rings"]):
            return d["name"]
    return None


def get(name):
    return next((d for d in districts() if d["name"] == name), None)


def _base(location, zoom):
    m = folium.Map(location=location, zoom_start=zoom, tiles=None, control_scale=True, min_zoom=11, max_zoom=19)
    folium.TileLayer(STREETS, attr="© OpenStreetMap", name="شوارع", max_zoom=19).add_to(m)
    folium.TileLayer(SATELLITE, attr="Tiles © Esri", name="قمر صناعي (البيوت)", max_zoom=19).add_to(m)
    LocateControl(strings={"title": "وين أنا تقريباً"}, flyTo=True, keepCurrentZoomLevel=False).add_to(m)
    return m


def _style(selected):
    def f(feat):
        n = feat["properties"]["name"]
        if n == selected:
            return {"fillColor": "#57e3d8", "color": "#137a6f", "weight": 2, "fillOpacity": 1}
        if n == HARAM:
            return {"fillColor": "#4f29b7", "color": "#2a1361", "weight": 1, "fillOpacity": 1}
        return {"fillColor": "#f1eeff", "color": "#6b47d6", "weight": 1, "fillOpacity": 1}
    return f


def geojson():
    feats = []
    for d in districts():
        feats.append({"type": "Feature", "properties": {"name": d["name"]},
                      "geometry": {"type": "MultiPolygon",
                                   "coordinates": [[[[lon, lat] for lat, lon in r]] for r in d["rings"]]}})
    return {"type": "FeatureCollection", "features": feats}


def labels_for(zoom, bounds=None, selected=None):
    """أسماء الأحياء اللي تنكتب على الخريطة: كل ما قرّبت، تطلع أسماء أكثر، وما تتداخل."""
    fg = folium.FeatureGroup(name="أسماء الأحياء")
    mpp = 156543.03 * math.cos(math.radians(CENTER[0])) / (2 ** zoom)  # متر لكل بكسل
    placed = []
    order = sorted(districts(), key=lambda d: (d["name"] != selected, -d["area"]))
    for d in order:
        la0, lo0, la1, lo1 = d["bbox"]
        if bounds:
            (s, w), (n, e) = bounds
            if la1 < s or la0 > n or lo1 < w or lo0 > e:
                continue
        w_px = (lo1 - lo0) * 111320 * math.cos(math.radians(la0)) / mpp
        h_px = (la1 - la0) * 110570 / mpp
        tw = len(d["name"]) * 7.5 + 10
        mine = d["name"] == selected
        if not mine and (w_px < tw * 1.3 or h_px < 26):
            continue
        lat, lon = d["label"]
        px, py = lon * 111320 * math.cos(math.radians(lat)) / mpp, -lat * 110570 / mpp
        rect = (px - tw / 2, py - 10, tw, 20)
        if not mine and any(rect[0] < q[0] + q[2] and q[0] < rect[0] + rect[2] and rect[1] < q[1] + q[3] and q[1] < rect[1] + rect[3] for q in placed):
            continue
        placed.append(rect)
        color = "#1f1a33" if mine else ("#ffffff" if d["name"] == HARAM else "#2d2840")
        weight = 700 if mine or d["name"] == HARAM else 400
        hc = "#57e3d8" if mine else ("#4f29b7" if d["name"] == HARAM else "#f1eeff")
        halo = f"0 0 3px {hc},0 0 3px {hc},0 0 2px {hc},0 0 1px {hc}"
        html = (f'<div style="transform:translate(-50%,-50%);white-space:nowrap;direction:rtl;font:{weight} 13px \'IBM Plex Sans Arabic\',sans-serif;'
                f'color:{color};text-shadow:{halo}">{d["name"]}</div>')
        folium.Marker((lat, lon), icon=folium.DivIcon(html=html, icon_size=(0, 0)), interactive=False).add_to(fg)
    return fg


def bounds_all():
    ds = [d for d in districts()]
    return [[min(d["bbox"][0] for d in ds), min(d["bbox"][1] for d in ds)], [max(d["bbox"][2] for d in ds), max(d["bbox"][3] for d in ds)]]


def hood_map(selected=None):
    """خريطة اختيار الحي بنفس شكل نسخة HTML: خلفية بيضاء، والأحياء بنفسجي فاتح، والحي المختار تركواز، والحرم بنفسجي."""
    m = folium.Map(location=CENTER, zoom_start=11, tiles=None, zoom_control="bottomleft", min_zoom=10, max_zoom=17,
                   attribution_control=False)
    m.get_root().header.add_child(folium.Element(
        "<style>.leaflet-container{background:#fff!important;font-family:'IBM Plex Sans Arabic',sans-serif}"
        ".leaflet-bar a{width:44px!important;height:44px!important;line-height:44px!important;font-size:20px!important;color:#1f1a33!important}"
        ".leaflet-bar{border:1.5px solid #d9d6e4!important;border-radius:10px!important;box-shadow:0 2px 11px rgba(40,20,90,.08)!important;overflow:hidden}</style>"))
    folium.GeoJson(geojson(), name="الأحياء", style_function=_style(selected),
                   highlight_function=lambda f: {"fillColor": "#e2dcfa", "fillOpacity": 1}).add_to(m)
    m.fit_bounds(bounds_all())
    return m


def spot_map(hood, point=None, editable=True):
    """خريطة نقطة التسليم داخل الحي: قرّب تطلع الشوارع، واختر «قمر صناعي» تشوف البيوت."""
    d = get(hood)
    center = point or (d["label"] if d else CENTER)
    m = _base(center, 17 if point else 16)
    if d:
        for r in d["rings"]:
            folium.Polygon(r, color="#137a6f", weight=3, fill=True, fill_color="#57e3d8", fill_opacity=0.08, interactive=False).add_to(m)
    if point:
        folium.Marker(point, icon=folium.Icon(color="purple", icon="map-marker", prefix="fa"),
                      tooltip="نقطة التسليم" if editable else "المكان").add_to(m)
    folium.LayerControl(position="topright").add_to(m)
    return m


def gmaps(lat, lon):
    return f"https://www.google.com/maps?q={lat:.6f},{lon:.6f}"
