"""سلّفني: مكتبة أدوات الحي لأحياء المدينة المنورة (نسخة Python + Streamlit).

التشغيل:  streamlit run app.py
"""
import streamlit as st

from core import store, ui
from core.session import db, go, login, me
from views import add, alerts, chat, item, items, login as login_view, me as me_view, mine, mizan, needs

st.set_page_config(page_title="سلّفني", page_icon=":material/handshake:", layout="wide", initial_sidebar_state="collapsed")

# قاعدة البيانات تنقرا من الملف كل مرة، عشان كل اللي فاتحين الموقع يشوفون نفس البيانات
st.session_state.db = store.load()
d = db()

# نرجّع المستخدم وصفحته إذا حدّث الصفحة (محفوظة في الرابط ?u=&p=)
if "uid" not in st.session_state and st.query_params.get("u"):
    st.session_state.uid = st.query_params.get("u")
if "page" not in st.session_state:
    st.session_state.page = st.query_params.get("p", "items")

u = me() if st.session_state.get("uid") else None
logged = bool(u and u.get("id") and u.get("hood"))
ui.inject(simple=bool(logged and u.get("simple")))

# ---------- الشريط العلوي ----------
with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
    hood = ""
    if logged:
        hood = f'<span class="hood">حي {ui.esc(u["hood"])}، المدينة المنورة<span class="vbadge">مؤكَّد</span></span>'
    ui.md(f'<div class="topin"><span class="mark">سلّفني<i></i></span>{hood}</div>')
    if logged:
        st.space("stretch")
        ui.md('<div class="swl"><p>تجربة بحساب</p></div>')
        ids = [x["id"] for x in d["users"]]
        pick = st.selectbox("تجربة بحساب", ids, index=ids.index(u["id"]), format_func=lambda i: store.user(d, i)["name"],
                            label_visibility="collapsed", key="switch")
        if pick != u["id"]:
            login(pick)
            st.session_state["_toast"] = f"صرت تشوف الموقع كـ{store.user(d, pick)['name']}"
            st.rerun()

if msg := st.session_state.pop("_toast", None):
    st.toast(msg)

if not logged:
    login_view.page()
    st.stop()

# ---------- التبويبات ----------
n_alerts = len(store.notes(d, u))
n_unread = store.unread_all(d, u["id"])
TABS = [("items", "الأغراض"), ("needs", "اطلب بدون حرج"), ("mine", "طلباتي"),
        ("chats", "المحادثات" + (f" :red-background[{n_unread}]" if n_unread else "")), ("mizan", "الميزان"),
        ("alerts", "التنبيهات" + (f" :red-background[{n_alerts}]" if n_alerts else "")), ("me", "حسابي")]
if u.get("simple"):
    TABS = [t for t in TABS if t[0] in ("items", "mine", "chats", "me")]
page = st.session_state.page
current = {"item": "items", "add": "items"}.get(page, page)
with st.container(key="navbar", horizontal=True):
    for key, label in TABS:
        if st.button(label, key=("navon-" if key == current else "nav-") + key, type="tertiary"):
            go(key)

VIEWS = {"items": items.page, "item": item.page, "add": add.page, "needs": needs.page, "mine": mine.page,
         "chats": chat.page, "mizan": mizan.page, "alerts": alerts.page, "me": me_view.page}
VIEWS.get(page, items.page)()
ui.md('<p class="foot">سلّفني · نموذج أولي لمشروع طلابي في المدينة المنورة · كل الأسماء والأرقام بيانات تجريبية · حدود الأحياء من بيانات مفتوحة</p>')
