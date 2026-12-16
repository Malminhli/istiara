"""الأغراض: كل أغراض الحي، بالبحث والتصنيف، أو كلوحة حالة (متاح، محجوز، تم التسليم)."""
import streamlit as st

from core import glass, orgs, store, ui
from core.session import db, go, me
from views import foryou
from views.common import grid, item_card


def page():
    d, u = db(), me()
    hood = store.hood_of(d, u)
    vis = [i for i in d["items"] if store.can_see(d, u, i)]
    free = sum(1 for i in vis if not store.busy(d, i["id"]))
    m = store.mizan(d)

    with st.container(key="hero"):
        left, right = st.columns([1.25, 1], gap="large", vertical_alignment="center")
        with left:
            where = f"أغراض جيرانك في {ui.hood_label(hood)} وحوله، والأقرب إليك أولاً"
            ui.md(f'<h1>{glass.words("ماذا تحتاج أن تستعير اليوم؟")}</h1><p class="sub">{where}. استعر الغرض بضعة أيام ثم أرجعه، '
                  'بدلاً من شراء نسخة تستخدمها مرة في السنة.</p>')
            if not u.get("simple"):
                with st.container(horizontal=True):
                    if st.button("أضف غرضاً تعيره", key="teal-add"):
                        go("auth", auth_tab="signup", _toast="لكي تضيف غرضاً، أنشئ حساباً") if u.get("guest") else go("add")
                    if st.button("لم تجد ما تريد؟", key="ghost-needs"):
                        go("needs")
        with right:
            ui.md(f'<div class="gwrap"><div class="glass"><span class="lbl">{ui.hood_label(hood)} حتى اليوم</span>'
                  f'<div class="gstats"><div><b>{ui.count(len(vis))}</b><span>غرض معروض</span></div><div><b>{ui.count(free)}</b><span>متاح الآن</span></div>'
                  f'<div><b>{ui.count(m["sar"])}</b><span>ريال وفّرها الحي</span></div></div></div></div>')
        ui.md(ui.PIXELS)

    if u.get("guest"):
        ui.md('<div class="note fix"><b>تتصفح كضيف</b><p>المسافات تقريبية من وسط الحي الذي اخترته. أنشئ حساباً وحدد بيتك بدقة لتكون المسافات أدق، ولتتمكن من الاستعارة.</p></div>')
    if u["g"] == "f" and u.get("womenOnly"):
        ui.md('<div class="note fix"><b>وضع النساء فقط مفعّل</b><p>ترين أغراض النساء فقط. يمكنك إيقافه من «حسابي».</p></div>')

    # البحث والتصنيفات أول شي تحت الترحيب، في مجموعة وحدة متقاربة (12px بينها، والأقسام 32px)
    ui.md(FILTER_CSS)
    with st.container(key="filterbox"):
        with st.container(horizontal=True, vertical_alignment="center", key="filters"):
            q = st.text_input("ابحث", placeholder="ابحث: مثقاب، كرسي متحرك، طابعة", label_visibility="collapsed", key="q", width=420)
            only_free = st.checkbox("المتاح فقط", key="avail")
            v = ui.seg([("grid", "الأغراض"), ("board", "لوحة الحالة")], st.session_state.get("view", "grid"), "view")
            if v:
                st.session_state.view = v
                st.rerun()
        # مين يعير: الكل، أو «من استعارة»، أو المنشآت (بدل الأشرطة المنفصلة). شكله تبويبات نصية عشان ما يشبه مفتاح العرض
        ui.seg([("all", "الجميع"), ("off", "من استعارة"), ("org", "المنشآت")], st.session_state.get("src", "all"), "src")
        cats = [("all", "الكل")] + [(k, c["n"]) for k, c in store.CATS.items()]
        c = ui.chips(cats, st.session_state.get("cat", "all"), "cat")
        if c:
            st.session_state.cat = c
            st.rerun()
    src = st.session_state.get("src", "all")
    cat, view = st.session_state.get("cat", "all"), st.session_state.get("view", "grid")
    org_ids = org_section(d, u) if src == "org" else set()
    one_org = st.session_state.get("orgf")
    if one_org and one_org not in org_ids:  # المنشأة ما عادت حولك، أو رجعت لـ«كل المعيرين»
        one_org = st.session_state.orgf = None

    # شريط واحد بس: «مقترح لك»، ويطلع لما ما فيه بحث أو فلتر
    if not q and cat == "all" and src == "all" and not only_free and view == "grid":
        foryou.render(d, u)

    if not vis:
        msg = ("لم يعرض أحد غرضاً حتى الآن. أنشئ حساباً وكن أول من يعرض غرضاً لجيرانه." if u.get("guest")
               else "كن أول من يعرض غرضاً لجيرانه، وادعُ جيرانك من «حسابي»، أو انشر حاجتك في «اطلب بدون حرج».")
        ui.md(ui.empty("لا توجد أغراض حولك حتى الآن", msg, "other"))
        return
    all_orgs = {o["id"] for o in orgs.list_orgs(d)}
    official = {o["id"] for o in orgs.list_orgs(d) if orgs.is_official(o)}
    items = [i for i in vis if (cat == "all" or i["cat"] == cat) and (not only_free or not store.busy(d, i["id"]))
             and (src != "org" or (i["owner"] in all_orgs and i["owner"] not in official))
             and (src != "off" or i["owner"] in official) and (not one_org or i["owner"] == one_org)
             and (not q or q in f"{i['name']} {i['desc']} {store.CATS[i['cat']]['n']}")]
    items.sort(key=lambda i: (store.busy(d, i["id"]) is not None, store.dist(d, u, i["owner"]) or 0))
    if not items:
        with st.container(key="box-empty"):
            ui.md('<p class="hint">لا يوجد غرض يطابق بحثك. انشر حاجتك ودع جيرانك يعرضون عليك.</p>')
            if st.button("اطلب بدون حرج", type="primary"):
                go("needs")
        return

    if view == "board":
        ui.md(f'<p class="hint"><b>لوحة الحالة:</b> {ui.TERMS["board"][1]} تتغير الحالة تلقائياً مع كل طلب وتسليم.</p>')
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
                        far = store.far(d, u, it["owner"])
                        sub = "غرضك" if it["owner"] == u["id"] else store.user(d, it["owner"])["name"] + (f" · يبعد {far}" if far else "")
                    with st.container(key=f"bc-{it['id']}"):
                        ui.md(f'<div class="bc"><div class="rqpic">{ui.pic(it)}</div><div><b>{ui.esc(it["name"])}</b><span>{ui.esc(sub)}</span></div></div>')
                        if st.button(f"افتح {it['name']}", key=f"bco-{it['id']}"):
                            go("item", item=it["id"])
                if not xs:
                    ui.md('<p class="hint" style="padding:8px 4px;text-align:center">لا شيء هنا.</p>')
    else:
        grid(items, cols=3 if u.get("simple") else 4)
    ui.md(ui.story_html())


