"""صفحة الغرض: التفاصيل، وكم يبعد عنك، ومين يشوفه، وطلب الاستعارة مع نقطة التسليم ومبلغ الضمان، وسيرة الغرض."""
from datetime import date, timedelta

import streamlit as st

from core import admin as admin_auth, avatars, celebrate, orgs, rewards, store, ui
from core.session import commit, db, go, me
from views.common import need_account, spot_picker


def page():
    d, u = db(), me()
    celebrate.flush()  # احتفال «وصل طلبك» أو «صار غرضك متاح» يطلع هنا مرة وحدة
    it = store.item(d, st.session_state.get("item"))
    if st.button("العودة إلى الأغراض", key="back-items", type="tertiary", icon=":material/arrow_forward:"):
        go("items")
    is_admin = admin_auth.is_admin(u)
    if not it or (not is_admin and not store.can_see(d, u, it)):
        ui.md('<p class="hint">الغرض غير موجود.</p>')
        return
    if is_admin:
        with st.container(horizontal=True):
            ui.md('<p class="hint">وضع الإدارة: يمكنك مراجعة المنتج حتى لو كان مؤرشفًا.</p>')
            if st.button("تعديل المنتج من لوحة التحكم", key="admin-edit-item", type="primary", icon=":material/edit:"):
                st.session_state["admin_section"] = "items"
                st.session_state["page"] = "admin"
                st.rerun()
    owner = store.user(d, it["owner"])
    mine = it["owner"] == u["id"]
    track_view(d, u, it, mine)
    left, right = st.columns(2, gap="large")
    with left:
        ui.md(f'<div class="bigpic">{ui.pic(it)}</div>')
    with right:
        r = store.avg_rating(d, it["owner"])
        m = None if mine else store.far(d, u, it["owner"])
        far = f'<div><dt>المسافة عني</dt><dd>{m}</dd></div>' if m else ""
        notes = ""
        if it.get("cleanedOn"):
            notes += f'<div class="note fix"><b>نظيف</b><p>آخر تنظيف تأكد منه المعير: {store.fmt_long(it["cleanedOn"])}.</p></div>'
        if it.get("coll"):
            notes += (f'<div class="note fix"><b>قيمة الضمان: {it.get("dep", 0):,} ريال</b><p>'
                      + ('لا يدفعها المستعير عند الاستلام، بل يدفعها لك فقط إذا لم يرجع الغرض سليماً (ضاع أو رجع متضرراً).' if mine else
                         'لا تدفعها عند الاستلام. تدفعها لصاحب الغرض فقط إذا لم يرجع الغرض سليماً (ضاع أو رجع متضرراً).')
                      + '</p></div>')
        ui.md(f'<div style="display:grid;gap:14px"><div class="meta">{store.CATS[it["cat"]]["n"]} · {"غرضك" if mine else ui.esc(owner["name"])}</div>'
              f'<h1>{ui.esc(it["name"])}</h1><p>{ui.esc(it["desc"])}</p>{ui.tags(d, it)}'
              f'<dl class="facts"><div><dt>قيمة الضمان</dt><dd>{f"{it.get('dep', 0):,} ريال" if it.get("coll") else "بدون ضمان"}</dd></div><div><dt>أقصى مدة</dt><dd>{store.day_txt(it["maxDays"])}</dd></div>'
              f'<div><dt>المعير</dt><dd>{f"{r} من 5" if r else "جديد"}</dd></div>'
              f'{far}</dl>{owner_block(owner, mine, r)}{notes}</div>')
        if it.get("coll"):
            ui.explain("rahn")
        if u.get("guest"):
            need_account(f"لكي تطلب {it['name']}، تحتاج إلى حساب.", key="item")
        elif mine:
            owner_box(d, it)
        else:
            open_req = next((x for x in d["reqs"] if x["item"] == it["id"] and x["borrower"] == u["id"] and store.ongoing(x)), None)
            k = store.tkey(it["id"], u["id"], it["owner"])
            if open_req:
                with st.container(key="box-open"):
                    ui.md(f'<b>لديك طلب على هذا الغرض</b><p class="hint">{store.STATUS[open_req["status"]]} · {store.fmt_short(open_req["from"])} ← {store.fmt_short(open_req["due"])}</p>')
                    with st.container(horizontal=True):
                        if st.button("تابع الطلب", type="primary"):
                            go("mine", mine_tab="b")
                        if st.button(f"راسل {owner['name']}"):
                            go("chats", thread=k)
            else:
                request_form(d, u, it, owner, k)
    sira(d, it)


