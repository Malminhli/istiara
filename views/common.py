"""أجزاء تتكرر في أكثر من صفحة: موقع البيت، ونقطة التسليم، وبطاقة الغرض، وتنبيه الضيف."""
import streamlit as st
from streamlit_folium import st_folium

from core import maps, store, ui
from core.session import db, go, me


def home_picker(key, init=None):
    """موقع البيت بالضبط: تختار حيّك عشان نقرّب لك، وتضغط على بيتك، وتكتب رقم البيت.
    يرجّع {"loc", "hood", "home"} إذا كمّلت كل شي، أو None."""
    init = init or {}
    pt_key = f"{key}-pt"
    if pt_key not in st.session_state and init.get("loc"):
        st.session_state[pt_key] = tuple(init["loc"])
    pt = st.session_state.get(pt_key)
    if st.session_state.pop(f"{key}-jumpclear", False):
        st.session_state[f"{key}-jump"] = ""  # بعد ما تحط الدبوس، الخريطة تفتح عليه

    ui.md('<div style="display:flex;gap:10px;align-items:center"><span class="bdg s1">1</span><h2>قرّب على حيّك</h2></div>')
    names = maps.names()
    jump = st.selectbox("اختر حيّك من القائمة عشان نقرّب لك الخريطة عليه", [""] + names,
                        format_func=lambda n: f"حي {n}" if n else "اختر حيّك (اختياري)", key=f"{key}-jump")
    ui.md('<p class="hint">حيّك مو في القائمة؟ عادي، قرّب على الخريطة بنفسك، أو اضغط زر «وين أنا» في الخريطة (يشتغل أدق من الجوال).</p>')

    ui.md('<div style="display:flex;gap:10px;align-items:center;margin-top:10px"><span class="bdg s2">2</span><h2>اضغط على بيتك بالضبط</h2></div>'
          '<p class="hint">قرّب لين تشوف الشوارع، ومن زر الطبقات فوق اختر «قمر صناعي (البيوت)» عشان تشوف بيتك وتحط الدبوس عليه.</p>')
    if jump:
        center, zoom = maps.get(jump)["label"], 16
    else:
        center, zoom = (pt or maps.CENTER), (18 if pt else 12)
    with st.container(key=f"mapwrap-{key}"):
        out = st_folium(maps.spot_map(center, pt, hood=jump or None, zoom=zoom if not pt else None, label="بيتك"),
                        key=f"{key}-map-{jump}", height=480, use_container_width=True, returned_objects=["last_clicked"])
    lc = out.get("last_clicked") if out else None
    if lc:
        p = (round(lc["lat"], 6), round(lc["lng"], 6))
        if p != st.session_state.get(f"{key}-click"):
            st.session_state[f"{key}-click"] = p
            st.session_state[pt_key] = p
            found = maps.which_hood(*p)
            st.session_state[f"{key}-hood"] = found or jump or st.session_state.get(f"{key}-hood", "")
            if jump:
                st.session_state[f"{key}-jumpclear"] = True
            st.rerun()

    ui.md('<div style="display:flex;gap:10px;align-items:center;margin-top:10px"><span class="bdg s3">3</span><h2>اسم الحي ورقم البيت</h2></div>')
    if f"{key}-hood" not in st.session_state:
        st.session_state[f"{key}-hood"] = init.get("hood") or ""
    if f"{key}-home" not in st.session_state:
        st.session_state[f"{key}-home"] = init.get("home") or ""
    if pt:
        found = maps.which_hood(*pt)
        ui.md(f'<p class="hint" style="color:var(--t9);font-weight:700">حطيت الدبوس على بيتك{" في حي " + ui.esc(found) if found else ""}.</p>')
    else:
        ui.md('<p class="err">لسه ما حطيت الدبوس على بيتك.</p>')
    c1, c2 = st.columns(2)
    hood = c1.text_input("اسم حيّك أو حارتك", max_chars=40, placeholder="مثلاً: قباء", key=f"{key}-hood",
                         help="نعبّيه لك من الخريطة، وتقدر تكتبه بالاسم اللي تعرفه.")
    home = c2.text_input("رقم البيت أو وصف قصير", max_chars=60, placeholder="مثلاً: شارع 14، بيت 7", key=f"{key}-home")
    ui.md('<div class="note fix"><b>مكان بيتك ما يطلع لأحد</b><p>جيرانك يشوفون اسمك وكم يبعد بيتك عنهم بس، عشان يعرفون إن الغرض قريب. '
          'رقم البيت يطلع للي تتفق معه على التسليم.</p></div>')
    if pt and hood.strip() and home.strip():
        return {"loc": [pt[0], pt[1]], "hood": hood.strip(), "home": home.strip()}
    return None


