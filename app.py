"""استعارة: منصة لتبادل الأغراض بين جيران الحي في المدينة المنورة (Python + Streamlit).

التشغيل:  streamlit run app.py
"""
import os

import streamlit as st

from core import admin as admin_auth, avatars, celebrate, demo, fx, sidebar, store, theme, ui, widgets
from core.session import (COOKIE, cookie_script, db, from_url, go, history_script, is_history_nav, me, restore_guest_area,
                          set_guest_area, sync_url)
from streamlit_js_eval import streamlit_js_eval
from views import add, admin as admin_view, alerts, chat, item, items, login as auth, me as me_view, mine, mizan, needs

_front = []  # app.py ينعاد تشغيله كل دورة، فهالقائمة تبدأ فاضية كل مرة


def front_scripts():
    """حركة اللمس (core/fx.py) وسكربت زر الرجوع: مرة وحدة في كل دورة، وبدري قبل أي تغيير في الرابط."""
    if not _front:
        _front.append(1)
        fx.inject()
        history_script()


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
if admin_auth.bootstrap(d):  # حساب الإدارة الإنتاجي من Streamlit Secrets، إن تم إعدادُه
    try:
        store.save(d)
    except store.Conflict:
        pass
if demo.ensure(d):  # حسابات وأغراض العرض التجريبية (مرة وحدة)
    try:
        store.save(d)
    except store.Conflict:
        pass

# نرجّع المستخدم لحسابه إذا حدّث الصفحة: رمز الجلسة محفوظ في كوكي بالمتصفح.
# Streamlit Cloud ما يوصّل الكوكيز للبايثون، فنقراها بجافاسكربت من المتصفح نفسه (أول مرة بس في كل جلسة).
INJECTED = False  # CSS الموقع ينحط مرة وحدة في كل تشغيل (كان ينحط مرتين في أول زيارة، فيثقل المتصفح)
if "uid" not in st.session_state and "_cookie" not in st.session_state and "_ck_read" not in st.session_state:
    ui.inject()
    INJECTED = True
    front_scripts()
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
if "page" not in st.session_state or is_history_nav():
    # أول ما ينفتح الموقع، أو ضغط رجوع/تقدم في المتصفح: الصفحة وفلاترها من الرابط
    from_url()
restore_guest_area()  # الضيف اللي اختار حيّه قبل، ينحفظ اختياره في الرابط


LIVE_PAGES = {"items", "item", "needs", "mine", "chats", "mizan", "alerts", "admin"}  # مو صفحات النماذج (إضافة غرض، حسابي)


@st.fragment(run_every=4)
def live_updates():
    """كل 4 ثوانٍ: إذا تغيّرت البيانات (أحد أضاف غرض، أو طلب، أو أرسل رسالة)، نعيد رسم الصفحة فيظهر الجديد بدون تحديث يدوي."""
    if st.session_state.get("_in_run") or "_seen_ver" not in st.session_state:
        return  # أثناء رسم الصفحة كاملة ما نفحص (نفحص بس في الدورات الصغيرة كل 4 ثوانٍ)
    if store.version() != st.session_state["_seen_ver"]:
        st.rerun(scope="app")