def owner_block(owner, mine, rating):
    """صاحب الغرض: صورته واسمه وشارته (لو منشأة) وتقييمه."""
    if mine:
        return ""
    bits = [f"تقييمه {rating} من 5" if rating else "معير جديد"]
    badge = orgs.badge_html(owner)
    return (f'<div class="ownerb">{avatars.html(owner, size=56)}<div><span class="meta">صاحب الغرض</span>'
            f'<b>{ui.esc(owner["name"])}</b>{badge}<div class="meta">{" · ".join(bits)}</div></div></div>')


def track_view(d, u, it, mine):
    """نسجل اهتمامك بتصنيف الغرض (مرة وحدة لكل فتحة، مو مع كل ضغطة في الصفحة). خاص فيك، يطلع في «مقترح لك» بس."""
    if u.get("guest") or mine or st.session_state.get("_viewed") == it["id"]:
        return
    st.session_state["_viewed"] = it["id"]
    if rewards.record_view(d, u["id"], it["cat"]):
        try:
            store.save(d)
        except store.Conflict:  # مو مهم لو ما انحفظ، ما نزعج المستخدم
            pass


def owner_box(d, it):
    with st.container(key="box-owner"):
        n_open = sum(1 for r in d["reqs"] if r["item"] == it["id"] and store.ongoing(r))
        ui.md(f'<b>هذا غرضك</b><p class="hint">{"عليه طلبات مفتوحة: " + str(n_open) + "." if n_open else "لا توجد عليه طلبات مفتوحة الآن."} تظهر الطلبات في «طلباتي ← أُعيرها».</p>')
        keys = list(store.AUD)
        aud = st.selectbox("من يرى الغرض؟", keys, index=keys.index(it.get("aud", "all")), format_func=lambda k: store.AUD[k], help=ui.TERMS["aud"][1])
        if aud != it.get("aud", "all"):
            it["aud"] = aud
            commit(f"أصبح الغرض {store.AUD[aud]}")
        with st.container(horizontal=True):
            if st.button("افتح طلباتي"):
                go("mine", mine_tab="l")
            if st.button("احذف الغرض", key="danger-del"):
                if n_open:
                    st.toast("لا يمكن حذفه وعليه طلب مفتوح")
                else:
                    d["items"] = [x for x in d["items"] if x["id"] != it["id"]]
                    store.save(d)
                    st.session_state["_toast"] = "حُذف الغرض"
                    go("items")


