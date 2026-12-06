"""جرّب كود محمد بنفسك.   شغّله من مجلد المشروع:   python review/01_mohammed/try_mohammed.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from core import store

db = store.empty()
db["users"] = [{"id": "u1", "name": "فهد", "g": "m"}, {"id": "u2", "name": "سالم", "g": "m"}]
db["items"] = [{"id": "i1", "owner": "u1", "name": "دريل", "cat": "tools", "value": 400},
               {"id": "i2", "owner": "u1", "name": "سلم", "cat": "ladders", "value": 300},
               {"id": "i3", "owner": "u1", "name": "خيمة", "cat": "camping", "value": 200}]

print("1) رقم المحادثة:")
print("   فهد مع سالم:", store.tkey("i1", "u1", "u2"), "| سالم مع فهد:", store.tkey("i1", "u2", "u1"))

k = store.tkey("i1", "u1", "u2")
store.send_msg(db, k, "u2", "السلام عليكم، الدريل متاح بكرة؟")
store.send_msg(db, k, "u2", "أحتاجه ساعتين بس")
print("\n2) سالم أرسل رسالتين ← غير المقروءة عند فهد:", store.unread_all(db, "u1"), "· عند سالم:", store.unread_all(db, "u2"))
store.mark_read(db, k, "u1")
print("   بعد ما فتح فهد المحادثة:", store.unread_all(db, "u1"))

print("\n3) عدّاد التوفير:")
today = store.today().isoformat()
for rid, iid, ans in [("r1", "i1", "buy"), ("r2", "i2", "skip"), ("r3", "i3", "skip")]:
    db["reqs"].append({"id": rid, "item": iid, "borrower": "u2", "status": "returned", "answer": ans, "returnedOn": today})
m = store.mizan(db)
print(f"   الصادق = {m['sar']} ريال (بس اللي قال «بشتري») · المبالغ = {m['fsar']} ريال (كل استعارة)")
print("   الأجوبة:", {store.ANS[a]: m[a] for a in ("buy", "rent", "skip")})

print("\n4) التنبيهات:")
db["reqs"].append({"id": "r4", "item": "i1", "borrower": "u2", "status": "pending", "from": today, "due": today, "place": "door"})
store.send_msg(db, k, "u2", "ها؟")
for who in ("u1", "u2"):
    print("  ", store.user(db, who)["name"], [n[1] for n in store.notes(db, store.user(db, who))])
