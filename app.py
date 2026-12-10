"""استعارة: منصة لتبادل الأغراض بين جيران الحي في المدينة المنورة (Python + Streamlit).

التشغيل:  streamlit run app.py
"""
import os

import streamlit as st

from core import celebrate, store, ui, widgets
from core.session import COOKIE, cookie_script, db, go, me, restore_guest_area, set_guest_area
from streamlit_js_eval import streamlit_js_eval
from views import add, alerts, chat, item, items, login as auth, me as me_view, mine, mizan, needs

READ_COOKIE = f"(document.cookie.split('; ').find(c => c.startsWith('{COOKIE}=')) || '{COOKIE}=').split('=')[1]"

st.set_page_config(page_title="استعارة", page_icon=":material/handshake:", layout="wide", initial_sidebar_state="collapsed")


def database_url():
    """رابط قاعدة البيانات من أسرار Streamlit (DATABASE_URL). بدونه تنحفظ البيانات في ملف على الجهاز."""
    try:
        return st.secrets.get("DATABASE_URL") or os.environ.get("DATABASE_URL")
    except Exception:  # ما فيه ملف أسرار
        return os.environ.get("DATABASE_URL")


store.configure(database_url())
# البيانات تنقرا كل مرة، عشان كل اللي فاتحين الموقع يشوفون نفس البيانات
st.session_state.db = store.load()
d = db()

# نرجّع المستخدم لحسابه إذا حدّث الصفحة: رمز الجلسة محفوظ في كوكي بالمتصفح.
# Streamlit Cloud ما يوصّل الكوكيز للبايثون، فنقراها بجافاسكربت من المتصفح نفسه (أول مرة بس في كل جلسة).
if "uid" not in st.session_state and "_cookie" not in st.session_state and "_ck_read" not in st.session_state:
    ui.inject()
    with st.container(key="cookiejar"):
        token = streamlit_js_eval(js_expressions=READ_COOKIE, key="ck-read")
    if token is None and not st.session_state.get("_ck_wait"):
        st.session_state["_ck_wait"] = True  # لو ما رد المتصفح، المرة الجاية نكمل كضيف بدل ما نعلق
        ui.md('<p class="hint" style="text-align:center;margin-top:40px">لحظة...</p>')
        st.stop()
    st.session_state["_ck_read"] = True
    uid = store.session_uid(d, token or None)
    if uid:
        st.session_state.uid = uid
if "s" in st.query_params:  # روابط قديمة كان فيها رمز الجلسة
    del st.query_params["s"]
if "page" not in st.session_state:
    st.session_state.page = st.query_params.get("p", "items")
    st.session_state["_boot_page"] = st.session_state.page  # الصفحة اللي انفتح عليها الموقع: فلاترها ترجع من الرابط
restore_guest_area()  # الضيف اللي اختار حيّه قبل، ينحفظ اختياره في الرابط


def main():
    u = me()
    guest = bool(u.get("guest"))
    no_home = not guest and not u.get("loc")
    no_area = guest and not u.get("loc")  # ضيف لسه ما اختار حيّه
    ui.inject(simple=bool(not guest and u.get("simple")))
    cookie_script()

    # ---------- الشريط العلوي ----------
    with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
        hood = store.hood_of(d, u)
        hood_html = f'<span class="hood">{ui.hood_label(hood)}، المدينة المنورة</span>' if not (no_home or no_area) else ""
        ui.md(f'<div class="topin"><span class="mark">استعارة<i></i></span>{hood_html}</div>')
        st.space("stretch")
        if guest:
            if not no_area and st.button("غيّر الحي", key="ghost-top-area", type="tertiary"):
                set_guest_area(None, None)
                go("items")
            ui.md('<div class="swl"><p>تتصفح كضيف</p></div>')
            if st.button("سجّل دخول", key="ghost-top-login"):
                go("auth", auth_tab="login")
            if st.button("أنشئ حساب", key="teal-top-signup"):
                go("auth", auth_tab="signup")
        else:
            ui.md(f'<div class="swl"><p>{ui.esc(u["name"])}</p></div>')

    if msg := st.session_state.pop("_toast", None):
        st.toast(msg)
    if not guest:
        celebrate.show_new_badges(d, u)

    page = st.session_state.page
    if page == "auth" and guest:
        auth.page()
        st.stop()
    if no_area:
        auth.start_page()
        st.stop()
    if no_home:
        auth.location_page()
        st.stop()

    # ---------- التبويبات ----------
    if guest:
        TABS = [("items", "الأغراض"), ("needs", "اطلب بدون حرج"), ("mizan", "الميزان")]
        badges = {}
        if page not in ("items", "item", "needs", "mizan"):  # طلباتي والمحادثات وحسابي تحتاج حساب
            go("auth", auth_tab="login", _toast="هالصفحة تحتاج حساب")
    else:
        TABS = [("items", "الأغراض"), ("needs", "اطلب بدون حرج"), ("mine", "طلباتي"), ("chats", "المحادثات"),
                ("mizan", "الميزان"), ("alerts", "التنبيهات"), ("me", "حسابي")]
        badges = {"chats": store.unread_all(d, u["id"]), "alerts": len(store.notes(d, u))}
        if u.get("simple"):
            TABS = [t for t in TABS if t[0] in ("items", "mine", "chats", "me")]
        if page == "auth":
            page = st.session_state.page = "items"
        if "auth" in st.query_params:  # تبويب الدخول/الحساب الجديد ما له داعي في الرابط بعد ما دخل
            del st.query_params["auth"]
    current = {"item": "items", "add": "items"}.get(page, page)
    with st.container(key="navbar", horizontal=True):
        if clicked := widgets.nav(TABS, current, badges):
            # نفس go(clicked) بس بدون إعادة تشغيل زيادة: الصفحة الجديدة تنرسم في نفس الدورة
            page = st.session_state.page = clicked
            st.query_params["p"] = clicked

    VIEWS = {"items": items.page, "item": item.page, "add": add.page, "needs": needs.page, "mine": mine.page,
             "chats": chat.page, "mizan": mizan.page, "alerts": alerts.page, "me": me_view.page}
    # حاوية باسم الصفحة: لما تتغير الصفحة تنرسم من جديد، فتدخل بحركة (CSS في ui.py)
    with st.container(key=f"page-{page}"):
        VIEWS.get(page, items.page)()
    ui.md('<p class="foot">استعارة · منصة لتبادل الأغراض بين جيران المدينة المنورة · فريق SoildX · حدود الأحياء من بيانات مفتوحة</p>')


try:
    main()
except store.Conflict:
    st.session_state["_toast"] = "صار تحديث من جار ثاني بنفس اللحظة، فما انحفظ آخر شي سويته. جرّب مرة ثانية."
    st.rerun()
