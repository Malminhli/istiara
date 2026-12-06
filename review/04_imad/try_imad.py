"""جرّب كود عماد بنفسك.   شغّله من مجلد المشروع:   python review/04_imad/try_imad.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import store

print("1) الضمان المقترح:")
for v in (100, 450, 1200, 5000):
    print(f"   غرض قيمته {v} ريال ← ضمان {store.deposit(v)} ريال")

print("\n2) التواريخ:")
print("   بعد 3 أيام:", store.add_days(3), "·", store.fmt_long(store.add_days(3)))
print("   الفرق بين 2026-12-10 و 2026-12-06 =", store.diff("2026-12-10", "2026-12-06"), "أيام")
print("   day_txt:", [store.day_txt(n) for n in (1, 2, 5, 14)])

print("\n3) مين يشوف الغرض؟")
db = {"users": [{"id": "m1", "g": "m", "loc": [24.47, 39.61]},
                {"id": "f1", "g": "f", "loc": [24.471, 39.611]},
                {"id": "f2", "g": "f", "loc": [24.472, 39.612], "womenOnly": True}],
      "reqs": [], "ratings": [{"to": "m1", "s": 5}, {"to": "m1", "s": 4}]}
items = [{"id": "i1", "owner": "m1", "aud": "all", "name": "دريل (للكل، صاحبه رجل)"},
         {"id": "i2", "owner": "f1", "aud": "women", "name": "ماكينة خياطة (للنساء فقط)"}]
viewers = {"رجل": db["users"][0], "امرأة": db["users"][1], "امرأة نساء فقط": db["users"][2],
           "ضيف": dict(store.GUEST, loc=(24.47, 39.61))}
for it in items:
    print("   ", it["name"], {who: store.can_see(db, v, it) for who, v in viewers.items()})

print("\n4) حالة الغرض والتأخير:")
db["reqs"] = [{"id": "r1", "item": "i1", "borrower": "f1", "status": "active", "due": store.add_days(-2)}]
r = db["reqs"][0]
print("   الدريل:", store.status_of(db, "i1"), "· متأخر", store.late(r), "يوم ·", store.STATUS[r["status"]])
r["status"] = "approved"
print("   لو كان موافَق عليه بس:", store.status_of(db, "i1"))
print("   ماكينة الخياطة:", store.status_of(db, "i2"))

print("\n5) التقييم:", store.rate_txt(db, "m1"), "|", store.rate_txt(db, "f1"))
print("   رمز تسليم عشوائي:", store.gen_code())
