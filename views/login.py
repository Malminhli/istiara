"""الحساب: تسجيل الدخول، وإنشاء حساب جديد، والحسابات التجريبية، وتحديد موقع البيت أول مرة."""
import streamlit as st

from core import store, ui
from core.session import commit, db, go, login, me
from views.common import home_picker

TABS = [("login", "سجّل دخول"), ("signup", "حساب جديد"), ("demo", "حسابات تجريبية")]


def page():
    d = db()
    tab = st.session_state.get("auth_tab", "login")
    ui.station('<h1>هلا فيك في استعارة</h1><p class="sub">أنشئ حساب عشان تستلف من جيرانك وتعرض أغراضك. '
               'وتقدر تتصفح الأغراض كضيف بدون حساب.</p>')
    if st.button("→ تصفّح كضيف", key="back-guest", type="tertiary"):
        go("items")
    left, right = st.columns([1, 1], gap="large")
    with left, st.container(key="box-auth"):
        t = ui.seg(TABS, tab, "auth")
        if t:
            st.session_state.auth_tab = t
            st.rerun()
        if tab == "login":
            login_form(d)
        elif tab == "signup":
            signup_form(d)
        else:
            demo_list(d)
    with right:
        ui.md('<div class="callout"><b>وش يقدر يسوي الضيف؟</b><p>يشوف الأغراض وحاجات الجيران والميزان. '
              'أما الاستعارة، وعرض أغراضك، ونشر حاجتك، والمحادثة، فتحتاج حساب.</p></div>'
              '<div class="callout" style="margin-top:14px"><b>ليش نطلب موقع بيتك؟</b><p>عشان نوريك أغراض اللي ساكنين حولك، '
              'ونكتب لكل غرض وكل طلب «كم يبعد عني». موقع بيتك نفسه ما يطلع لأحد.</p></div>')


def login_form(d):
    uname = st.text_input("اسم الدخول", max_chars=20, key="li-user", placeholder="مثلاً: fahad_7")
    pw = st.text_input("كلمة السر", type="password", key="li-pw")
    err = st.empty()
    if st.button("دخول", type="primary", key="li-go"):
        uid = store.check_login(d, uname, pw)
        if not uid:
            err.markdown('<p class="err">اسم الدخول أو كلمة السر غلط.</p>', unsafe_allow_html=True)
            return
        login(uid)
        st.session_state.pop("li-pw", None)
        go("items", _toast=f"هلا {store.user(d, uid)['name']}")
    ui.md('<p class="hint">ما عندك حساب؟ اضغط «حساب جديد» فوق.</p>')


def signup_form(d):
    name = st.text_input("اسمك", max_chars=30, key="su-name", placeholder="الاسم اللي يشوفه جيرانك")
    g = st.radio("أنت", ["m", "f"], format_func=lambda x: "رجل" if x == "m" else "امرأة", horizontal=True, key="su-g",
                 help="نحتاجه عشان خيارات «للنساء فقط» و«للرجال فقط».")
    uname = st.text_input("اسم الدخول (حروف إنجليزية أو أرقام)", max_chars=20, key="su-user", placeholder="مثلاً: fahad_7")
    pw = st.text_input("كلمة السر (6 خانات أو أكثر)", type="password", key="su-pw")
    pw2 = st.text_input("أعد كلمة السر", type="password", key="su-pw2")
    err = st.empty()
    if st.button("أنشئ الحساب", type="primary", key="su-go"):
        if pw != pw2:
            err.markdown('<p class="err">كلمتين السر مو نفس بعض.</p>', unsafe_allow_html=True)
            return
        uid, e = store.create_user(d, name, uname, pw, g)
        if e:
            err.markdown(f'<p class="err">{ui.esc(e)}</p>', unsafe_allow_html=True)
            return
        login(uid)
        for k in ("su-pw", "su-pw2"):
            st.session_state.pop(k, None)
        go("items", _toast=f"انشأ حسابك يا {name.strip()}. باقي تحدد بيتك")


def demo_list(d):
    ui.md('<p class="hint">للعرض والتجربة: ادخل بحساب جاهز بدون كلمة سر، وبدّل بينها من أعلى الصفحة عشان تجرّب الطرفين.</p>')
    for u in [x for x in d["users"] if x.get("demo")]:
        extra = " · الوضع المبسّط" if u.get("simple") else " · نساء فقط" if u.get("womenOnly") else ""
        if st.button(f"{u['name']}{extra}", key=f"demo-{u['id']}", width="stretch"):
            login(u["id"])
            go("items", _toast=f"دخلت بحساب {u['name']} التجريبي")


def location_page():
    """أول مرة بعد إنشاء الحساب: تحدد بيتك بالضبط."""
    d, u = db(), me()
    ui.station(f'<h1>وين بيتك يا {ui.esc(u["name"])}؟</h1><p class="sub">حدد بيتك على الخريطة واكتب رقمه. '
               'نستخدمه عشان نوريك أغراض جيرانك وكم يبعد كل غرض عنك.</p>')
    with st.container(key="box-home"):
        res = home_picker("home")
        save_location(d, u, res, "احفظ موقع بيتي", go_after="items")


def save_location(d, u, res, label, go_after=None):
    err = st.empty()
    if st.button(label, type="primary", key="home-save"):
        if not res:
            err.markdown('<p class="err">حط الدبوس على بيتك، واكتب اسم الحي ورقم البيت.</p>', unsafe_allow_html=True)
            return
        u.update({"loc": res["loc"], "hood": res["hood"], "home": res["home"], "verified": "map"})
        for k in [k for k in st.session_state if str(k).startswith("home-")]:
            st.session_state.pop(k, None)
        if go_after:
            store.save(d)
            go(go_after, _toast=f"تمام، بيتك في حي {res['hood']}")
        commit(f"تحدّث موقع بيتك: حي {res['hood']}")
