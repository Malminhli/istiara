"""المحادثات: تكلّم المعير، وترسل موقع أو مكان معيّن، وتعرض غرض من أغراضك."""
from datetime import datetime

import streamlit as st

from core import avatars, maps, store, ui
from core.session import commit, db, go, me
from views.common import spot_picker, view_location

QUICK = ["متى يناسبك التسليم؟", "هل الغرض متوفر؟", "وصلت إلى مكان التسليم", "شكراً، بارك الله فيك"]
DAYS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]


def when(ts):
    t = datetime.fromtimestamp(ts)
    return f"{DAYS[t.weekday()]} {t.strftime('%I:%M').lstrip('0')} {'ص' if t.hour < 12 else 'م'}"


def av_stack(o, it):
    """صورة الشخص، وفوق زاويتها صورة صغيرة للغرض اللي تتكلمون عنه."""
    thumb = f'<span class="avit">{ui.pic(it) if it else ui.ico("other")}</span>'
    return f'<div class="avstack">{avatars.html(o, size=50)}{thumb}</div>'


def page():
    d, u = db(), me()
    sel = st.session_state.get("thread")
    if sel:
        conversation(d, u, sel)
        return
    ui.md('<h1 style="margin-top:8px!important">المحادثات</h1><p class="hint" style="margin-top:6px">يمكنك مراسلة أي معير من صفحة غرضه، أو من بطاقة الطلب.</p>')
    ks = store.my_threads(d, u["id"])
    ks.sort(key=lambda k: max(m["at"] for m in d["msgs"] if m["t"] == k), reverse=True)
    if not ks:
        ui.md(ui.empty("لا توجد لديك محادثات حتى الآن.", icon="forum"))
    for k in ks:
        iid, a, b = store.tparse(k)
        it, o = store.item(d, iid), store.user(d, b if a == u["id"] else a)
        last = max((m for m in d["msgs"] if m["t"] == k), key=lambda m: m["at"])
        txt = "أرسل موقعاً" if last.get("loc") else ("عرض غرض: " + (store.item(d, last["item"]) or {}).get("name", "")) if last.get("item") else last["text"]
        n = store.unread_in(d, k, u["id"])
        badge = f'<span class="pill bad" style="margin-inline-start:auto">{n}</span>' if n else ""
        with st.container(key=f"bc-th-{k}"):
            ui.md(f'<div class="bc thc">'
                  f'{av_stack(o, it)}<div><b>{ui.esc(o["name"])}</b> <span>· {ui.esc(it["name"] if it else "")}</span>'
                  f'<span style="display:block">{"أنت: " if last["from"] == u["id"] else ""}{ui.esc(txt)}</span></div>{badge}</div>')
            if st.button(f"افتح المحادثة مع {o['name']}", key=f"open-th-{k}"):
                st.session_state.thread = k
                st.rerun()


