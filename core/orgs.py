"""حسابات المنشآت (جمعيات خيرية، مؤسسات، جهات حكومية، محلات) وأغراض «استعارة» نفسها.

كل الدوال هنا بسيطة وما تعدّل البيانات (إلا create_org وقت إنشاء الحساب).
الحساب القديم اللي ما فيه kind نحسبه «فرد».

الجنس للمنشأة: نحفظ g = "o" (لا رجل ولا امرأة)، وبكذا:
- المنشأة كمستعير تشوف أغراض «للكل» بس، ما تشوف أغراض «للنساء فقط» ولا «للرجال فقط».
- أغراض المنشأة يشوفها الكل إذا كانت «للكل».

الحساب الرسمي (الموقع نفسه): اسم دخوله لازم يكون في القائمة اللي يحددها صاحب الموقع
في متغير البيئة ISTIARA_OFFICIAL أو في أسرار Streamlit (OFFICIAL_USERS)، مفصولة بفواصل.
ما فيه أي خيار في الواجهة يخلي أحد يصير رسمي، والأسماء اللي في القائمة محجوزة وقت التسجيل.
"""
import html
import os

from core import store

ORG_TYPES = ["جمعية خيرية", "مؤسسة", "جهة حكومية", "شركة أو محل", "أخرى"]
OFFICIAL_TYPE = "استعارة"
ORG_G = "o"


def official_users() -> set:
    """أسماء الدخول الرسمية، من متغير البيئة أو أسرار Streamlit. الافتراضي: ولا أحد."""
    raw = os.environ.get("ISTIARA_OFFICIAL", "")
    try:
        import streamlit as st
        raw += "," + str(st.secrets.get("OFFICIAL_USERS", "") or "")
    except Exception:  # ما فيه ملف أسرار، أو نشتغل بدون Streamlit
        pass
    return {store.norm_username(x) for x in raw.split(",") if x.strip()}


def is_official(user) -> bool:
    """حساب الموقع نفسه. يعتمد على قائمة صاحب الموقع بس، مو على شي يحفظه المستخدم."""
    u = user or {}
    return bool(u.get("user")) and not u.get("guest") and store.norm_username(u["user"]) in official_users()


def is_org(user) -> bool:
    u = user or {}
    return u.get("kind") == "org" or is_official(u)


def org_type(user) -> str:
    """نوع المنشأة للعرض. «استعارة» للحساب الرسمي بس، حتى لو أحد حفظها بنفسه."""
    if is_official(user):
        return OFFICIAL_TYPE
    t = (user or {}).get("org_type")
    return t if t in ORG_TYPES else "أخرى"


def kind_label(user) -> str:
    if is_official(user):
        return "من استعارة"
    if is_org(user):
        return f"منشأة · {org_type(user)}"
    return "فرد"


def badge_html(user) -> str:
    """شارة صغيرة: «منشأة · جمعية خيرية» أو «من استعارة». فاضية للأفراد."""
    if not is_org(user):
        return ""
    official = is_official(user)
    bg, fg, border = ("var(--v9)", "#fff", "var(--v9)") if official else ("#fff", "var(--v7)", "var(--l200)")
    return (f'<span class="pill orgb" style="display:inline-flex;align-items:center;gap:6px;background:{bg};color:{fg};'
            f'border:1.5px solid {border};padding:2px 10px">'
            f'<i style="width:7px;height:7px;border-radius:2px;background:var(--t4);display:inline-block;flex:none"></i>'
            f'{html.escape(kind_label(user))}</span>')


def create_org(db, name: str, username: str, pw: str, otype: str):
    """ينشئ حساب منشأة. اسم المنشأة هو الاسم اللي يطلع للناس. يرجّع (الرقم، None) أو (None، السبب)."""
    if otype not in ORG_TYPES:
        return None, "اختر نوع المنشأة."
    if len(name.strip()) < 2:
        return None, "اكتب اسم المنشأة."
    uid, e = store.create_user(db, name, username, pw, "m")
    if e:
        return None, e.replace("اكتب اسمك.", "اكتب اسم المنشأة.")
    store.user(db, uid).update(kind="org", org_type=otype, g=ORG_G, womenOnly=False)
    return uid, None


def reserved(username: str) -> bool:
    """أسماء الحسابات الرسمية محجوزة: ما أحد يسجّل فيها ويصير رسمي."""
    return store.norm_username(username) in official_users()


def list_orgs(db) -> list:
    """كل حسابات المنشآت (ومعها الحساب الرسمي)."""
    return [u for u in db["users"] if is_org(u)]


def org_items(db, viewer) -> list:
    """أغراض المنشآت اللي يقدر هالشخص يشوفها."""
    ids = {u["id"] for u in list_orgs(db)}
    return [i for i in db["items"] if i["owner"] in ids and store.can_see(db, viewer, i)]


def official_items(db, viewer) -> list:
    ids = {u["id"] for u in db["users"] if is_official(u)}
    return [i for i in db["items"] if i["owner"] in ids and store.can_see(db, viewer, i)]


def near_orgs(db, viewer) -> list:
    """المنشآت اللي في حيّك أو حوله (مع عدد أغراضها المتاحة لك)، الأقرب أول. ما فيها الحساب الرسمي."""
    out = []
    for o in list_orgs(db):
        if is_official(o) or o["id"] == viewer.get("id") or not o.get("loc"):
            continue
        same_name = bool(viewer.get("hood")) and o.get("hood") == viewer.get("hood")
        if not (same_name or store.same_hood(db, viewer, o["id"])):
            continue
        its = [i for i in db["items"] if i["owner"] == o["id"] and store.can_see(db, viewer, i)]
        free = sum(1 for i in its if not store.busy(db, i["id"]))
        out.append({"user": o, "items": len(its), "free": free, "m": store.dist(db, viewer, o["id"])})
    out.sort(key=lambda x: (x["m"] is None, x["m"] or 0))
    return out
