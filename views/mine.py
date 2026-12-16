"""طلباتي: كل طلب يمشي أربع خطوات: الطلب، والاستلام برمز وصورتين، والإرجاع برمز وصورتين وسؤال الميزان، والتقييم."""
import streamlit as st

from core import celebrate, store, ui
from core.session import commit, db, go, me
from views.common import view_location


def page():
    d, u = db(), me()
    celebrate.flush()  # احتفال «رجع الغرض» يطلع هنا مرة وحدة
    tab = st.session_state.get("mine_tab", "b")
    t = ui.seg([("b", "أستعيرها"), ("l", "أُعيرها")], tab, "mine")
    if t:
        st.session_state.mine_tab = t
        st.rerun()

    def rank(r):
        return 0 if store.late(r) > 0 else 1 if store.ongoing(r) else 2

    lst = [r for r in d["reqs"] if (it := store.item(d, r["item"])) and (r["borrower"] == u["id"] if tab == "b" else it["owner"] == u["id"])]
    lst.sort(key=lambda r: r["from"], reverse=True)
    lst.sort(key=rank)
    if not lst:
        ui.md(ui.empty("لم تستعر شيئاً حتى الآن." if tab == "b" else "لم يطلب أحد أغراضك حتى الآن.", icon="sync_alt"))
    for r in lst:
        card(d, u, r)


def card(d, u, r):
    it = store.item(d, r["item"])
    bor = r["borrower"] == u["id"]
    o = store.user(d, it["owner"] if bor else r["borrower"])
    L = store.late(r)
    k = store.tkey(it["id"], r["borrower"], it["owner"])
    with st.container(key=f"rq-{r['id']}"):
        if L > 0:
            ui.md(f'<style>.st-key-rq-{r["id"]}{{border:1.5px solid var(--r2)}}</style>')
        who = f"تستعيره من {o['name']}" if bor else f"يستعيره {o['name']}"
        ui.md(f'<div class="rqh"><div class="rqpic">{ui.pic(it)}</div><div><div class="meta">{ui.esc(who)} · {store.fmt_short(r["from"])} ← '
              f'{store.fmt_short(r["due"])} · {store.PLACES.get(r["place"], "")}</div><h3 style="margin:2px 0 6px!important">{ui.esc(it["name"])}</h3>'
              f'{ui.status_pill(r)}</div></div>')
        with st.container(horizontal=True):
            if r["status"] not in ("rejected", "cancelled"):
                n = store.unread_in(d, k, u["id"])
                if st.button("المحادثة" + (f" ({n} جديدة)" if n else ""), key=f"ch-{r['id']}", type="tertiary"):
                    go("chats", thread=k)
            if r.get("spot") and st.button("اعرض نقطة التسليم", key=f"sp-{r['id']}", type="tertiary"):
                view_location(r["spot"], "نقطة التسليم")
        ui.md(ui.steps(r, u["id"]))
        if L > 0:
            txt = (f"كان موعد الإرجاع {store.fmt_long(r['due'])}. أرجعه إلى {o['name']}، أو راسله لتمديد الموعد." if bor
                   else f"لم يُرجع {o['name']} الغرض منذ {store.fmt_long(r['due'])}. وصله تنبيه.")
            ui.md(f'<div class="note bad"><b>متأخر {store.day_txt(L)}</b><p>{ui.esc(txt)}</p></div>')
        with st.container(key=f"act-{r['id']}"):
            actions(d, u, r, it, o, bor)