def conversation(d, u, k):
    iid, a, b = store.tparse(k)
    it = store.item(d, iid)
    if st.button("كل المحادثات", key="back-chats", type="tertiary", icon=":material/arrow_forward:"):
        st.session_state.pop("thread", None)
        st.rerun()
    if not it or u["id"] not in (a, b):
        ui.md('<p class="hint">المحادثة غير موجودة.</p>')
        return
    oid = b if a == u["id"] else a
    o = store.user(d, oid)
    if store.unread_in(d, k, u["id"]):
        store.mark_read(d, k, u["id"])
        store.save(d)
    with st.container(key="box-chat"):
        with st.container(horizontal=True, vertical_alignment="center"):
            ui.md(f'<div class="chath">{av_stack(o, it)}<div><b>{ui.esc(o["name"])}</b>'
                  f'<div class="meta">عن {ui.esc(it["name"])} · {store.rate_txt(d, oid)}</div></div></div>')
            if it["owner"] != u["id"]:
                st.space("stretch")
                if st.button("اطلب الغرض", key="chat-req"):
                    go("item", item=iid)
        with st.container(key="msgsbox", height=400):
            ms = sorted([m for m in d["msgs"] if m["t"] == k], key=lambda m: m["at"])
            if not ms:
                ui.md(f'<p class="hint">ابدأ المحادثة مع {ui.esc(o["name"])}.</p>')
            for n, m in enumerate(ms):
                mine = m["from"] == u["id"]
                body = ui.esc(m["text"]) if m.get("text") and not m.get("loc") else ""
                x_it = store.item(d, m["item"]) if m.get("item") else None
                if x_it:
                    body += f'<div class="loc"><b>{ui.esc(x_it["name"])}</b><span class="meta">عرض غرض</span></div>'
                if m.get("loc"):
                    loc = m["loc"]
                    body += (f'<div class="loc"><b>موقع{" في حي " + ui.esc(loc["hood"]) if loc.get("hood") else ""}</b>'
                             f'{"<span>" + ui.esc(loc["note"]) + "</span>" if loc.get("note") else ""}</div>')
                bubble = f'<div class="msg {"me" if mine else ""}">{body}<time>{when(m["at"])}</time></div>'
                if not mine:  # صورة الطرف الثاني جنب آخر رسالة من كل مجموعة رسائل متتالية
                    last_of_run = n + 1 == len(ms) or ms[n + 1]["from"] != m["from"]
                    side = avatars.html(o, size=30, viewer=u) if last_of_run else '<span class="ava-gap"></span>'
                    bubble = f'<div class="ava-msg">{bubble}{side}</div>'
                ui.md(f'<div class="msgs">{bubble}</div>')
                if x_it and st.button(f"اعرض {x_it['name']}", key=f"mi-{m['id']}", type="tertiary"):
                    go("item", item=x_it["id"])
                if m.get("loc") and st.button("اعرض الموقع على الخريطة", key=f"ml-{m['id']}", type="tertiary"):
                    view_location(m["loc"], "الموقع المرسل")
        with st.container(key="chipsq", horizontal=True):
            for qi, q in enumerate(QUICK):
                if st.button(q, key=f"q-{k}-{qi}"):
                    store.send_msg(d, k, u["id"], q)
                    commit()
        if st.button("أرسل موقعاً أو مكاناً معيّناً", key=f"loc-{k}"):
            send_location(k)
        with st.form(key=f"sendf-{k}", clear_on_submit=True, border=False):
            with st.container(horizontal=True, vertical_alignment="bottom"):
                text = st.text_input("رسالتك", placeholder="اكتب رسالتك", label_visibility="collapsed", key=f"mt-{k}")
                sent = st.form_submit_button("أرسل", type="primary")
            if sent and text.strip():
                store.send_msg(d, k, u["id"], text.strip())
                commit()
        mine_items = [x for x in d["items"] if x["owner"] == u["id"]]
        if mine_items:
            ui.md('<p class="hint" style="font-weight:700">اعرض غرضاً من أغراضك</p>')
            with st.container(horizontal=True, vertical_alignment="bottom"):
                pick = st.selectbox("الغرض", [x["id"] for x in mine_items], format_func=lambda i: store.item(d, i)["name"],
                                    key=f"oi-{k}", label_visibility="collapsed")
                if st.button("اعرض", key=f"ob-{k}"):
                    store.send_msg(d, k, u["id"], "لدي هذا الغرض إن كان يفيدك:", item_id=pick)
                    commit()


@st.dialog("أرسل موقعاً أو مكاناً معيّناً", width="large")
def send_location(k):
    d, u = db(), me()
    pt = spot_picker(f"sendloc-{k}", store.my_loc(d, u))
    note = st.text_input("وصف المكان (اختياري)", max_chars=80, placeholder="مثلاً: عند باب المسجد الشرقي", key=f"ln-{k}")
    if st.button("أرسل", type="primary", disabled=pt is None):
        store.send_msg(d, k, u["id"], "", loc={"lat": pt[0], "lon": pt[1], "note": note.strip(), "hood": maps.which_hood(*pt)})
        st.session_state.pop(f"sendloc-{k}", None)
        commit("أُرسل الموقع")
