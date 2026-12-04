"""حسابي: الإعدادات (الوضع المبسط، نساء فقط)، وتغيير الحي، ودعوة الأقارب، وأغراضي، والقاموس، وأدوات العرض."""
import streamlit as st

from core import store, ui
from core.session import commit, db, go, me
from views.common import grid, map_block


def page():
    d, u = db(), me()
    lent = sum(1 for r in d["reqs"] if r["status"] == "returned" and (store.item(d, r["item"]) or {}).get("owner") == u["id"])
    bor = sum(1 for r in d["reqs"] if r["status"] == "returned" and r["borrower"] == u["id"])
    initial = u["name"].replace("أبو ", "").replace("أم ", "")[:1]
    ui.station(f'<div class="prof"><div class="avatar" aria-hidden="true">{ui.esc(initial)}</div><div><h1>{ui.esc(u["name"])}</h1>'
               f'<p class="sub" style="margin-top:4px!important">{ui.esc(u["home"])} · حي {ui.esc(u["hood"])}</p><div class="pstats">'
               f'<div><b>{store.avg_rating(d, u["id"]) or "—"}</b><span>تقييمك من 5</span></div><div><b>{lent}</b><span>مرة سلّفت</span></div>'
               f'<div><b>{bor}</b><span>مرة استعرت</span></div></div></div></div>')
    left, right = st.columns(2, gap="large")
    with left, st.container(key="box-settings"):
        ui.md("<h2>إعداداتك</h2>")
        simple = st.toggle("الوضع المبسط: خط أكبر وأزرار أقل، ورقم للاتصال", value=bool(u.get("simple")), help=ui.TERMS["simple"][1])
        if simple != bool(u.get("simple")):
            u["simple"] = simple
            commit("تفعّل" if simple else "انطفى")
        if u["g"] == "f":
            wo = st.toggle("نساء فقط: تشوفين أغراض النساء بس، وأغراضك الجديدة تنعرض للنساء", value=bool(u.get("womenOnly")), help=ui.TERMS["women"][1])
            if wo != bool(u.get("womenOnly")):
                u["womenOnly"] = wo
                commit("تفعّل" if wo else "انطفى")
        ui.md(f'<p><b>حيّك: حي {ui.esc(u["hood"])}</b></p><p class="hint">اخترته من الخريطة وأكّدته. توثيق نفاذ والعنوان الوطني خطة مستقبلية.</p>')
        if st.button("غيّر حيّك"):
            st.session_state["show-hood"] = not st.session_state.get("show-hood", False)
            st.rerun()
    with right, st.container(key="box-invite"):
        ui.md('<h2>ادعُ أقاربك ومعارفك في الحي</h2><p class="hint">كل ما زاد الجيران في الموقع، زادت الأغراض اللي تلقاها.</p>')
        who = st.text_input("اسم اللي بتدعوه", max_chars=40, placeholder="مثلاً: أخوي فهد")
        err = st.empty()
        if st.button("سجّل الدعوة وجهّز الرسالة", type="primary"):
            if not who.strip():
                err.markdown('<p class="err">اكتب اسم اللي بتدعوه.</p>', unsafe_allow_html=True)
            else:
                d["invites"].append({"by": u["id"], "who": who.strip(), "on": store.today().isoformat()})
                st.session_state["invite_text"] = (f"هلا {who.strip()}، أنا أستخدم «سلّفني»، موقع نسلّف فيه بعض في حي {u['hood']}. "
                                                   "سجّل واختر حيّك من الخريطة، ونتبادل الأغراض بدل ما نشتري.")
                commit(f"سجّلنا دعوة {who.strip()}")
        if st.session_state.get("invite_text"):
            ui.md('<p class="hint">انسخ الرسالة من زر النسخ وأرسلها بالواتساب:</p>')
            st.code(st.session_state["invite_text"], language=None, wrap_lines=True)
        mine = [x for x in d["invites"] if x["by"] == u["id"]]
        if mine:
            ui.md('<ul class="list">' + "".join(f"<li>{ui.esc(x['who'])} · {store.fmt_short(x['on'])}</li>" for x in mine) + "</ul>")
    if st.session_state.get("show-hood"):
        with st.container(key="box-hood"):
            ui.md("<h2>غيّر حيّك</h2>")
            sel = map_block("mehood")
            if sel and sel != u["hood"] and st.button(f"إيه، انتقل لحي {sel}", type="primary"):
                u["hood"], u["verified"] = sel, "map"
                st.session_state["mehood-clear"] = True
                st.session_state["show-hood"] = False
                commit(f"صار حيّك: {sel}")
    my_items = [i for i in d["items"] if i["owner"] == u["id"]]
    with st.container(horizontal=True, vertical_alignment="center"):
        ui.md(f"<h2>أغراضي ({len(my_items)})</h2>")
        st.space("stretch")
        if st.button("أضف غرض", type="primary"):
            go("add")
    if my_items:
        grid(my_items, cols=4, prefix="me")
    else:
        ui.md('<p class="hint">ما أضفت أغراض لين الحين.</p>')
    left, right = st.columns(2, gap="large")
    with left, st.container(key="box-gloss"):
        ui.md('<h2>قاموس سلّفني</h2><dl class="gloss">' + "".join(f"<div><dt>{t}</dt><dd>{dsc}</dd></div>" for t, dsc in ui.TERMS.values()) + "</dl>")
    with right:
        ui.md('<div class="callout"><b>وش اللي تجريبي في هالنسخة؟</b><ul class="list"><li>الحسابات تجريبية، وتبدّل بينها من أعلى الصفحة.</li>'
              '<li>البيانات محفوظة في ملف <code>data/db.json</code> على الجهاز اللي يشغّل الموقع، ويتشاركها كل اللي يفتحونه.</li>'
              '<li>التنبيهات داخل الموقع، ما توصل رسالة جوال.</li><li>رقم الاتصال وأرقام الكربون تجريبية.</li></ul></div>')
        with st.container(key="box-tools"):
            ui.md('<b>أدوات العرض</b><p class="hint">ترجّع كل البيانات التجريبية زي أول مرة.</p>')
            with st.container(horizontal=True):
                if st.button("رجّع البيانات التجريبية", key="danger-reset"):
                    hood = u["hood"]
                    nd = store.reset()
                    for x in nd["users"]:
                        x["hood"] = hood
                    st.session_state.db = nd
                    commit("رجعت البيانات التجريبية")
                if st.button("اطلع من الحساب"):
                    st.session_state.pop("uid", None)
                    st.session_state.page = "items"
                    st.query_params.clear()
                    st.rerun()
