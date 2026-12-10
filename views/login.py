"""أول صفحة (تختار حيّك)، وتسجيل الدخول، وإنشاء حساب جديد، وتحديد موقع البيت أول مرة."""
import streamlit as st

from core import maps, orgs, store, ui
from core.session import commit, db, go, login, me, set_guest_area
from views.common import home_picker, spot_picker

TABS = [("login", "سجّل دخول"), ("signup", "حساب جديد")]


def start_page():
    """أول ما تفتح الموقع: تختار حيّك عشان نوريك أغراض جيرانك، أو تسجّل دخول."""
    ui.station('<h1>هلا فيك في استعارة</h1><p class="sub">استلف اللي تحتاجه من جيرانك بدل ما تشتريه. '
               'اختر حيّك عشان نوريك الأغراض اللي حولك وكم تبعد عنك.</p>')
    left, right = st.columns([1.3, 1], gap="large")
    with left, st.container(key="box-area"):
        ui.md('<h2>وين ساكن؟</h2>')
        names = maps.names()
        pick = st.selectbox("اختر حيّك", [""] + names, format_func=lambda n: f"حي {n}" if n else "اختر حيّك من القائمة", key="area-pick")
        if pick and st.button(f"ادخل وشوف أغراض حي {pick}", type="primary", key="area-go"):
            set_guest_area(pick, maps.get(pick)["label"])
            go("items")
        with st.expander("حيّي مو في القائمة؟ حدده على الخريطة", key="area-pin-exp"):
            pt = spot_picker("area-pin", maps.CENTER, zoom=12)
            if pt and st.button("ادخل من هالمكان", type="primary", key="area-pin-go"):
                set_guest_area(maps.which_hood(*pt) or "", pt)
                go("items")
        ui.md('<p class="hint">ما نطلب موقعك هنا بالضبط. نحسب المسافات تقريبياً من وسط الحي، وإذا سجّلت تحدد بيتك وتصير أدق.</p>')
    with right, st.container(key="box-have"):
        ui.md('<h2>عندك حساب؟</h2><p class="hint">سجّل دخول وتطلع لك أغراض جيرانك من مكان بيتك على طول.</p>')
        with st.container(horizontal=True):
            if st.button("سجّل دخول", type="primary", key="start-login"):
                go("auth", auth_tab="login")
            if st.button("أنشئ حساب", key="start-signup"):
                go("auth", auth_tab="signup")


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
        else:
            signup_form(d)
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
    kind = st.radio("نوع الحساب", ["person", "org"], format_func=lambda x: "فرد" if x == "person" else "منشأة",
                    horizontal=True, key="su-kind", help="المنشأة: جمعية خيرية، أو مؤسسة، أو جهة حكومية، أو محل يسلّف أغراضه للحي.")
    org = kind == "org"
    if org:
        name = st.text_input("اسم المنشأة", max_chars=40, key="su-oname", placeholder="مثلاً: جمعية البر بقباء")
        otype = st.selectbox("نوع المنشأة", [""] + orgs.ORG_TYPES, key="su-otype",
                             format_func=lambda x: x or "اختر نوع المنشأة")
        g = orgs.ORG_G
        ui.md('<p class="hint">اسم المنشأة يطلع لجيرانها على كل غرض، ومعه شارة «منشأة».</p>')
    else:
        name = st.text_input("اسمك", max_chars=30, key="su-name", placeholder="الاسم اللي يشوفه جيرانك")
        g = st.radio("أنت", ["m", "f"], format_func=lambda x: "رجل" if x == "m" else "امرأة", horizontal=True, key="su-g",
                     help="نحتاجه عشان خيارات «للنساء فقط» و«للرجال فقط».")
        otype = None
    uname = st.text_input("اسم الدخول (حروف إنجليزية أو أرقام)", max_chars=20, key="su-user", placeholder="مثلاً: fahad_7")
    pw = st.text_input("كلمة السر (6 خانات أو أكثر)", type="password", key="su-pw")
    pw2 = st.text_input("أعد كلمة السر", type="password", key="su-pw2")
    err = st.empty()
    if st.button("أنشئ الحساب", type="primary", key="su-go"):
        if pw != pw2:
            err.markdown('<p class="err">كلمتين السر مو نفس بعض.</p>', unsafe_allow_html=True)
            return
        if orgs.reserved(uname):
            err.markdown('<p class="err">اسم الدخول مستخدم. اختر اسم ثاني.</p>', unsafe_allow_html=True)
            return
        if org and not otype:
            err.markdown('<p class="err">اختر نوع المنشأة.</p>', unsafe_allow_html=True)
            return
        uid, e = orgs.create_org(d, name, uname, pw, otype) if org else store.create_user(d, name, uname, pw, g)
        if e:
            err.markdown(f'<p class="err">{ui.esc(e)}</p>', unsafe_allow_html=True)
            return
        login(uid)
        for k in ("su-pw", "su-pw2"):
            st.session_state.pop(k, None)
        where = "مكان المنشأة" if org else "بيتك"
        go("items", _toast=f"انشأ حسابك يا {name.strip()}. باقي تحدد {where}")


def location_page():
    """أول مرة بعد إنشاء الحساب: تحدد بيتك بالضبط."""
    d, u = db(), me()
    if orgs.is_org(u):
        ui.station(f'<h1>وين مكان {ui.esc(u["name"])}؟</h1><p class="sub">حدد مكان المنشأة على الخريطة واكتب عنوانها. '
                   'نستخدمه عشان نوري أغراضكم للي ساكنين حولكم، وكم تبعد عنهم.</p>')
    else:
        ui.station(f'<h1>وين بيتك يا {ui.esc(u["name"])}؟</h1><p class="sub">حدد بيتك على الخريطة واكتب رقمه. '
                   'نستخدمه عشان نوريك أغراض جيرانك وكم يبعد كل غرض عنك.</p>')
    with st.container(key="box-home"):
        if st.session_state.get("g_hood") in maps.names() and "home-jump" not in st.session_state:
            st.session_state["home-jump"] = st.session_state["g_hood"]  # نقرّب على الحي اللي اختاره وهو ضيف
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
