"""خرائط المدينة المنورة: حدود الأحياء الحقيقية، وتحديد موقع البيت، ونقطة التسليم."""
import json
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


def spot_map(center, point=None, hood=None, editable=True, zoom=None, label="نقطة التسليم"):
    """خريطة بالشوارع والبيوت: قرّب تطلع الشوارع، واختر «قمر صناعي» تشوف البيوت.
    center: وين تفتح الخريطة، point: الدبوس، hood: نرسم حدود الحي إذا اسمه موجود في بيانات الأحياء."""
    d = get(hood) if hood else None
    center = point or center or (d["label"] if d else CENTER)
    m = _base(center, zoom or (18 if point else 16))
    if d:
        for r in d["rings"]:
            folium.Polygon(r, color="#1f5e45", weight=3, fill=True, fill_color="#c9a44c", fill_opacity=0.08, interactive=False).add_to(m)
    if point:
        folium.Marker(point, icon=folium.Icon(color="darkgreen", icon="home" if label == "بيتك" else "map-marker", prefix="fa"),
                      tooltip=label if editable else "المكان").add_to(m)
    folium.LayerControl(position="topright").add_to(m)
    return m


def gmaps(lat, lon):
    return f"https://www.google.com/maps?q={lat:.6f},{lon:.6f}"
