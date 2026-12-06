"""جرّب كود فارس بنفسك (ما يلمس بيانات الموقع الحقيقية).
شغّله من مجلد المشروع:   python review/02_faris/try_faris.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # عشان نقدر نستورد core
from core import store

# نخلي الحفظ في مجلد مؤقت بدل data/ عشان ما نخرب شي
tmp = Path(tempfile.mkdtemp())
store.DATA, store.DB_PATH = tmp, tmp / "db.json"
store.configure(None)  # بدون قاعدة بيانات = ملف

db = store.load()
print("1) قاعدة فاضية:", list(db))

print("\n2) إنشاء حسابات:")
print("   اسم دخول فيه مسافة:", store.create_user(db, "فهد", "fahad 7", "secret12", "m"))
print("   كلمة سر قصيرة:     ", store.create_user(db, "فهد", "fahad_7", "123", "m"))
uid, err = store.create_user(db, "فهد", "Fahad_7", "secret12", "m")
print("   حساب صحيح:        ", uid, err)
print("   نفس الاسم مرة ثانية:", store.create_user(db, "فهد ثاني", "fahad_7", "secret99", "m"))

u = store.user(db, uid)
print("\n3) وش انحفظ للحساب؟ اسم الدخول:", u["user"])
print("   الملح :", u["salt"])
print("   البصمة:", u["pw"][:32], "...")
print("   كلمة السر نفسها محفوظة؟", "secret12" in str(u))

print("\n4) تسجيل الدخول:")
print("   كلمة سر صحيحة:", store.check_login(db, "FAHAD_7", "secret12"))
print("   كلمة سر غلط  :", store.check_login(db, "fahad_7", "secret13"))

uid2, _ = store.create_user(db, "سالم", "salem_1", "secret12", "m")
print("\n5) نفس كلمة السر لحسابين، والبصمة؟ متشابهة =", store.user(db, uid2)["pw"] == u["pw"], "(بفضل الملح)")

print("\n6) الجلسات:")
tok = store.new_session(db, uid)
print("   رمز الجلسة:", tok[:12], "... صاحبه:", store.session_uid(db, tok))
store.end_session(db, tok)
print("   بعد الخروج، صاحبه:", store.session_uid(db, tok))

print("\n7) الحفظ والقراءة:")
store.save(db)
print("   انحفظ في:", store.DB_PATH.name, "حجمه", store.DB_PATH.stat().st_size, "بايت")
print("   قريناه، عدد المستخدمين:", len(store.load()["users"]))