def need_account(text="عشان تستلف أو تضيف أغراض، لازم يكون عندك حساب.", key="na"):
    """بطاقة تطلع للضيف بدل الأزرار اللي تحتاج حساب."""
    with st.container(key=f"box-guest-{key}"):
        ui.md(f'<b>سجّل دخول أو أنشئ حساب</b><p class="hint">{ui.esc(text)} الحساب ياخذ دقيقة: اسمك وكلمة سر، وبعدها تحدد بيتك على الخريطة.</p>')
        with st.container(horizontal=True):
            if st.button("أنشئ حساب", type="primary", key=f"{key}-signup"):
                go("auth", auth_tab="signup")
            if st.button("سجّل دخول", key=f"{key}-login"):
                go("auth", auth_tab="login")


def spot_picker(key, center, max_m=None, zoom=None):
    """نقطة على الخريطة: قرّب تطلع الشوارع، ومن زر الطبقات اختر «قمر صناعي» تشوف البيوت."""
    pt = st.session_state.get(key)
    ui.md('<p class="hint">اضغط على الخريطة تحط الدبوس. قرّب تطلع الشوارع، ومن زر الطبقات فوق اختر «قمر صناعي (البيوت)» تشوف البيوت.</p>')
    with st.container(key=f"mapwrap-{key}"):
        out = st_folium(maps.spot_map(center, pt, zoom=None if pt else zoom), key=f"{key}-map", height=440, use_container_width=True,
                        returned_objects=["last_clicked"])
    lc = out.get("last_clicked") if out else None
    if lc:
        p = (round(lc["lat"], 6), round(lc["lng"], 6))
        if p != st.session_state.get(f"{key}-click"):
            st.session_state[f"{key}-click"] = p
            st.session_state[key] = p
            st.rerun()
    if not pt:
        return None
    if max_m and store.meters(center, pt) > max_m:
        ui.md(f'<p class="err">النقطة بعيدة. اختر مكان على بُعد {store.dist_txt(max_m)} أو أقل من بيتك.</p>')
        return None
    h = maps.which_hood(*pt)
    ui.md(f'<p class="hint" style="color:var(--t9);font-weight:700">{"النقطة في حي " + ui.esc(h) if h else "حددت النقطة"}</p>')
    return pt


@st.dialog("المكان على الخريطة", width="large")
def view_location(loc, title=""):
    if title:
        ui.md(f"<h3>{ui.esc(title)}</h3>")
    if loc.get("note"):
        ui.md(f"<p><b>{ui.esc(loc['note'])}</b></p>")
    pt = (loc["lat"], loc["lon"])
    st_folium(maps.spot_map(pt, pt, editable=False), key="view-loc-map",
              height=440, use_container_width=True, returned_objects=[])
    st.link_button("افتح في خرائط Google", maps.gmaps(*pt))


def item_card(it, prefix="g"):
    """بطاقة الغرض بنفس شكل نسخة HTML، والبطاقة كلها تنضغط."""
    d, u = db(), me()
    if it["owner"] == u["id"]:
        owner = "غرضك"
    else:
        far = store.far(d, u, it["owner"])
        owner = store.user(d, it["owner"])["name"] + (f" · يبعد {far}" if far else "")
    with st.container(key=f"card-{prefix}-{it['id']}"):
        ui.md(f'<div class="card-in"><div class="pic">{ui.pic(it)}</div><div class="cb"><div class="meta">{store.CATS[it["cat"]]["n"]}</div>'
              f'<h3>{ui.esc(it["name"])}</h3><p class="own">{ui.esc(owner)}</p>{ui.tags(d, it)}</div></div>')
        if st.button(f"افتح {it['name']}", key=f"open-{prefix}-{it['id']}"):
            go("item", item=it["id"])


def grid(items, cols=4, prefix="g"):
    for i in range(0, len(items), cols):
        cs = st.columns(cols, gap="medium")
        for c, it in zip(cs, items[i:i + cols]):
            with c:
                item_card(it, prefix)