def main():
    u = me()
    guest = bool(u.get("guest"))
    no_home = not guest and not u.get("loc")
    no_area = guest and not u.get("loc")  # ضيف لسه ما اختار حيّه
    if not INJECTED:
        ui.inject(simple=bool(not guest and u.get("simple")))
    elif not guest and u.get("simple"):
        st.markdown(ui.SIMPLE_CSS, unsafe_allow_html=True)
    sidebar.inject()
    if not INJECTED:
        front_scripts()
    cookie_script()

    # ---------- الشريط العلوي ----------
    with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
        hood = store.hood_of(d, u)
        hood_html = f'<span class="hood">{ui.hood_label(hood)}، المدينة المنورة</span>' if not (no_home or no_area) else ""
        ui.md(f'<div class="topin"><span class="mark">استعارة<i></i></span>{hood_html}</div>')
        st.space("stretch")
        theme.toggle("thm-top")
        if guest:
            if not no_area and st.button("غيّر الحي", key="ghost-top-area", type="tertiary"):
                set_guest_area(None, None)
                go("items")
            ui.md('<div class="swl"><p>تتصفح كضيف</p></div>')
            if st.button("سجّل الدخول", key="ghost-top-login"):
                go("auth", auth_tab="login")
            if st.button("أنشئ حساباً", key="teal-top-signup"):
                go("auth", auth_tab="signup")
        # صورتك (تفتح «حسابي») وجنبها زر ☰ اللي يرجّع القائمة الجانبية لما تكون مخفية
        with st.container(key="topend-g" if guest else "topend", horizontal=True, vertical_alignment="center"):
            if not guest:
                with st.container(key="topme", horizontal=True, vertical_alignment="center"):
                    ui.md(f'<div class="topme">{avatars.html(u, size=36, viewer=u)}<span class="topme-n">{ui.esc(u["name"])}</span></div>')
                    if st.button(f"حسابي: {u['name']}", key="topme-go"):
                        go("me")
            if sidebar.position() == "side":
                sidebar.menu_button()

    if msg := st.session_state.get("_toast"):
        with st.container(key="app-message", horizontal=True, vertical_alignment="center"):
            ui.md(f'<span class="app-message-text">{ui.esc(msg)}</span>')
            if st.button("×", key="dismiss-app-message", type="tertiary", help="إغلاق الرسالة"):
                st.session_state.pop("_toast", None)
                st.rerun()
    if not guest:
        celebrate.show_new_badges(d, u)

    page = st.session_state.page
    GUEST_TABS = [("items", "الأغراض"), ("needs", "طلبات الحي"), ("mizan", "توفير الحي")]
    if page == "auth" and guest:
        if sidebar.position() == "side":
            sidebar.render(u, GUEST_TABS, "signup" if st.session_state.get("auth_tab") == "signup" else "login")
        auth.page()
        return
    if no_area:
        auth.start_page()
        return
    if no_home:
        auth.location_page()
        return

    # ---------- القائمة الجانبية ----------
    if guest:
        TABS = GUEST_TABS
        badges = {}
        if page not in ("items", "item", "needs", "mizan"):  # طلباتي والمحادثات وحسابي تحتاج حساب
            go("auth", auth_tab="login", _toast="هذه الصفحة تحتاج إلى حساب")
    else:
        TABS = [("items", "الأغراض"), ("needs", "طلبات الحي"), ("mine", "طلباتي"), ("chats", "المحادثات"),
                ("mizan", "توفير الحي"), ("alerts", "التنبيهات"), ("me", "حسابي")]
        badges = {"chats": store.unread_all(d, u["id"]), "alerts": len(store.notes(d, u))}
        if u.get("simple"):
            TABS = [t for t in TABS if t[0] in ("items", "mine", "chats", "me")]
        # Admin يستخدم نفس القائمة العامة، ويأتي «التحكم» كأول عنصر فيها.
        if admin_auth.is_admin(u):
            TABS = [("admin", "التحكم"), *TABS]
        if page == "auth":
            page = st.session_state.page = "items"
    current = {"item": "items", "add": "items"}.get(page, page)
    # الضغطة على صفحة تغيّر st.session_state.page في on_click، فالصفحة الجديدة تنرسم في نفس الدورة
    if sidebar.position() == "top":
        # الشريط اللي فوق مثل أول (يختاره المستخدم من «حسابي»)
        with st.container(key="navbar", horizontal=True):
            widgets.nav(TABS, current, badges)
    else:
        sidebar.render(u, TABS, current, badges)

    VIEWS = {"admin": admin_view.page, "items": items.page, "item": item.page, "add": add.page, "needs": needs.page, "mine": mine.page,
             "chats": chat.page, "mizan": mizan.page, "alerts": alerts.page, "me": me_view.page}
    # حاوية باسم الصفحة: لما تتغير الصفحة تنرسم من جديد، فتدخل بحركة (CSS في ui.py)
    with st.container(key=f"page-{page}"):
        VIEWS.get(page, items.page)()
    if page in LIVE_PAGES:
        live_updates()
    ui.md('<p class="foot">استعارة · منصة لتبادل الأغراض بين جيران المدينة المنورة · فريق SolidX · حدود الأحياء من بيانات مفتوحة · الإصدار 1.0<br>'
          '<b>مبني ببايثون (Built in Python):</b> كل مميزات الموقع · <b>نموذج فقط (Prototype only):</b> دفع قيمة الضمان إلكترونياً، وتنبيهات الجوال خارج الموقع</p>')


st.session_state["_in_run"] = True
try:
    main()
    st.session_state["_seen_ver"] = store.version()  # آخر نسخة شافها هالمستخدم، بعد أي حفظ في هالدورة (للتحديث التلقائي)
    sync_url()  # الرابط مرة وحدة في آخر الدورة: صفحة جديدة = خطوة جديدة في تاريخ المتصفح (زر الرجوع)
except store.Conflict:
    st.session_state["_toast"] = "حدّث جارٌ آخر البيانات في اللحظة نفسها، فلم يُحفظ آخر تغيير. حاول مرة أخرى."
    st.rerun()
finally:
    st.session_state["_in_run"] = False
