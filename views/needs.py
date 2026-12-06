"""اطلب بدون حرج: تكتب وش الغرض اللي تحتاجه وليش، وجيرانك يشوفون طلبك وكم يبعد عنهم ويعرضون عليك."""
from datetime import date, timedelta

import streamlit as st

from core import store, ui
from core.session import commit, db, go, me
from views.common import need_account


def page():
    d, u = db(), me()
    hood = store.hood_of(d, u)
    ui.station(f'<h1>اطلب بدون حرج</h1><p class="sub">اكتب اسم الغرض اللي تحتاجه ووش تبيه له، وينتشر لجيرانك في حي {ui.esc(hood)} وحوله بدون اسمك. '
               'كل جار يشوف كم يبعد بيتك عنه، واللي قريب وعنده الغرض يعرض عليك.</p>')
    left, right = st.columns(2, gap="large")
    with left:
        if u.get("guest"):
            need_account("عشان تنشر حاجتك أو تعرض غرضك على جارك، لازم يكون عندك حساب.", key="needs")
        else:
            post_form(d, u)
            ui.md('<h2 style="font-size:18px!important;margin-top:14px!important">حاجاتي</h2>')
            mine = [n for n in d["needs"] if n["by"] == u["id"]]
            mine.sort(key=lambda n: n["status"] != "open")
            if not mine:
                ui.md('<p class="hint">ما نشرت أي حاجة.</p>')
            for n in mine:
                my_need(d, u, n)
    with right:
        ui.md('<h2 style="font-size:18px!important">حاجات جيرانك</h2>')
        others = [n for n in d["needs"] if n["by"] != u["id"] and n["status"] == "open" and store.can_see_need(d, u, n)]
        others.sort(key=lambda n: store.dist(d, u, n["by"]) or 0)
        if not others:
            ui.md('<p class="hint">ما فيه حاجات مفتوحة الحين.</p>')
        for n in others:
            other_need(d, u, n)


def post_form(d, u):
    with st.container(key="box-need"):
        ui.md('<h2 style="font-size:18px!important">انشر حاجتك</h2>')
        v = st.session_state.get("nd-v", 0)  # يتغير بعد النشر عشان تفضى الخانات
        name = st.text_input("اسم الغرض اللي تحتاجه", max_chars=50, placeholder="مثلاً: كرسي متحرك، آلة حاسبة علمية، سلم", key=f"nd-name-{v}")
        note = st.text_area("وش تحتاجه له؟", max_chars=160, placeholder="مثلاً: أبوي بيسوي عملية ويحتاجه أسبوعين", key=f"nd-note-{v}")
        c1, c2 = st.columns(2)
        cat = c1.selectbox("النوع", list(store.CATS), format_func=lambda k: store.CATS[k]["n"], key="nd-cat")
        when = c2.date_input("متى تحتاجه؟", value=date.today() + timedelta(days=1), min_value=date.today(), key="nd-date", format="DD/MM/YYYY")
        women = st.checkbox("تشوفها النساء بس", value=bool(u.get("womenOnly")), key="nd-w") if u["g"] == "f" else False
        ui.md(f'<div class="note fix"><b>اسمك مخفي</b><p>جيرانك يشوفون «{"جارة" if u["g"] == "f" else "جار"} من الحي» واسم الغرض وكم يبعد بيتك عنهم. اسمك يطلع بس للي تقبل عرضه، وبعدها تقدرون تتكلمون في المحادثة.</p></div>')
        err = st.empty()
        if st.button("انشر للحي", type="primary"):
            if not name.strip():
                err.markdown('<p class="err">اكتب اسم الغرض اللي تحتاجه.</p>', unsafe_allow_html=True)
            elif not note.strip():
                err.markdown('<p class="err">اكتب وش تحتاجه له.</p>', unsafe_allow_html=True)
            else:
                d["needs"].insert(0, {"id": store.new_id("n"), "by": u["id"], "cat": cat, "name": name.strip(), "date": when.isoformat(),
                                      "note": note.strip(), "offers": [], "status": "open", "women": women})
                st.session_state["nd-v"] = v + 1
                commit("انتشرت حاجتك لجيرانك بدون اسمك")


def head(n, who, far=None):
    w = ' · <span class="pill wo">نساء فقط</span>' if n.get("women") else ""
    title = n.get("name") or store.CATS[n["cat"]]["n"]
    dist = f'<p class="far">كم يبعد عني: <b>{store.dist_txt(far)}</b></p>' if far is not None else ""
    return (f'<div class="needh"><div class="rqpic">{ui.ico(n["cat"])}</div><div><div class="meta">{who} · {store.CATS[n["cat"]]["n"]} · يحتاجه {store.fmt_long(n["date"])}{w}</div>'
            f'<h3>{ui.esc(title)}</h3></div></div><p><b>يحتاجه عشان:</b> {ui.esc(n["note"])}</p>{dist}')


