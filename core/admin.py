"""صلاحيات وإحصائيات لوحة الإدارة.

لا نعتمد على إخفاء الواجهة وحده: كل صفحة Admin تتحقق من صلاحية المستخدم.
يمكن تعيين admin=True للحساب الإداري في قاعدة البيانات، أو وضع أسماء الحسابات في
ADMIN_USERNAMES داخل Streamlit Secrets/متغير البيئة (مفصولة بفواصل).
"""
import os
from collections import Counter


def _configured_usernames() -> set[str]:
    try:
        import streamlit as st
        raw = st.secrets.get("ADMIN_USERNAMES", "")
    except Exception:
        raw = ""
    raw = raw or os.environ.get("ADMIN_USERNAMES", "")
    return {x.strip().lower() for x in str(raw).split(",") if x.strip()}


def is_admin(user: dict | None) -> bool:
    if not user or user.get("guest"):
        return False
    return bool(user.get("admin")) or str(user.get("user", "")).strip().lower() in _configured_usernames()


def bootstrap(db: dict) -> bool:
    """ينشئ حساب Admin الإنتاجي مرة واحدة من Secrets، دون إعادة تعيين كلمة السر.

    المتغيران الاختياريان: ADMIN_USERNAME و ADMIN_PASSWORD. لا نضع قيمهما في
    المستودع، ولا نطبع كلمة السر. إذا كان الحساب موجوداً نضمن صلاحية Admin فقط.
    """
    try:
        import streamlit as st
        username = st.secrets.get("ADMIN_USERNAME", "")
        password = st.secrets.get("ADMIN_PASSWORD", "")
    except Exception:
        username = password = ""
    username = str(username or os.environ.get("ADMIN_USERNAME", "")).strip().lower()
    password = str(password or os.environ.get("ADMIN_PASSWORD", ""))
    if not username or not password:
        return False
    existing = next((u for u in db.get("users", []) if u.get("user") == username), None)
    if existing:
        changed = not existing.get("admin") or existing.get("name") != "Admin"
        existing.update(admin=True, kind="admin", name="Admin")
        return changed
    from core import store
    uid, error = store.create_user(db, "Admin", username, password, "m")
    if error:
        return False
    user = store.user(db, uid)
    user.update(admin=True, kind="admin", home="", hood="المدينة المنورة", loc=[24.4672, 39.6111], verified="map")
    return True


def _district(db, user):
    from core import store
    try:
        return store.area_name(user) or user.get("hood") or "غير محدد"
    except (ImportError, ModuleNotFoundError):
        # يبقى الملخص مفيداً في بيئة اختبار لا تحتوي اعتماد الخرائط؛ التشغيل الكامل
        # يستخدم حدود الأحياء الرسمية عندما تكون folium متاحة.
        return user.get("hood") or "غير محدد"


def statistics(db: dict) -> dict:
    """أرقام لوحة الإدارة، محسوبة من الحالة الحالية بدون تخزين نسخ مكررة."""
    from core import store
    users = [u for u in db.get("users", []) if not u.get("demo")]
    items = list(db.get("items", []))
    reqs = list(db.get("reqs", []))
    districts = Counter(_district(db, u) for u in users)
    item_districts = Counter(_district(db, store.user(db, i.get("owner"))) for i in items)
    statuses = Counter(r.get("status", "unknown") for r in reqs)
    return {
        "users": len(users),
        "items": len(items),
        "demo_items": sum(1 for i in items if store.user(db, i.get("owner")).get("demo")),
        "requests": len(reqs),
        "open_requests": sum(1 for r in reqs if r.get("status") in {"pending", "approved", "active", "returning"}),
        "districts": len({x for x in districts if x != "غير محدد"}),
        "district_users": districts,
        "district_items": item_districts,
        "statuses": statuses,
    }
