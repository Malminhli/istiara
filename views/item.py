"""صفحة الغرض: التفاصيل، ومين يشوفه، وطلب الاستعارة مع نقطة التسليم والرهن، وسيرة الغرض."""
from datetime import date, timedelta

import streamlit as st

from core import store, ui
from core.session import commit, db, go, me
from views.common import spot_picker


def page():
    d, u = db(), me()
    it = store.item(d, st.session_state.get("item"))
    if st.button("→ رجوع للأغراض", key="back-items", type="tertiary"):
        go("items")
    if not it or not store.can_see(d, u, it):
        ui.md('<p class="hint">الغرض مو موجود.</p>')
        return
    owner = store.user(d, it["owner"])
    mine = it["owner"] == u["id"]
    left, right = st.columns(2, gap="large")
    with left:
        ui.md(f'<div class="bigpic">{ui.pic(it)}</div>')
    with right:
        r = store.avg_rating(d, it["owner"])
        notes = ""
        if it.get("cleanedOn"):
            notes += f'<div class="note fix"><b>نظيف</b><p>آخر تنظيف تأكد منه المعير {store.fmt_long(it["cleanedOn"])}.</p></div>'
        if it.get("coll"):
            notes += '<div class="note fix"><b>هالغرض يحتاج رهن</b><p>صاحب الغرض فعّل الرهن لأن قيمته عالية. هذا إعداد للغرض نفسه، مو طلب موجّه لك.</p></div>'
        ui.md(f'<div style="display:grid;gap:14px"><div class="meta">{store.CATS[it["cat"]]["n"]} · {"غرضك" if mine else ui.esc(owner["name"])}</div>'
              f'<h1>{ui.esc(it["name"])}</h1><p>{ui.esc(it["desc"])}</p>{ui.tags(d, it)}'
              f'<dl class="facts"><div><dt>القيمة التقريبية</dt><dd>{it["value"]:,} ريال</dd></div><div><dt>أقصى مدة</dt><dd>{store.day_txt(it["maxDays"])}</dd></div>'
              f'<div><dt>المعير</dt><dd>{f"{r} من 5" if r else "جديد"}</dd></div></dl>{notes}</div>')
        if it.get("coll"):
            ui.explain("rahn")
        if mine:
            owner_box(d, it)
        else:
            open_req = next((x for x in d["reqs"] if x["item"] == it["id"] and x["borrower"] == u["id"] and store.ongoing(x)), None)
            k = store.tkey(it["id"], u["id"], it["owner"])
            if open_req:
                with st.container(key="box-open"):
                    ui.md(f'<b>عندك طلب على هالغرض</b><p class="hint">{store.STATUS[open_req["status"]]} · {store.fmt_short(open_req["from"])} ← {store.fmt_short(open_req["due"])}</p>')
                    with st.container(horizontal=True):
                        if st.button("تابع الطلب", type="primary"):
                            go("mine", mine_tab="b")
                        if st.button(f"كلّم {owner['name']}"):
                            go("chats", thread=k)
            else:
                request_form(d, u, it, owner, k)
    sira(d, it)


def owner_box(d, it):
    with st.container(key="box-owner"):
        n_open = sum(1 for r in d["reqs"] if r["item"] == it["id"] and store.ongoing(r))
        ui.md(f'<b>هذا غرضك</b><p class="hint">{"عليه " + str(n_open) + " طلب مفتوح." if n_open else "ما عليه طلبات مفتوحة الحين."} الطلبات تطلع في «طلباتي ← أسلّفها».</p>')
        keys = list(store.AUD)
        aud = st.selectbox("مين يشوف الغرض؟", keys, index=keys.index(it.get("aud", "all")), format_func=lambda k: store.AUD[k], help=ui.TERMS["aud"][1])
        if aud != it.get("aud", "all"):
            it["aud"] = aud
            commit(f"صار الغرض {store.AUD[aud]}")
        with st.container(horizontal=True):
            if st.button("افتح طلباتي"):
                go("mine", mine_tab="l")
            if st.button("احذف الغرض", key="danger-del"):
                if n_open:
                    st.toast("ما تقدر تحذفه وعليه طلب مفتوح")
                else:
                    d["items"] = [x for x in d["items"] if x["id"] != it["id"]]
                    store.save(d)
                    st.session_state["_toast"] = "انحذف الغرض"
                    go("items")