FILTER_CSS = """<style>
.st-key-filterbox{gap:12px!important}
.st-key-filters{flex-wrap:wrap!important;row-gap:10px!important}.st-key-filters>div:not(:first-child){flex-shrink:0!important}
.st-key-filters>[data-testid="stLayoutWrapper"]{min-width:max-content}
/* مصدر الأغراض: تبويبات نصية، المختار لون خفيف (مو نفس شكل مفتاح «الأغراض / لوحة الحالة») */
[class*="st-key-segsrc"]{background:none!important;box-shadow:none!important;padding:0!important}.st-key-segsrc{gap:4px!important}
.stApp .st-key-segsrc .stButton button{border-radius:999px!important;padding:0 14px!important}
.stApp .st-key-segsrc .stButton [data-testid="stBaseButton-primary"]{background:var(--l50)!important;color:var(--acc,var(--v6))!important;box-shadow:none!important}
/* الكمبيوتر: التصنيفات تلتف أسطر بدل ما تنقص؛ الجوال يبقى صف يتمرر */
@media (min-width:900px){[class*="st-key-chipscat"]{flex-wrap:wrap!important;overflow:visible!important;-webkit-mask-image:none!important;mask-image:none!important;row-gap:8px!important}}
</style>"""


ROW_CSS = """<style>
.st-key-orgrow,.st-key-offrow{flex-wrap:nowrap!important;overflow-x:auto;gap:12px!important;padding:4px 2px 10px;scrollbar-width:thin}
.st-key-orgrow>[data-testid="stLayoutWrapper"]{flex:none!important;width:260px!important}
.st-key-offrow>[data-testid="stLayoutWrapper"]{flex:none!important;width:230px!important}
.st-key-orgrow [class*="st-key-card-org-"],.st-key-offrow [class*="st-key-card-off-"]{height:100%}
[class*="st-key-card-org-"].on,[class*="st-key-card-org-"]:has(.orgc.on){box-shadow:0 0 0 2px var(--v6),var(--sh)!important}
.orgc{display:grid;grid-template-columns:48px minmax(0,1fr);gap:12px;align-items:center;padding:14px 14px 0}
.orgc .avatar{width:48px;height:48px;font-size:22px;border-radius:var(--r-xs)}
.orgc.off .avatar{background:var(--v9);color:var(--t4)}
.orgc b{display:block;color:var(--ink);font-size:16px;line-height:1.3;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.orgc span{font-size:13px;color:var(--mut)}
.orgf{display:flex;flex-wrap:wrap;gap:6px;padding:10px 14px 14px}
.st-key-orgrow{align-items:stretch!important}
.rowh{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px}
</style>"""


def org_section(d, u):
    """«الجمعيات الخيرية والمؤسسات»: المنشآت اللي في حيّك أو حوله، وكم غرض متاح عندها.
    تضغط على منشأة تشوف أغراضها بس. يرجّع أرقام المنشآت اللي طلعت."""
    near = orgs.near_orgs(d, u)
    if not near:
        return set()
    cur = st.session_state.get("orgf")
    ui.md(ROW_CSS + '<p class="hint">اضغط على منشأة لعرض أغراضها فقط.</p>')
    with st.container(key="orgrow", horizontal=True):
        for x in near:
            o = x["user"]
            initial = o["name"][:1]
            far = store.far(d, u, o["id"])
            sub = " · ".join(p for p in (ui.hood_label(o.get("hood")) if o.get("hood") else "", f"يبعد {far}" if far else "") if p)
            free = x["free"]
            count = ("لا يوجد لديها غرض متاح الآن" if not free else "غرض واحد متاح" if free == 1
                     else "غرضان متاحان" if free == 2 else f"{free} أغراض متاحة" if free <= 10 else f"{free} غرضاً متاحاً")
            on = " on" if cur == o["id"] else ""
            with st.container(key=f"card-org-{o['id']}"):
                ui.md(f'<div class="orgc{on}"><div class="avatar" aria-hidden="true">{ui.esc(initial)}</div>'
                      f'<div><b>{ui.esc(o["name"])}</b><span>{sub}</span></div></div>'
                      f'<div class="orgf">{orgs.badge_html(o)}<span class="pill {"ok" if free else ""}">{count}</span></div>')
                if st.button(f"اعرض أغراض {o['name']}", key=f"orgpick-{o['id']}"):
                    st.session_state.orgf = None if on else o["id"]
                    st.rerun()
    return {x["user"]["id"] for x in near}
