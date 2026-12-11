"""إعدادات الحساب: تغيير الاسم وكلمة السر. منطق بس بدون واجهة، وكل دالة ترجّع سبب الخطأ أو None.

ما تحفظ في القاعدة بنفسها: اللي يناديها يحفظ (commit أو store.save) لو ما فيه خطأ.
"""
import re
import secrets

from core import store

NAME_MIN, NAME_MAX = 2, 40
PW_MIN = 6


def _user(db, uid):
    return next((u for u in db["users"] if u["id"] == uid), None)


def _is_org(u) -> bool:
    return u.get("kind") == "org" or u.get("g") == "o"


def clean_name(name) -> str:
    """يشيل المسافات من الأطراف، ويخلي بين الكلمات مسافة وحدة."""
    return re.sub(r"\s+", " ", str(name or "")).strip()


def change_name(db, uid, name):
    """يغيّر الاسم اللي يطلع للناس (أو اسم المنشأة). يرجّع سبب الخطأ أو None."""
    u = _user(db, uid)
    if not u:
        return "الحساب غير موجود."
    what = "اسم المنشأة" if _is_org(u) else "الاسم"
    name = clean_name(name)
    if len(name) < NAME_MIN:
        return f"يجب أن يكون {what} حرفين أو أكثر."
    if len(name) > NAME_MAX:
        return f"{what} طويل. اجعله {NAME_MAX} حرفاً أو أقل."
    if not re.search(r"\w", name):
        return f"اكتب {what} بحروف."
    if name == u.get("name"):
        return f"هذا نفس {what} الحالي."
    u["name"] = name
    return None


def check_password(u, pw) -> bool:
    """نفس فحص store.check_login، بس لحساب معروف."""
    if not u or not u.get("pw") or not u.get("salt"):
        return False
    return secrets.compare_digest(u["pw"], store._hash(pw or "", u["salt"]))


def change_password(db, uid, old, new, confirm=None):
    """يغيّر كلمة السر بعد ما يتأكد من الحالية. confirm اختياري (تأكيد الجديدة). يرجّع سبب الخطأ أو None."""
    u = _user(db, uid)
    if not u:
        return "الحساب غير موجود."
    if not old:
        return "اكتب كلمة السر الحالية."
    if not check_password(u, old):
        return "كلمة السر الحالية غير صحيحة."
    new = new or ""
    if len(new) < PW_MIN:
        return f"يجب أن تكون كلمة السر الجديدة {PW_MIN} خانات أو أكثر."
    if confirm is not None and new != confirm:
        return "كلمة السر الجديدة وتأكيدها غير متطابقين."
    if new == old:
        return "كلمة السر الجديدة هي نفسها الحالية. اختر كلمة أخرى."
    salt = secrets.token_hex(16)  # ملح جديد مع كل تغيير
    u["salt"], u["pw"] = salt, store._hash(new, salt)
    return None