def request_form(d, u, it, owner, k):
    with st.container(key="box-req"):
        ui.md('<h2 style="font-size:18px!important">اطلب استعارة</h2>')
        b = store.busy(d, it["id"])
        min_from = date.fromisoformat(store.add_days(1, b["due"])) if b else date.today()
        if b:
            ui.md(f'<p class="hint">{"محجوز" if b["status"] == "approved" else "مُعار"} الآن ويرجع {store.fmt_long(b["due"])}. يمكنك طلبه لتاريخ بعده.</p>')
        c1, c2 = st.columns(2)
        start = c1.date_input("من تاريخ", value=min_from, min_value=min_from, key=f"rf-{it['id']}", format="DD/MM/YYYY")
        end = c2.date_input("تاريخ الإرجاع", value=start + timedelta(days=max(0, min(2, it["maxDays"]) - 1)), min_value=start,
                            key=f"rd-{it['id']}", format="DD/MM/YYYY")
        ui.md(f'<p class="hint">أقصى مدة {store.day_txt(it["maxDays"])}.</p>')
        places = list(store.PLACES)
        place = st.selectbox("أين التسليم؟", places, format_func=lambda x: store.PLACES[x], index=places.index("shop") if u["g"] == "f" else 0,
                             key=f"rp-{it['id']}", help=ui.TERMS["place"][1])
        spot, spot_note = None, ""
        if place == "pin":
            spot = spot_picker(f"spot-{it['id']}", store.my_loc(d, u), max_m=2000)
            spot_note = st.text_input("وصف المكان (اختياري)", placeholder="مثلاً: عند باب المسجد الشرقي", key=f"sn-{it['id']}")
        agree = True
        if it.get("coll"):
            ui.md(f'<b>قيمة الضمان: {it.get("dep", 0):,} ريال</b><p class="hint" style="margin-top:2px">تُدفع فقط إذا لم يرجع الغرض سليماً</p>')
            agree = st.checkbox(f"أوافق على دفع {it.get('dep', 0):,} ريال لصاحب الغرض إذا لم يرجع الغرض سليماً",
                                key=f"cd-{it['id']}")
            ui.md('<p class="hint">لا تدفع شيئاً عند الاستلام. الموقع يسجّل الاتفاق فقط، والدفع عند الحاجة يكون بينكما يداً بيد أو بالتحويل.</p>')
        ui.md(f'<p class="hint" style="color:var(--t9);font-weight:700">أرجعه في موعده لتحصل على {rewards.ONTIME_PTS} نقاط.</p>')
        err = None
        with st.container(horizontal=True):
            send = st.button(f"أرسل الطلب لـ{owner['name']}", type="primary", key=f"send-{it['id']}")
            if st.button(f"اسأل {owner['name']} أولاً"):
                go("chats", thread=k)
        if send:
            length = (end - start).days + 1
            if length > it["maxDays"]:
                err = f"المدة {store.day_txt(length)}، وأقصى مدة لهذا الغرض {store.day_txt(it['maxDays'])}."
            elif place == "pin" and not spot:
                err = "حدد نقطة التسليم داخل حيّك على الخريطة."
            elif not agree:
                err = "وافق على قيمة الضمان لإرسال الطلب."
            if err:
                ui.md(f'<p class="err">{ui.esc(err)}</p>')
                return
            rid = store.new_id("r")
            d["reqs"].append({"id": rid, "item": it["id"], "borrower": u["id"], "status": "pending",
                              "from": start.isoformat(), "due": end.isoformat(), "place": place,
                              "spot": {"lat": spot[0], "lon": spot[1], "note": spot_note.strip()} if spot else None,
                              "coll": {"desc": f"{it.get('dep', 0):,} ريال", "photo": None, "status": "held"} if it.get("coll") else None,
                              "out": [], "in": [], "rb": False, "rl": False})
            st.session_state.pop(f"spot-{it['id']}", None)
            commit(rerun=False)  # نحتفل بعد ما ينحفظ بس
            celebrate.celebrate("request", f"وصل طلبك لـ{owner['name']}", once=rid)
            st.rerun()


def sira(d, it):
    hist = sorted([r for r in d["reqs"] if r["item"] == it["id"] and r["status"] == "returned"], key=lambda r: r["returnedOn"], reverse=True)
    houses = len({r["borrower"] for r in hist})
    ui.md(f'<div class="sirahead" style="margin-top:28px"><h2>سيرة الغرض</h2><div class="served"><b class="num">{houses}</b><span>'
          f'{"بيت استفاد" if houses == 1 else "بيوت استفادت"} منه · {len(hist)} استعارة</span></div></div>')
    ui.explain("sira")
    if not hist:
        ui.md('<p class="hint">لم يُستعر حتى الآن. أول استعارة تبدأ سيرته.</p>')
    for r in hist:
        cond = '<span class="pill bad">رجع متضرراً</span>' if r.get("cond") == "damaged" else '<span class="pill ok">رجع سليماً</span>'
        note = f'<p class="hint">ملاحظة المعير: {ui.esc(r["cnote"])}</p>' if r.get("cnote") else ""
        with st.container(key=f"tl-{r['id']}"):
            ui.md(f'<div style="display:grid;gap:10px"><div class="tlh"><b>{ui.esc(store.user(d, r["borrower"])["name"])}</b><span>{store.fmt_short(r["from"])} ← '
                  f'{store.fmt_short(r["returnedOn"])} · {store.PLACES.get(r["place"], "")}</span>{cond}</div>'
                  f'<div class="ba">{ui.fig("وقت الاستلام", r.get("out"))}{ui.fig("وقت الإرجاع", r.get("in"))}</div>{note}</div>')
