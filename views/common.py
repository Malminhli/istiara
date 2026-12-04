"""أجزاء تتكرر في أكثر من صفحة: خريطة اختيار الحي، ونقطة التسليم، وبطاقة الغرض."""
import streamlit as st
from streamlit_folium import st_folium

from core import maps, store, ui
from core.session import db, go, me


def map_block(key="hood"):
    """نفس خريطة نسخة HTML: تفتح على المدينة كاملة، ولما تقرّب تطلع أسماء الأحياء، وتضغط على حيّك."""
    sel_key, view_key = f"{key}-sel", f"{key}-view"
    if st.session_state.pop(f"{key}-clear", False):
        for k in (sel_key, f"{key}-list", f"{key}-goto"):
            st.session_state.pop(k, None)
    sel = st.session_state.get(sel_key)
    view = st.session_state.get(view_key, {"zoom": 11, "bounds": None})
    goto = st.session_state.get(f"{key}-goto")  # أزرار «الوسط» و«المدينة كاملة»
    if sel:
        hint = f"اخترت حي {sel}"
    elif view["zoom"] < 14:
        hint = "قرّب على وسط المدينة عشان تطلع الأحياء"
    else:
        hint = "اضغط على الحي حقك"
    with st.container(key="mapwrap"):
        ui.md(f'<div class="maphint">{ui.esc(hint)}</div>')
        out = st_folium(maps.hood_map(sel), key=f"{key}-map", height=560, use_container_width=True,
                        returned_objects=["last_clicked", "zoom", "bounds"],
                        feature_group_to_add=maps.labels_for(view["zoom"], view["bounds"], sel),
                        center=goto["center"] if goto else None, zoom=goto["zoom"] if goto else None)
    if out:
        z, b = out.get("zoom"), out.get("bounds")
        if z and b and b.get("_southWest") and b["_southWest"].get("lat") is not None:
            nb = ((b["_southWest"]["lat"], b["_southWest"]["lng"]), (b["_northEast"]["lat"], b["_northEast"]["lng"]))
            changed = z != view["zoom"]
            st.session_state[view_key] = {"zoom": z, "bounds": nb}
            if changed:
                st.rerun()
        lc = out.get("last_clicked")
        if lc:
            pt = (round(lc["lat"], 6), round(lc["lng"], 6))
            if pt != st.session_state.get(f"{key}-click"):
                st.session_state[f"{key}-click"] = pt
                h = maps.which_hood(*pt)
                if h:
                    st.session_state[sel_key] = h
                    st.rerun()
                else:
                    st.toast("اختر الحي اللي ساكن فيه")
    ui.md('<div class="maplegend"><span><i style="background:var(--t4)"></i>حيّك</span><span><i style="background:var(--v6)"></i>الحرم الشريف</span>'
          '<span>اسحب للتحريك، واستخدم + و − أو إصبعين للتقريب</span></div>')
    with st.container(horizontal=True, vertical_alignment="center"):
        if st.button("الوسط", key=f"teal-{key}-center"):
            st.session_state[f"{key}-goto"] = {"zoom": 14, "center": [24.4672, 39.6111]}
            st.session_state[view_key] = {"zoom": 14, "bounds": None}
            st.rerun()
        if st.button("المدينة كاملة", key=f"{key}-all"):
            st.session_state[f"{key}-goto"] = {"zoom": 11, "center": [24.47, 39.6]}
            st.session_state[view_key] = {"zoom": 11, "bounds": None}
            st.rerun()
        names = maps.names()
        if sel and st.session_state.get(f"{key}-list") != sel:
            st.session_state[f"{key}-list"] = sel
        pick = st.selectbox("أو اختر حيّك من القائمة", [""] + names, format_func=lambda n: f"حي {n}" if n else "أو اختر حيّك من القائمة",
                            key=f"{key}-list", label_visibility="collapsed")
        if pick and pick != sel:
            st.session_state[sel_key] = pick
            st.session_state[f"{key}-goto"] = {"zoom": 15, "center": list(maps.get(pick)["label"])}
            st.rerun()
    ui.md('<p class="hint">ما نحدد موقعك تلقائياً، لأن اللابتوب يغلط في مكانه بكيلومترات. اضغط على حيّك بنفسك.</p>')
    return st.session_state.get(sel_key)


def spot_picker(key, hood, inside_only=True):
    """نقطة على الخريطة: قرّب تطلع الشوارع، ومن زر الطبقات اختر «قمر صناعي» تشوف البيوت."""
    pt = st.session_state.get(key)
    ui.md('<p class="hint">اضغط على الخريطة تحط الدبوس. قرّب تطلع الشوارع، ومن زر الطبقات فوق اختر «قمر صناعي (البيوت)» تشوف البيوت.</p>')
    with st.container(key=f"mapwrap-{key}"):
        out = st_folium(maps.spot_map(hood, pt), key=f"{key}-map", height=440, use_container_width=True, returned_objects=["last_clicked"])
    lc = out.get("last_clicked") if out else None
    if lc:
        p = (round(lc["lat"], 6), round(lc["lng"], 6))
        if p != st.session_state.get(f"{key}-click"):
            st.session_state[f"{key}-click"] = p
            st.session_state[key] = p
            st.rerun()
    if not pt:
        return None
    h = maps.which_hood(*pt)
    if inside_only and h != hood:
        ui.md(f'<p class="err">نقطة التسليم لازم تكون داخل حيّك ({ui.esc(hood)}).</p>')
        return None
    ui.md(f'<p class="hint" style="color:var(--t9);font-weight:700">{"النقطة في حي " + ui.esc(h) if h else "حددت النقطة"}</p>')
    return pt


@st.dialog("المكان على الخريطة", width="large")
def view_location(loc, title=""):
    if title:
        ui.md(f"<h3>{ui.esc(title)}</h3>")
    if loc.get("note"):
        ui.md(f"<p><b>{ui.esc(loc['note'])}</b></p>")
    pt = (loc["lat"], loc["lon"])
    st_folium(maps.spot_map(maps.which_hood(*pt) or me().get("hood"), pt, editable=False), key="view-loc-map",
              height=440, use_container_width=True, returned_objects=[])
    st.link_button("افتح في خرائط Google", maps.gmaps(*pt))


def item_card(it, prefix="g"):
    """بطاقة الغرض بنفس شكل نسخة HTML، والبطاقة كلها تنضغط."""
    d = db()
    owner = "غرضك" if it["owner"] == me()["id"] else store.user(d, it["owner"])["name"]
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
