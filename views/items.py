"""الأغراض: كل أغراض الحي، بالبحث والتصنيف، أو كلوحة حالة (متاح، محجوز، تم التسليم)."""
import streamlit as st

from core import store, ui
from core.session import db, go, me
from views.common import grid


def page():
    d, u = db(), me()
    hood = store.hood_of(d, u)
    vis = [i for i in d["items"] if store.can_see(d, u, i)]
    free = sum(1 for i in vis if not store.busy(d, i["id"]))
    m = store.mizan(d)

    with st.container(key="hero"):
        left, right = st.columns([1.25, 1], gap="large", vertical_alignment="center")
        with left:
            where = "أغراض أهل المدينة المنورة" if u.get("guest") else f"أغراض جيرانك في حي {ui.esc(hood)} وحوله، والأقرب لك أول"
            ui.md(f'<h1>وش تحتاج تستلف اليوم؟</h1><p class="sub">{where}. استعر الغرض لكم يوم ورجّعه، '
                  'بدل ما تشتري نسخة تستخدمها مرة في السنة.</p>')
            if not u.get("simple"):
                with st.container(horizontal=True):
                    if st.button("أضف غرض تسلّفه", key="teal-add"):
                        go("auth", auth_tab="signup", _toast="عشان تضيف غرض، أنشئ حساب") if u.get("guest") else go("add")
                    if st.button("ما لقيت اللي تبيه؟", key="ghost-needs"):
                        go("needs")
        with right:
            ui.md(f'<div class="gwrap"><i class="tq" aria-hidden="true"></i><div class="glass"><span class="lbl">{"المدينة المنورة" if u.get("guest") else "حي " + ui.esc(hood)} لين اليوم</span>'
                  f'<div class="gstats"><div><b>{len(vis)}</b><span>غرض معروض</span></div><div><b>{free}</b><span>متاح الحين</span></div>'
                  f'<div><b>{m["sar"]:,}</b><span>ريال وفّرها الحي</span></div></div></div></div>')
        ui.md(ui.PIXELS)

    if u.get("guest"):
        ui.md('<div class="note fix"><b>تتصفح كضيف</b><p>تشوف الأغراض المعروضة في المدينة. أنشئ حساب وحدد بيتك عشان نرتّبها لك من الأقرب ونكتب كم تبعد عنك، وتقدر تستلف.</p></div>')
    if u["g"] == "f" and u.get("womenOnly"):
        ui.md('<div class="note fix"><b>وضع النساء فقط مفعّل</b><p>تشوفين أغراض النساء بس. تقدرين تطفّينه من «حسابي».</p></div>')

    with st.container(horizontal=True, vertical_alignment="center"):
        q = st.text_input("ابحث", placeholder="ابحث: دريل، كرسي متحرك، طابعة", label_visibility="collapsed", key="q", width=420)
        only_free = st.checkbox("المتاح بس", key="avail")
        v = ui.seg([("grid", "الأغراض"), ("board", "لوحة الحالة")], st.session_state.get("view", "grid"), "view")
        if v:
            st.session_state.view = v
            st.rerun()
    cats = [("all", "الكل")] + [(k, c["n"]) for k, c in store.CATS.items()]
    c = ui.chips(cats, st.session_state.get("cat", "all"), "cat")
    if c:
        st.session_state.cat = c
        st.rerun()
    cat, view = st.session_state.get("cat", "all"), st.session_state.get("view", "grid")

    if not vis:
        msg = ("ما أحد عرض غرض لين الحين. أنشئ حساب وكن أول واحد يعرض غرض لجيرانه." if u.get("guest")
               else "كن أول واحد يعرض غرض لجيرانه، وادعُ جيرانك من «حسابي»، أو انشر حاجتك في «اطلب بدون حرج».")
        ui.md(f'<div class="note fix"><b>ما فيه أغراض حولك لين الحين</b><p>{msg}</p></div>')
        return
    items = [i for i in vis if (cat == "all" or i["cat"] == cat) and (not only_free or not store.busy(d, i["id"]))
             and (not q or q in f"{i['name']} {i['desc']} {store.CATS[i['cat']]['n']}")]
    items.sort(key=lambda i: (store.busy(d, i["id"]) is not None, store.dist(d, u, i["owner"]) or 0))
    if not items:
        with st.container(key="box-empty"):
            ui.md('<p class="hint">ما فيه غرض يطابق بحثك. انشر حاجتك وخلّ جيرانك يعرضون عليك.</p>')
            if st.button("اطلب بدون حرج", type="primary"):
                go("needs")
        return

    if view == "board":
        ui.md(f'<p class="hint"><b>لوحة الحالة:</b> {ui.TERMS["board"][1]} الحالة تتغير لحالها مع كل طلب وتسليم.</p>')
        cols = st.columns(3, gap="medium")
        spec = [("free", "متاح", "var(--s2)"), ("reserved", "محجوز، ينتظر التسليم", "var(--s1)"), ("out", "تم التسليم", "var(--s3)")]
        for col, (k, label, color) in zip(cols, spec):
            xs = [i for i in items if store.status_of(d, i["id"]) == k]
            with col, st.container(key=f"col3-{k}"):
                ui.md(f'<div class="board-h"><span class="dot" style="background:{color}"></span>{label}<span class="n">{len(xs)}</span></div>')
                for it in xs:
                    b = store.busy(d, it["id"])
                    if b:
                        who = store.user(d, b["borrower"])["name"]
                        sub = f"لـ{who} · يستلمه {store.fmt_short(b['from'])}" if b["status"] == "approved" else f"عند {who} · يرجع {store.fmt_short(b['due'])}"
                    else:
                        far = store.dist(d, u, it["owner"])
                        sub = "غرضك" if it["owner"] == u["id"] else store.user(d, it["owner"])["name"] + (f" · يبعد {store.dist_txt(far)}" if far is not None else "")
                    with st.container(key=f"bc-{it['id']}"):
                        ui.md(f'<div class="bc"><div class="rqpic">{ui.pic(it)}</div><div><b>{ui.esc(it["name"])}</b><span>{ui.esc(sub)}</span></div></div>')
                        if st.button(f"افتح {it['name']}", key=f"bco-{it['id']}"):
                            go("item", item=it["id"])
                if not xs:
                    ui.md('<p class="hint" style="padding:4px">ما فيه شي هنا.</p>')
    else:
        grid(items, cols=3 if u.get("simple") else 4)
