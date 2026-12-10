"""حسابي: النقاط والأوسمة، والاهتمامات الخاصة، وتعديل الاسم وموقع البيت، والإعدادات (الوضع المبسط، نساء فقط)، ودعوة الأقارب، وأغراضي، والقاموس، وأدوات العرض."""
import streamlit as st

from core import orgs, rewards, store, ui
from core.session import commit, db, go, logout, me
from views.common import grid, home_picker
from views.login import save_location


def page():
    d, u = db(), me()
    hood = store.hood_of(d, u)
    lent = sum(1 for r in d["reqs"] if r["status"] == "returned" and (store.item(d, r["item"]) or {}).get("owner") == u["id"])
    bor = sum(1 for r in d["reqs"] if r["status"] == "returned" and r["borrower"] == u["id"])
    rs = rewards.stats(d, u["id"])
    initial = u["name"].replace("أبو ", "").replace("أم ", "")[:1]
    ui.station(f'<div class="prof"><div class="avatar" aria-hidden="true">{ui.esc(initial)}</div><div><h1>{ui.esc(u["name"])}</h1>{orgs.badge_html(u)}'
               f'<p class="sub" style="margin-top:4px!important">{ui.esc(u.get("home") or "")} · {ui.hood_label(hood)}{" · @" + ui.esc(u["user"]) if u.get("user") else ""}</p><div class="pstats">'
               f'<div><b>{store.avg_rating(d, u["id"]) or "—"}</b><span>تقييمك من 5</span></div><div><b>{lent}</b><span>مرة سلّفت</span></div>'
               f'<div><b>{bor}</b><span>مرة استعرت</span></div><div><b>{rs["points"]:,}</b><span>نقطة</span></div></div></div></div>')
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
        ui.md(f'<p><b>بيتك: {ui.esc(u.get("home") or "")}، {ui.hood_label(hood)}</b></p><p class="hint">حددته بالضبط على الخريطة. جيرانك يشوفون كم يبعد عنهم بس، مو مكانه.</p>')
        with st.container(horizontal=True):
            if st.button("عدّل اسمك وموقع بيتك"):
                st.session_state["show-hood"] = not st.session_state.get("show-hood", False)
                st.rerun()
            if st.button("اطلع من الحساب", key="me-out"):
                logout()
    with right, st.container(key="box-invite"):
        ui.md('<h2>ادعُ أقاربك ومعارفك في الحي</h2><p class="hint">كل ما زاد الجيران في الموقع، زادت الأغراض اللي تلقاها.</p>')
        who = st.text_input("اسم اللي بتدعوه", max_chars=40, placeholder="مثلاً: أخوي فهد")
        err = st.empty()
        if st.button("سجّل الدعوة وجهّز الرسالة", type="primary"):
            if not who.strip():
                err.markdown('<p class="err">اكتب اسم اللي بتدعوه.</p>', unsafe_allow_html=True)
            else:
                d["invites"].append({"by": u["id"], "who": who.strip(), "on": store.today().isoformat()})
                st.session_state["invite_text"] = (f"هلا {who.strip()}، أنا أستخدم «استعارة»، موقع نسلّف فيه بعض في حي {hood}. "
                                                   "سجّل وحدد بيتك على الخريطة، ونتبادل الأغراض بدل ما نشتري.")
                commit(f"سجّلنا دعوة {who.strip()}")
        if st.session_state.get("invite_text"):
            ui.md('<p class="hint">انسخ الرسالة من زر النسخ وأرسلها بالواتساب:</p>')
            st.code(st.session_state["invite_text"], language=None, wrap_lines=True)
        mine = [x for x in d["invites"] if x["by"] == u["id"]]
        if mine:
            ui.md('<ul class="list">' + "".join(f"<li>{ui.esc(x['who'])} · {store.fmt_short(x['on'])}</li>" for x in mine) + "</ul>")
    rewards_box(d, u, rs)
    if st.session_state.get("show-hood"):
        with st.container(key="box-home"):
            ui.md("<h2>عدّل بياناتك</h2>")
            name = st.text_input("اسمك", value=u["name"], max_chars=30, key="me-name")
            if name.strip() and name.strip() != u["name"] and st.button("احفظ الاسم", key="me-name-save"):
                u["name"] = name.strip()
                commit("تغيّر اسمك")
            res = home_picker("home", {"loc": u.get("loc"), "hood": u.get("hood"), "home": u.get("home")})
            save_location(d, u, res, "احفظ موقع بيتي")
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
        ui.md('<h2>قاموس استعارة</h2><dl class="gloss">' + "".join(f"<div><dt>{t}</dt><dd>{dsc}</dd></div>" for t, dsc in ui.TERMS.values()) + "</dl>")
    with right:
        ui.md('<div class="callout"><b>خصوصيتك</b><ul class="list"><li>مكان بيتك ما يطلع لأحد. جيرانك يشوفون كم يبعد عنهم بس.</li>'
              '<li>رقم البيت يطلع للي توافق تسلّمه غرض عند بيتك.</li>'
              '<li>اسمك ما يطلع في «اطلب بدون حرج» إلا للي تقبل عرضه.</li>'
              '<li>كلمة السر محفوظة مشفّرة، وما أحد يقدر يشوفها.</li></ul></div>')
        interests_box(d, u)


