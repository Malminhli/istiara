"""الدخول: تختار حسابك، وتضغط على حيّك في خريطة المدينة المنورة، وتأكّده. بدون رمز للحي."""
import streamlit as st

from core import store, ui
from core.session import commit, db, login
from views.common import map_block


def page():
    d = db()
    ui.station('<h1>هلا فيك في سلّفني</h1><p class="sub">الموقع لسكان أحياء المدينة المنورة. اختر حسابك، وبعدها حدد حيّك من الخريطة.</p>')
    left, right = st.columns([1, 1.6], gap="large")
    with left:
        with st.container(key="box-who"):
            ui.md('<div style="display:flex;gap:10px;align-items:center"><span class="bdg s1">1</span><h2>مين أنت؟</h2></div>')
            ids = [u["id"] for u in d["users"]]
            cur = st.session_state.get("uid") or "u1"
            uid = st.selectbox("حسابك", ids, index=ids.index(cur) if cur in ids else 0, format_func=lambda i: store.user(d, i)["name"], key="login-user")
            ui.md('<p class="hint">وضع العرض: هذي حسابات تجريبية. بدّل بينها بعدين من أعلى الصفحة عشان تجرّب الطرفين.</p>'
                  '<div class="callout"><b>ليش ما فيه رمز للحي؟</b><p>بدل الرمز، تختار حيّك من الخريطة وتأكّده.</p></div>')
    with right:
        ui.md('<div style="display:flex;gap:10px;align-items:center;margin-bottom:12px"><span class="bdg s2">2</span><h2>وين ساكن؟</h2></div>')
        u = store.user(d, uid)
        if u.get("hood") and st.session_state.get("hood-pre") != uid:
            st.session_state["hood-sel"] = u["hood"]
            st.session_state["hood-pre"] = uid
        sel = map_block("hood")
        if sel:
            with st.container(key="box-confirm"):
                ui.md(f'<p style="font-size:18px">أنت ساكن في <b>حي {ui.esc(sel)}</b>؟</p>'
                      '<p class="hint">اخترته من الخريطة. أكّد إن هذا الحي اللي ساكن فيه، مو بس المكان اللي أنت فيه الحين.</p>')
                with st.container(horizontal=True):
                    if st.button("إيه، هذا حيّي", type="primary"):
                        for x in d["users"]:
                            if x["id"] == uid:
                                x["hood"], x["verified"] = sel, "map"
                            elif not x.get("hood"):
                                x["hood"] = sel  # الجيران التجريبيين يصيرون في نفس الحي عشان العرض
                        login(uid)
                        st.session_state["hood-clear"] = True
                        st.session_state.page = "items"
                        commit(f"هلا {u['name']}، حيّك: {sel}")
                    if st.button("لا، بختار حي ثاني"):
                        st.session_state["hood-clear"] = True
                        st.rerun()
