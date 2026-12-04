"""اطلب بدون حرج: تنشر حاجتك بدون اسمك، والجيران يعرضون عليك، واسمك يطلع بس للي تقبل عرضه."""
from datetime import date, timedelta

import streamlit as st

from core import store, ui
from core.session import commit, db, go, me


def page():
    d, u = db(), me()
    ui.station(f'<h1>اطلب بدون حرج</h1><p class="sub">انشر حاجتك لحي {ui.esc(u["hood"])} كله بدون اسمك. اللي عنده الغرض يعرض عليك، واللي ما يقدر ما يرد، فما ينحرج أحد.</p>')
    left, right = st.columns(2, gap="large")
    with left:
        with st.container(key="box-need"):
            ui.md('<h2 style="font-size:18px!important">انشر حاجتك</h2>')
            cat = st.selectbox("وش تحتاج؟", list(store.CATS), format_func=lambda k: store.CATS[k]["n"], key="nd-cat")
            when = st.date_input("متى تحتاجه؟", value=date.today() + timedelta(days=1), min_value=date.today(), key="nd-date", format="DD/MM/YYYY")
            note = st.text_area("تفاصيل قصيرة", max_chars=140, placeholder="مثلاً: سلم أركّب فيه لمبة الحوش", key="nd-note")
            women = st.checkbox("تشوفها النساء بس", value=bool(u.get("womenOnly")), key="nd-w") if u["g"] == "f" else False
            ui.md(f'<div class="note fix"><b>اسمك مخفي</b><p>جيرانك يشوفون «{"جارة" if u["g"] == "f" else "جار"} من الحي». اسمك يطلع بس للي تقبل عرضه، وبعدها تقدرون تتكلمون في المحادثة.</p></div>')
            err = st.empty()
            if st.button("انشر للحي", type="primary"):
                if not note.strip():
                    err.markdown('<p class="err">اكتب تفاصيل قصيرة.</p>', unsafe_allow_html=True)
                else:
                    d["needs"].insert(0, {"id": store.new_id("n"), "by": u["id"], "cat": cat, "date": when.isoformat(),
                                          "note": note.strip(), "offers": [], "status": "open", "women": women})
                    commit("انتشرت حاجتك للحي بدون اسمك")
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
        if not others:
            ui.md('<p class="hint">ما فيه حاجات مفتوحة الحين.</p>')
        for n in others:
            other_need(d, u, n)


def head(n, who):
    w = ' · <span class="pill wo">نساء فقط</span>' if n.get("women") else ""
    return (f'<div class="needh"><div class="rqpic">{ui.ico(n["cat"])}</div><div><div class="meta">{who} · يحتاجه {store.fmt_long(n["date"])}{w}</div>'
            f'<h3>{store.CATS[n["cat"]]["n"]}</h3></div></div><p>{ui.esc(n["note"])}</p>')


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
            ui.md(f'<p class="hint">ما وصلك عرض لين الحين. نبّهنا {len(owners)} {"شخص عنده" if len(owners) == 1 else "أشخاص عندهم"} {store.CATS[n["cat"]]["n"]}.</p>')
        for k, f in enumerate(n["offers"]):
            it = store.item(d, f["item"])
            if not it:
                continue
            with st.container(horizontal=True, vertical_alignment="center"):
                ui.md(f'<div><b>{ui.esc(store.user(d, f["by"])["name"])} يعرض: {ui.esc(it["name"])}</b>'
                      f'<p class="hint">{store.rate_txt(d, f["by"])}{" · يحتاج رهن" if it.get("coll") else ""}</p></div>')
                if st.button("اقبل العرض", key=f"acc-{n['id']}-{k}", type="primary"):
                    due = store.add_days(max(0, min(2, it["maxDays"]) - 1), n["date"])
                    d["reqs"].append({"id": store.new_id("r"), "item": it["id"], "borrower": u["id"], "status": "approved",
                                      "from": n["date"], "due": due, "place": "shop" if u["g"] == "f" else "door", "spot": None,
                                      "code": store.gen_code(), "out": [], "in": [], "rb": False, "rl": False,
                                      "coll": {"desc": "يتفق عليه وقت التسليم", "photo": "ph:other:صورة الرهن:out", "status": "held"} if it.get("coll") else None})
                    n["status"], n["acc"] = "matched", it["id"]
                    store.save(d)
                    st.session_state["_toast"] = f"قبلت عرض {store.user(d, it['owner'])['name']}. تقدر تكلّمه الحين"
                    go("mine", mine_tab="b")
        if st.button("احذف الحاجة", key=f"del-{n['id']}", type="tertiary"):
            d["needs"] = [x for x in d["needs"] if x["id"] != n["id"]]
            commit("انحذفت الحاجة")


def other_need(d, u, n):
    with st.container(key=f"need-{n['id']}"):
        ui.md(head(n, "جارة من الحي" if store.user(d, n["by"])["g"] == "f" else "جار من الحي"))
        off = next((f for f in n["offers"] if f["by"] == u["id"]), None)
        mine = [i for i in d["items"] if i["owner"] == u["id"] and i["cat"] == n["cat"]]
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
            ui.md('<p class="hint">ما عندك غرض من هالنوع.</p>')