def my_need(d, u, n):
    with st.container(key=f"need-{n['id']}"):
        ui.md(head(n, "حاجتك"))
        if n["status"] == "matched":
            it = store.item(d, n.get("acc"))
            if it:
                o = store.user(d, it["owner"])
                ui.md(f'<div class="note fix"><b>انلبّت</b><p>قبلت عرض {ui.esc(o["name"])} على {ui.esc(it["name"])}. الطلب صار في «طلباتي».</p></div>')
                if st.button(f"كلّم {o['name']}", key=f"nc-{n['id']}"):
                    go("chats", thread=store.tkey(it["id"], u["id"], it["owner"]))
            return
        if not n["offers"]:
            owners = {i["owner"] for i in d["items"] if i["cat"] == n["cat"] and i["owner"] != u["id"] and store.same_hood(d, u, i["owner"])
                      and (not n.get("women") or store.user(d, i["owner"])["g"] == "f")}
            ui.md(f'<p class="hint">ما وصلك عرض لين الحين. نبّهنا {len(owners)} {"جار عنده" if len(owners) == 1 else "جيران عندهم"} أغراض من نوع {store.CATS[n["cat"]]["n"]}.</p>')
        for k, f in enumerate(n["offers"]):
            it = store.item(d, f["item"])
            if not it:
                continue
            with st.container(horizontal=True, vertical_alignment="center"):
                ui.md(f'<div><b>{ui.esc(store.user(d, f["by"])["name"])} يعرض: {ui.esc(it["name"])}</b>'
                      f'<p class="hint">يبعد عنك {store.dist_txt(store.dist(d, u, f["by"]))} · {store.rate_txt(d, f["by"])}{f" · ضمان {it.get('dep', 0)} ريال" if it.get("coll") else ""}</p></div>')
                if st.button("اقبل العرض", key=f"acc-{n['id']}-{k}", type="primary"):
                    due = store.add_days(max(0, min(2, it["maxDays"]) - 1), n["date"])
                    d["reqs"].append({"id": store.new_id("r"), "item": it["id"], "borrower": u["id"], "status": "approved",
                                      "from": n["date"], "due": due, "place": "shop" if u["g"] == "f" else "door", "spot": None,
                                      "code": store.gen_code(), "out": [], "in": [], "rb": False, "rl": False,
                                      "coll": {"desc": f"مبلغ {it.get('dep', 0)} ريال", "photo": None, "status": "held"} if it.get("coll") else None})
                    n["status"], n["acc"] = "matched", it["id"]
                    store.save(d)
                    st.session_state["_toast"] = f"قبلت عرض {store.user(d, it['owner'])['name']}. تقدر تكلّمه الحين"
                    go("mine", mine_tab="b")
        if st.button("احذف الحاجة", key=f"del-{n['id']}", type="tertiary"):
            d["needs"] = [x for x in d["needs"] if x["id"] != n["id"]]
            commit("انحذفت الحاجة")


def other_need(d, u, n):
    with st.container(key=f"need-{n['id']}"):
        ui.md(head(n, "جارة من الحي" if store.user(d, n["by"])["g"] == "f" else "جار من الحي", store.dist(d, u, n["by"])))
        if u.get("guest"):
            return
        off = next((f for f in n["offers"] if f["by"] == u["id"]), None)
        mine = sorted([i for i in d["items"] if i["owner"] == u["id"]], key=lambda i: i["cat"] != n["cat"])
        if off:
            ui.md(f'<p class="hint">عرضت {ui.esc(store.item(d, off["item"])["name"])}. ننتظر رده.</p>')
        elif mine:
            with st.container(horizontal=True, vertical_alignment="bottom"):
                pick = st.selectbox("اختر غرضك", [i["id"] for i in mine], format_func=lambda i: store.item(d, i)["name"],
                                    key=f"of-{n['id']}", label_visibility="collapsed")
                if st.button("أعرض غرضي", key=f"ob-{n['id']}", type="primary"):
                    n["offers"].append({"item": pick, "by": u["id"]})
                    commit("وصل عرضك. اسم صاحب الحاجة يطلع لك لو قبل")
        else:
            ui.md('<p class="hint">ما عندك أغراض معروضة. أضف الغرض من «الأغراض» وبعدين اعرضه عليه.</p>')
