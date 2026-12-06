"""استعارة: منصة لتبادل الأغراض بين جيران الحي في المدينة المنورة (Python + Streamlit).

التشغيل:  streamlit run app.py
"""
import streamlit as st

from core import store, ui
from core.session import db, go, login, logout, me
from views import add, alerts, chat, item, items, login as auth, me as me_view, mine, mizan, needs

st.set_page_config(page_title="استعارة", page_icon=":material/handshake:", layout="wide", initial_sidebar_state="collapsed")

# قاعدة البيانات تنقرا من الملف كل مرة، عشان كل اللي فاتحين الموقع يشوفون نفس البيانات
st.session_state.db = store.load()
d = db()

# نرجّع المستخدم لحسابه وصفحته إذا حدّث الصفحة (رمز الجلسة محفوظ في الرابط ?s=)
if "uid" not in st.session_state:
    uid = store.session_uid(d, st.query_params.get("s"))
    if uid:
        st.session_state.uid = uid
if "page" not in st.session_state:
    st.session_state.page = st.query_params.get("p", "items")

u = me()
guest = bool(u.get("guest"))
no_home = not guest and not u.get("demo") and not u.get("loc")
ui.inject(simple=bool(not guest and u.get("simple")))

# ---------- الشريط العلوي ----------
with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
    hood = store.hood_of(d, u)
    hood_html = f'<span class="hood">حي {ui.esc(hood)}، المدينة المنورة{"" if guest else "<span class=vbadge>مؤكَّد</span>"}</span>' if hood and not no_home else ""
    ui.md(f'<div class="topin"><span class="mark">استعارة<i></i></span>{hood_html}</div>')
    st.space("stretch")
    if guest:
        ui.md('<div class="swl"><p>تتصفح كضيف</p></div>')
        if st.button("سجّل دخول", key="ghost-top-login"):
            go("auth", auth_tab="login")
        if st.button("أنشئ حساب", key="teal-top-signup"):
            go("auth", auth_tab="signup")
    elif u.get("demo"):
        ui.md('<div class="swl"><p>حساب تجريبي</p></div>')
        ids = [x["id"] for x in d["users"] if x.get("demo")]
        pick = st.selectbox("تجربة بحساب", ids, index=ids.index(u["id"]), format_func=lambda i: store.user(d, i)["name"],
                            label_visibility="collapsed", key="switch")
        if pick != u["id"]:
            login(pick)
            st.session_state["_toast"] = f"صرت تشوف الموقع كـ{store.user(d, pick)['name']}"
            st.rerun()
        if st.button("اطلع", key="ghost-top-out"):
            logout()
    else:
        ui.md(f'<div class="swl"><p>{ui.esc(u["name"])}</p></div>')

if msg := st.session_state.pop("_toast", None):
    st.toast(msg)

page = st.session_state.page
if page == "auth" and guest:
    auth.page()
    st.stop()
if no_home:
    auth.location_page()
    st.stop()

# ---------- التبويبات ----------
if guest:
    TABS = [("items", "الأغراض"), ("needs", "اطلب بدون حرج"), ("mizan", "الميزان")]
    if page not in ("items", "item", "needs", "mizan"):  # طلباتي والمحادثات وحسابي تحتاج حساب
        go("auth", auth_tab="login", _toast="هالصفحة تحتاج حساب")
else:
    n_alerts = len(store.notes(d, u))
    n_unread = store.unread_all(d, u["id"])
    TABS = [("items", "الأغراض"), ("needs", "اطلب بدون حرج"), ("mine", "طلباتي"),
            ("chats", "المحادثات" + (f" :red-background[{n_unread}]" if n_unread else "")), ("mizan", "الميزان"),
            ("alerts", "التنبيهات" + (f" :red-background[{n_alerts}]" if n_alerts else "")), ("me", "حسابي")]
    if u.get("simple"):
        TABS = [t for t in TABS if t[0] in ("items", "mine", "chats", "me")]
    if page == "auth":
        page = st.session_state.page = "items"
current = {"item": "items", "add": "items"}.get(page, page)
with st.container(key="navbar", horizontal=True):
    for key, label in TABS:
        if st.button(label, key=("navon-" if key == current else "nav-") + key, type="tertiary"):
            go(key)

VIEWS = {"items": items.page, "item": item.page, "add": add.page, "needs": needs.page, "mine": mine.page,
         "chats": chat.page, "mizan": mizan.page, "alerts": alerts.page, "me": me_view.page}
VIEWS.get(page, items.page)()
ui.md('<p class="foot">استعارة · مشروع فريق SoildX في المدينة المنورة · الحسابات التجريبية وأرقامها للعرض · حدود الأحياء من بيانات مفتوحة</p>')