def actions(d, u, r, it, o, bor):
    rid, s = r["id"], r["status"]
    if s == "pending":
        if bor:
            ui.md(f'<p>بانتظار موافقة {ui.esc(o["name"])}.</p>{ui.coll(r)}')
            if st.button("إلغاء الطلب", key=f"cn-{rid}"):
                r["status"] = "cancelled"
                commit("أُلغي الطلب")
        else:
            ui.md(f'<p>{ui.esc(o["name"])} يريد {ui.esc(it["name"])} من {store.fmt_long(r["from"])} حتى {store.fmt_long(r["due"])}. {store.rate_txt(d, r["borrower"])}.</p>{ui.coll(r)}')
            with st.container(horizontal=True):
                if st.button("وافق", key=f"ap-{rid}", type="primary"):
                    r["status"], r["code"] = "approved", store.gen_code()
                    commit(f"تمت الموافقة. رمز التسليم {r['code']}")
                if st.button("اعتذر", key=f"rj-{rid}"):
                    r["status"] = "rejected"
                    commit("وصله اعتذارك بلطف")
            ui.md('<p class="hint">يصله الاعتذار بصيغة «الغرض غير متاح في هذه الفترة»، بدون إحراج.</p>')
    elif s == "approved":
        if not bor:
            ui.codebox(r["code"], "رمز التسليم", f"أخبر {o['name']} بهذا الرمز عند تسليم الغرض له في {store.PLACES[r['place']]}. لا تبدأ مدة الاستعارة إلا بعد أن يكتبه ويصوّر الغرض.")
            ui.md(ui.coll(r))
            ui.explain("code")
        else:
            door = f' ({ui.esc(o.get("home") or "")}، يبعد عنك {store.dist_txt(store.dist(d, u, o["id"]))})' if r["place"] == "door" else ""
            ui.md(f'<p>عند استلام {ui.esc(it["name"])} من {ui.esc(o["name"])} في {store.PLACES[r["place"]]}{door}: اطلب منه رمز التسليم، وصوّر الغرض صورتين.</p>{ui.coll(r)}')
            ui.explain("code")
            with st.container(key=f"codein-{rid}"):
                code = st.text_input("رمز التسليم", max_chars=4, key=f"rc-{rid}", width=200)
            photos = ui.photo_inputs(f"out-{rid}", 2, "الصورة", it["cat"])
            err = st.empty()
            if st.button("أكّد الاستلام", key=f"rcv-{rid}", type="primary"):
                if code.strip() != r["code"]:
                    err.markdown('<p class="err">الرمز غير صحيح. اطلبه من المعير.</p>', unsafe_allow_html=True)
                elif not photos:
                    err.markdown('<p class="err">صوّر الغرض صورتين قبل التأكيد.</p>', unsafe_allow_html=True)
                else:
                    r["out"], r["status"] = photos, "active"
                    commit(f"تم الاستلام. موعد الإرجاع {store.fmt_long(r['due'])}")
    elif s == "active":
        if not bor:
            ui.md(f'<p>عند {ui.esc(o["name"])} منذ {store.fmt_long(r["from"])}، ويرجع {store.fmt_long(r["due"])}.</p>'
                  f'<div class="ba">{ui.fig("صور الاستلام", r.get("out"))}</div>{ui.coll(r)}')
            if store.late(r) > 0 and st.button("الغرض لم يُرجع" + ("، وقيمة الضمان مستحقة لي" if r.get("coll") else ""), key=f"danger-lost-{rid}"):
                r["status"] = "lost"
                if r.get("coll"):
                    r["coll"]["status"] = "transferred"
                commit("سجّلنا أن الغرض لم يُرجع")
        elif not st.session_state.get(f"ret-{rid}"):
            ui.md(f'<p>استلمته {store.fmt_long(r["from"])}. موعد الإرجاع {store.fmt_long(r["due"])}.</p>{ui.coll(r)}')
            if st.button("أريد إرجاعه", key=f"start-{rid}", type="primary"):
                st.session_state[f"ret-{rid}"] = True
                st.rerun()
        else:
            ui.md('<h4>صوّر الغرض قبل إرجاعه</h4>')
            photos = ui.photo_inputs(f"in-{rid}", 2, "الصورة", it["cat"])
            clean = st.checkbox("نظّفت الغرض قبل إرجاعه", key=f"cl-{rid}")
            ans = st.radio(f"لو لم تجد {it['name']} هنا، ماذا كنت ستفعل؟", list(store.ANS), format_func=lambda x: store.ANS[x], index=None, key=f"ans-{rid}")
            ui.md('<p class="hint">يدخل جوابك في «توفير الحي»، ولا يُحسب الأثر إلا إذا أجبت «سأشتري واحداً». أجب بصدق.</p>')
            err = st.empty()
            with st.container(horizontal=True):
                go_ = st.button("أظهر رمز الإرجاع", key=f"ret-btn-{rid}", type="primary")
                if st.button("لاحقاً", key=f"later-{rid}"):
                    st.session_state.pop(f"ret-{rid}", None)
                    st.rerun()
            if go_:
                if not photos:
                    err.markdown('<p class="err">صوّر الغرض صورتين قبل الإرجاع.</p>', unsafe_allow_html=True)
                elif not ans:
                    err.markdown('<p class="err">أجب عن سؤال التوفير.</p>', unsafe_allow_html=True)
                else:
                    r.update({"in": photos, "answer": ans, "clean": clean, "retCode": store.gen_code(), "status": "returning"})
                    st.session_state.pop(f"ret-{rid}", None)
                    commit("ظهر رمز الإرجاع. أخبر المعير به عند التسليم")
    elif s == "returning":
        if bor:
            ui.codebox(r["retCode"], "رمز الإرجاع", f"أخبر {o['name']} بهذا الرمز عند إرجاع الغرض إليه. يؤكد حالة الغرض، ولا تدفع قيمة الضمان إذا رجع سليماً.")
            ui.md(ui.coll(r))
        else:
            ui.md(f'<p>{ui.esc(o["name"])} يريد إرجاع {ui.esc(it["name"])}. قارن الصور، واطلب منه رمز الإرجاع.</p>'
                  f'<div class="ba">{ui.fig("وقت الاستلام", r.get("out"))}{ui.fig("وقت الإرجاع", r.get("in"))}</div>{ui.coll(r)}'
                  + ('<p class="hint">يقول المستعير إنه نظّف الغرض.</p>' if r.get("clean") else ""))
            with st.container(key=f"codein-{rid}"):
                code = st.text_input("رمز الإرجاع", max_chars=4, key=f"cc-{rid}", width=200)
            cond = st.radio("حالة الغرض", ["ok", "damaged"], format_func=lambda x: "رجع سليماً" if x == "ok" else "متضرر", index=None, horizontal=True, key=f"cond-{rid}")
            clean = st.checkbox("تأكدت أنه نظيف (تظهر عليه شارة «نظيف»)", value=bool(r.get("clean")), key=f"ck-{rid}")
            note = st.text_input("ملاحظة (اختياري)", max_chars=120, placeholder="مثلاً: خدش في الجانب", key=f"cn-{rid}")
            if r.get("coll"):
                ui.md('<p class="hint">إذا اخترت «متضرر» تصبح قيمة الضمان مستحقة لك. وإذا رجع سليماً لا يدفع المستعير شيئاً.</p>')
            err = st.empty()
            if st.button("أكّد الإرجاع", key=f"cf-{rid}", type="primary"):
                if code.strip() != r["retCode"]:
                    err.markdown('<p class="err">رمز الإرجاع غير صحيح. اطلبه من المستعير.</p>', unsafe_allow_html=True)
                elif not cond:
                    err.markdown('<p class="err">اختر حالة الغرض.</p>', unsafe_allow_html=True)
                else:
                    r.update({"cond": cond, "cnote": note.strip(), "returnedOn": store.today().isoformat(), "status": "returned"})
                    if r.get("coll"):
                        r["coll"]["status"] = "transferred" if cond == "damaged" else "returned"
                    it["cleanedOn"] = store.today().isoformat() if clean and cond == "ok" else None
                    if cond == "damaged":
                        commit("سجّلنا الضرر")
                    commit(rerun=False)  # نحتفل بعد ما ينحفظ بس
                    celebrate.celebrate("return", "رجع الغرض سليماً وأُضيف إلى سيرته", once=f"ret-{rid}")
                    st.rerun()
    elif s == "returned":
        if r.get("cond") == "damaged":
            ui.md(f'<div class="note bad"><b>رجع متضرراً</b><p>{ui.esc(r.get("cnote") or "سجّل المعير ضرراً بدون ملاحظة.")}</p></div>')
        else:
            ui.md(f'<div class="note fix"><b>رجع سليماً</b><p>رجع {store.fmt_long(r["returnedOn"])}.</p></div>')
        ui.md(ui.coll(r) + (f'<p class="hint">جوابك في «توفير الحي»: {store.ANS[r["answer"]]}</p>' if bor and r.get("answer") else ""))
        if r.get("rb") if bor else r.get("rl"):
            ui.md(f'<p class="hint">قيّمت {ui.esc(o["name"])}. شكراً.</p>')
        else:
            ui.md(f'<p><b>قيّم {ui.esc(o["name"])}</b></p>')
            with st.container(horizontal=True, key=f"rate-{rid}"):
                for n in range(1, 6):
                    if st.button(str(n), key=f"rb-{rid}-{n}"):
                        d["ratings"].append({"to": o["id"], "from": u["id"], "s": n})
                        r["rb" if bor else "rl"] = True
                        commit("وصل تقييمك")
    elif s == "rejected":
        ui.md(f'<p>{ui.esc(o["name"]) + " اعتذر، الغرض غير متاح في هذه الفترة." if bor else "اعتذرت عن هذا الطلب."}</p>')
    elif s == "cancelled":
        ui.md(f'<p>{"ألغيت الطلب." if bor else ui.esc(o["name"]) + " ألغى الطلب."}</p>')
    elif s == "lost":
        ui.md(f'<div class="note bad"><b>الغرض لم يُرجع</b><p>{"قيمة الضمان مستحقة لصاحب الغرض." if r.get("coll") else "لم يكن على الغرض ضمان. تواصلا مع بعضكما."}</p></div>')