def request_form(d, u, it, owner, k):
    with st.container(key="box-req"):
        ui.md('<h2 style="font-size:18px!important">اطلب استعارة</h2>')
        b = store.busy(d, it["id"])
        min_from = date.fromisoformat(store.add_days(1, b["due"])) if b else date.today()
        if b:
            ui.md(f'<p class="hint">{"محجوز" if b["status"] == "approved" else "مُعار"} الحين ويرجع {store.fmt_long(b["due"])}. تقدر تطلبه لتاريخ بعده.</p>')
        c1, c2 = st.columns(2)
        start = c1.date_input("من تاريخ", value=min_from, min_value=min_from, key=f"rf-{it['id']}", format="DD/MM/YYYY")
        end = c2.date_input("تاريخ الإرجاع", value=start + timedelta(days=max(0, min(2, it["maxDays"]) - 1)), min_value=start,
                            key=f"rd-{it['id']}", format="DD/MM/YYYY")
        ui.md(f'<p class="hint">أقصى مدة {store.day_txt(it["maxDays"])}.</p>')
        places = list(store.PLACES)
        place = st.selectbox("وين التسليم؟", places, format_func=lambda x: store.PLACES[x], index=places.index("shop") if u["g"] == "f" else 0,
                             key=f"rp-{it['id']}", help=ui.TERMS["place"][1])
        spot, spot_note = None, ""
        if place == "pin":
            spot = spot_picker(f"spot-{it['id']}", u["hood"], inside_only=True)
            spot_note = st.text_input("وصف المكان (اختياري)", placeholder="مثلاً: عند باب المسجد الشرقي", key=f"sn-{it['id']}")
        cdesc, cph = "", None
        if it.get("coll"):
            ui.md('<b>الرهن</b>')
            cdesc = st.text_input("وش بترهن؟", placeholder="مثلاً: مبلغ 200 ريال، أو عدة مفكات", key=f"cd-{it['id']}")
            cph = ui.photo_inputs(f"cp-{it['id']}", n=1, label="صورة الرهن", cat="other")
            ui.md('<p class="hint">الرهن يتسلم يد بيد أو بتحويل بينكم، والموقع يسجّله بس. يرجع لك أول ما يرجع الغرض سليم.</p>')
        err = None
        with st.container(horizontal=True):
            send = st.button(f"أرسل الطلب لـ{owner['name']}", type="primary", key=f"send-{it['id']}")
            if st.button(f"اسأل {owner['name']} قبل"):
                go("chats", thread=k)
        if send:
            length = (end - start).days + 1
            if length > it["maxDays"]:
                err = f"المدة {store.day_txt(length)}، وأقصى مدة لهالغرض {store.day_txt(it['maxDays'])}."
            elif place == "pin" and not spot:
                err = "حدد نقطة التسليم داخل حيّك على الخريطة."
            elif it.get("coll") and not cdesc.strip():
                err = "اكتب وش بترهن."
            elif it.get("coll") and not cph:
                err = "ارفع صورة الرهن، أو فعّل «صور تجريبية»."
            if err:
                ui.md(f'<p class="err">{ui.esc(err)}</p>')
                return
            d["reqs"].append({"id": store.new_id("r"), "item": it["id"], "borrower": u["id"], "status": "pending",
                              "from": start.isoformat(), "due": end.isoformat(), "place": place,
                              "spot": {"lat": spot[0], "lon": spot[1], "note": spot_note.strip()} if spot else None,
                              "coll": {"desc": cdesc.strip(), "photo": cph[0], "status": "held"} if it.get("coll") else None,
                              "out": [], "in": [], "rb": False, "rl": False})
            st.session_state.pop(f"spot-{it['id']}", None)
            commit(f"وصل طلبك لـ{owner['name']}")


def sira(d, it):
    hist = sorted([r for r in d["reqs"] if r["item"] == it["id"] and r["status"] == "returned"], key=lambda r: r["returnedOn"], reverse=True)
    houses = len({r["borrower"] for r in hist})
    ui.md(f'<div class="sirahead" style="margin-top:28px"><h2>سيرة الغرض</h2><div class="served"><b>{houses}</b><span>'
          f'{"بيت استفاد" if houses == 1 else "بيوت استفادت"} منه · {len(hist)} استعارة</span></div></div>')
    ui.explain("sira")
    if not hist:
        ui.md('<p class="hint">ما انستعار لين الحين. أول استعارة تبدأ سيرته.</p>')
    for r in hist:
        cond = '<span class="pill bad">رجع فيه ضرر</span>' if r.get("cond") == "damaged" else '<span class="pill ok">رجع سليم</span>'
        note = f'<p class="hint">ملاحظة المعير: {ui.esc(r["cnote"])}</p>' if r.get("cnote") else ""
        with st.container(key=f"tl-{r['id']}"):
            ui.md(f'<div style="display:grid;gap:10px"><div class="tlh"><b>{ui.esc(store.user(d, r["borrower"])["name"])}</b><span>{store.fmt_short(r["from"])} ← '
                  f'{store.fmt_short(r["returnedOn"])} · {store.PLACES.get(r["place"], "")}</span>{cond}</div>'
                  f'<div class="ba">{ui.fig("وقت الاستلام", r.get("out"))}{ui.fig("وقت الإرجاع", r.get("in"))}</div>{note}</div>')