def rewards_box(d, u, rs):
    """نقاطك وأوسمتك: اللي حققتها، واللي باقية وكيف تحققها."""
    with st.container(key="box-rewards"):
        ui.md(f'<div style="display:flex;gap:12px;align-items:baseline;flex-wrap:wrap"><h2>نقاطك وأوسمتك</h2>'
              f'<span class="pill busy" style="font-size:15px">{rs["points"]:,} نقطة</span></div>'
              f'<p class="hint">تاخذ {rewards.OFFER_PTS} نقاط لكل غرض تعرضه، و{rewards.LEND_PTS} لكل غرض تسلّفه ويرجع لك، '
              f'و{rewards.ONTIME_PTS} لكل غرض ترجّعه في وقته، و{rewards.RATING_PTS} لكل تقييم {rewards.GOOD_RATING} أو 5.</p>')
        cells = []
        for b in sorted(rewards.badge_list(rs), key=lambda b: not b["earned"]):  # المحققة أول
            if b["earned"]:
                cells.append(f'<div style="border:2px solid var(--t2);background:var(--t05);border-radius:12px;padding:12px 14px;display:grid;gap:4px">'
                             f'<b style="color:var(--t9)">{b["name"]}</b><span class="hint">{b["desc"]}</span>'
                             '<span class="pill ok">حققته</span></div>')
            else:
                pct = round(b["have"] / b["goal"] * 100)
                cells.append(f'<div style="border:2px dashed var(--line);border-radius:12px;padding:12px 14px;display:grid;gap:6px;color:var(--mut)">'
                             f'<b style="color:var(--mut)">{b["name"]}</b><span class="hint">{b["how"]}</span>'
                             f'<div class="track" style="height:8px"><div class="fill" style="width:{pct}%"></div></div>'
                             f'<span class="hint">{b["have"]} من {b["goal"]}</span></div>')
        ui.md('<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,190px),1fr));gap:12px">' + "".join(cells) + '</div>')
        hide = st.toggle("أخفني من قائمة «أفضل الجيران»", value=bool(u.get("noRank")),
                         help="نقاطك وأوسمتك تبقى لك، بس اسمك ما يطلع لجيرانك في الميزان.")
        if hide != bool(u.get("noRank")):
            u["noRank"] = hide
            commit("انخفى اسمك من القائمة" if hide else "اسمك يطلع في القائمة")


def interests_box(d, u):
    """الاهتمامات اللي نستخدمها في «مقترح لك»: وش محفوظ، وزر يمسحها، وزر يوقّفها."""
    ints = u.get("interests") or {}
    n_needs = sum(1 for n in d["needs"] if n["by"] == u["id"])
    with st.container(key="box-interests"):
        ui.md('<h2>اهتماماتك (خاصة فيك)</h2><p class="hint">عشان نقترح لك أغراض في «مقترح لك»، نحفظ في حسابك كم مرة فتحت أغراض من كل تصنيف، '
              'ونحسب طلباتك في «اطلب بدون حرج». ما نحفظ وش فتحت بالضبط، وما يشوفها أحد غيرك.</p>')
        if ints:
            top = sorted(ints.items(), key=lambda kv: -kv[1])
            ui.md('<div class="tags">' + "".join(f'<span class="pill">{store.CATS[c]["n"]} · {v}</span>' for c, v in top if c in store.CATS) + '</div>')
        else:
            ui.md('<p class="hint">ما فيه اهتمامات محفوظة الحين.</p>')
        if n_needs:
            ui.md(f'<p class="hint">وتنحسب طلباتك ({n_needs}) لين تحذفها من «اطلب بدون حرج».</p>')
        off = st.toggle("وقّف الاقتراحات وما تحفظ اهتماماتي", value=bool(u.get("noRecs")))
        if off != bool(u.get("noRecs")):
            u["noRecs"] = off
            if off:
                u["interests"] = {}
            commit("وقفت الاقتراحات وانمسحت اهتماماتك" if off else "رجعت الاقتراحات")
        if ints and st.button("امسح اهتماماتي", key="me-clear-ints"):
            rewards.clear_interests(d, u["id"])
            commit("انمسحت اهتماماتك")
