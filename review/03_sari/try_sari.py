"""جرّب كود ساري بنفسك.   شغّله من مجلد المشروع:   python review/03_sari/try_sari.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import maps, store

print("1) عدد الأحياء:", len(maps.names()), "· أول خمسة:", maps.names()[:5])

print("\n2) الدبوس في أي حي؟")
for name, pt in [("نقطة في المناخة", (24.4694, 39.6047)), ("نقطة في قربان", (24.4477, 39.6266)),
                 ("عند الحرم (مو حي سكني)", maps.CENTER), ("في البر برا المدينة", (24.9, 39.9))]:
    print(f"   {name} {pt} ←", maps.which_hood(*pt))

print("\n3) Ray Casting على مربع بسيط (من 0 إلى 10):")
square = [(0, 0), (0, 10), (10, 10), (10, 0)]
print("   (5, 5) داخل؟ ", maps._inside(5, 5, square))
print("   (15, 5) داخل؟", maps._inside(15, 5, square))

print("\n4) المسافة بمعادلة هافرساين:")
a, b = (24.4691, 39.6080), (24.4720, 39.6110)
m = store.meters(a, b)
print(f"   بين {a} و {b} = {m:.1f} متر ← {store.dist_txt(m)}")
print("   أمثلة dist_txt:", store.dist_txt(7), "|", store.dist_txt(1234), "|", store.dist_txt(2000))

print("\n5) مين جارك؟ (أقل من", store.RADIUS, "متر)")
db = {"users": [{"id": "u1", "loc": [24.4691, 39.6080], "hood": "المناخة"},
                {"id": "u2", "loc": [24.4720, 39.6110], "hood": "بني حارثة"},
                {"id": "u3", "loc": [24.4147, 39.5075], "hood": "العزيزية"}]}
me = db["users"][0]
for other in ("u2", "u3"):
    print(f"   {other}: يبعد {store.far(db, me, other)} ← جار؟ {store.same_hood(db, me, other)}")
guest = dict(store.GUEST, loc=(24.4691, 39.6080), hood="المناخة")
print("   الضيف يشوف المسافة كذا:", store.far(db, guest, "u2"))
