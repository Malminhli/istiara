"""الأغراض: أغراض الحي مع البحث والتصنيف وألسنة التصفية."""
import streamlit as st

from core import glass, orgs, store, ui
from core.session import db, go, me
from views import foryou
from views.common import grid, item_card

STAT_ICONS = {
    "items": '<svg class="stat-icon" viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="5" width="16" height="15" rx="2"/><path d="M8 3v4M16 3v4M4 10h16M8 14h3M8 17h6"/></svg>',
    "available": '<svg class="stat-icon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="m8 12 2.5 2.5L16 9"/></svg>',
    "saved": '<svg class="stat-icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 7.5h13a2 2 0 0 1 2 2v9H5a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2Z"/><path d="M5 7.5V5a2 2 0 0 1 2-2h10v4.5M15 13h5"/><circle cx="15" cy="13" r=".8"/></svg>',
}


def _set_browse(value):
    st.session_state["browse"] = value


def page():
    d, u = db(), me()
    vis = [i for i in d["items"] if store.can_see(d, u, i)]
    free = sum(1 for i in vis if not store.busy(d, i["id"]))
    m = store.mizan(d)

    with st.container(key="hero"):
        left, right = st.columns([1.25, 1], gap="large", vertical_alignment="center")
        with left:
            ui.md(f'<h1>{glass.words("ماذا تحتاج أن تستعير اليوم؟")}</h1>')
            if not u.get("simple"):
                with st.container(horizontal=True):
                    if st.button("+ أضف غرضاً", key="teal-add"):
                        go("auth", auth_tab="signup", _toast="لكي تضيف غرضاً، أنشئ حساباً") if u.get("guest") else go("add")
                    if st.button("انشر طلبك", key="ghost-needs"):
                        go("needs")
        with right:
            ui.md(f'<div class="gwrap"><div class="glass"><div class="gstats">'
                  f'<div><div class="stat-count"><b>{ui.count(len(vis))}</b>{STAT_ICONS["items"]}</div><span>عرض معروض</span></div>'
                  f'<div><div class="stat-count"><b>{ui.count(free)}</b>{STAT_ICONS["available"]}</div><span>متاح الآن</span></div>'
                  f'<div><div class="stat-count"><b>{ui.count(m["sar"])}</b>{STAT_ICONS["saved"]}</div><span>ريال وفّرها الحي</span></div>'
                  '</div></div></div>')

    if u.get("guest"):
        ui.md('<div class="note fix"><b>تتصفح كضيف</b><p>المسافات تقريبية من وسط الحي الذي اخترته. أنشئ حساباً وحدد بيتك بدقة لتكون المسافات أدق، ولتتمكن من الاستعارة.</p></div>')
    if u["g"] == "f" and u.get("womenOnly"):
        ui.md('<div class="note fix"><b>وضع النساء فقط مفعّل</b><p>ترين أغراض النساء فقط. يمكنك إيقافه من «حسابي».</p></div>')

    # البحث وألسنة التصفح في صف واحد، ثم التصنيفات في شريط أفقي واحد.
    ui.md(FILTER_CSS)
    with st.container(key="filterbox"):
        with st.container(horizontal=True, vertical_alignment="center", key="filters"):
            q = st.text_input("ابحث", placeholder="ابحث: مثقاب، كرسي متحرك، طابعة", label_visibility="collapsed", key="q", width="stretch")
            browse = st.session_state.get("browse", "all")
            with st.container(key="browse-tabs", horizontal=True, vertical_alignment="center"):
                for value, label in (("all", "الأغراض"), ("available", "المتاح فقط"), ("reserved", "المحجوز فقط")):
                    st.button(label, key=f"browse-{value}", type="primary" if browse == value else "secondary",
                              on_click=_set_browse, args=(value,))
        cats = [("all", "الكل")] + [(k, c["n"]) for k, c in store.CATS.items()]
        c = ui.chips(cats, st.session_state.get("cat", "all"), "cat")
        if c:
            st.session_state.cat = c
            st.rerun()
    browse = st.session_state.get("browse", "all")
    cat = st.session_state.get("cat", "all")

    # شريط واحد بس: «مقترح لك»، ويطلع لما ما فيه بحث أو فلتر.
    if not q and cat == "all" and browse == "all":
        foryou.render(d, u)

    if not vis:
        msg = ("لم يعرض أحد غرضاً حتى الآن. أنشئ حساباً وكن أول من يعرض غرضاً لجيرانه." if u.get("guest")
               else "كن أول من يعرض غرضاً لجيرانه، وادعُ جيرانك من «حسابي»، أو انشر طلبك في «طلبات الحي».")
        ui.md(ui.empty("لا توجد أغراض في حيّك حتى الآن", msg, "other"))
        return
    items = [i for i in vis if (cat == "all" or i["cat"] == cat)
             and (browse == "all" or (browse == "available" and not store.busy(d, i["id"]))
                  or (browse == "reserved" and store.busy(d, i["id"]) is not None))
             and (not q or q in f"{i['name']} {i['desc']} {store.CATS[i['cat']]['n']}")]
    items.sort(key=lambda i: (store.busy(d, i["id"]) is not None, store.dist(d, u, i["owner"]) or 0))
    if not items:
        with st.container(key="box-empty"):
            ui.md('<p class="hint">لا يوجد غرض يطابق بحثك. انشر طلبك ودع جيرانك يعرضون عليك.</p>')
            if st.button("انشر طلبك", type="primary"):
                go("needs")
        return

    grid(items, cols=3 if u.get("simple") else 4)
    ui.md(ui.story_html())


FILTER_CSS = """<style>
.st-key-filterbox{gap:10px!important}
.st-key-filters{flex-wrap:nowrap!important;align-items:center!important;gap:8px!important;min-width:0}
.st-key-filters>[data-testid="stLayoutWrapper"]:has([data-testid="stTextInput"]){flex:1 1 auto!important;min-width:180px!important;width:auto!important}
.st-key-browse-tabs{direction:rtl;flex-wrap:nowrap!important;gap:6px!important;flex:0 0 auto!important;width:auto!important}
.st-key-browse-tabs>[data-testid="stElementContainer"]{width:auto!important;flex:none!important}
.stApp .st-key-browse-tabs .stButton button{min-height:40px!important;padding:0 12px!important;border-radius:11px!important;font-size:13px!important;font-weight:600!important;white-space:nowrap;border:1px solid #ded9e8!important;background:#fff!important;color:#4e485a!important;box-shadow:none!important}
.stApp .st-key-browse-tabs .stButton button[data-testid="stBaseButton-primary"]{background:#f1eafa!important;border-color:#c8b3e9!important;color:#542b96!important}
.stApp [class*="st-key-chipscat"]{flex-wrap:nowrap!important;overflow-x:auto!important;overflow-y:hidden!important;scrollbar-width:none!important;gap:6px!important;padding:0 0 3px!important;mask-image:none!important;-webkit-mask-image:none!important}
.stApp [class*="st-key-chipscat"]::-webkit-scrollbar{display:none!important}
@media(max-width:760px){.st-key-filters{flex-wrap:wrap!important}.st-key-filters>[data-testid="stLayoutWrapper"]:has([data-testid="stTextInput"]){flex:1 1 100%!important}.st-key-browse-tabs{width:100%!important;justify-content:flex-start!important}.stApp .st-key-browse-tabs .stButton button{padding-inline:10px!important}}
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
