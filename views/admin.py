"""لوحة الإدارة: واجهة مستقلة لا تظهر إلا للحسابات المصرح لها."""
import streamlit as st

from core import admin, store, ui
from core.session import db, me


MENU = [
    ("overview", "نظرة عامة", "dashboard"),
    ("items", "المنتجات", "inventory_2"),
    ("users", "المستخدمون", "group"),
    ("requests", "طلبات الإعارة", "sync_alt"),
    ("districts", "الأحياء", "location_on"),
]


def _css():
    ui.md("""<style>
    [class*="st-key-admin-shell"]{display:grid;grid-template-columns:minmax(0,1fr) 250px;gap:18px;direction:ltr}
    [class*="st-key-admin-main"],[class*="st-key-admin-nav"]{direction:rtl}
    [class*="st-key-admin-main"]{min-width:0}
    [class*="st-key-admin-nav"]{background:var(--surf,#fff);border:1px solid var(--line);border-radius:var(--r-m,18px);padding:12px;box-shadow:var(--sh);height:max-content;position:sticky;top:76px}
    .admin-nav-title{padding:10px 12px 16px;border-bottom:1px solid var(--line);margin-bottom:8px}
    .admin-nav-title b{display:block;color:var(--ink);font-size:18px}.admin-nav-title span{color:var(--mut);font-size:13px}
    [class*="st-key-admin-nav"] .stButton button{width:100%!important;text-align:right!important;justify-content:flex-start!important;border:0!important;background:transparent!important;color:var(--mut)!important;margin:2px 0!important;min-height:44px!important}
    [class*="st-key-admin-nav"] .stButton button p{font-weight:600!important}
    [class*="st-key-admin-nav"] [class*="admin-active"] .stButton button{background:var(--l50)!important;color:var(--v6)!important;border-right:3px solid var(--v6)!important}
    .admin-search{background:var(--surf,#fff);border:1px solid var(--line);border-radius:var(--r-m,18px);padding:14px 16px;box-shadow:var(--sh);margin-bottom:16px}
    .admin-heading{display:flex;align-items:end;justify-content:space-between;gap:12px;margin:6px 0 16px}
    .admin-heading h1{font-size:clamp(24px,4vw,34px)!important;color:var(--ink)!important}.admin-heading p{color:var(--mut);font-size:14px;margin-top:5px}
    .admin-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:16px}
    .admin-kpi{background:var(--surf,#fff);border:1px solid var(--line);border-radius:var(--r-m,18px);padding:16px;box-shadow:var(--sh)}
    .admin-kpi b{display:block;font-size:30px;line-height:1.1;color:var(--ink)}.admin-kpi span{display:block;color:var(--mut);font-size:14px;margin-top:6px}
    .admin-card{background:var(--surf,#fff);border:1px solid var(--line);border-radius:var(--r-m,18px);padding:18px;box-shadow:var(--sh);margin-bottom:16px}
    .admin-card h2{font-size:19px!important;margin-bottom:12px!important}.admin-empty{color:var(--mut);padding:20px 0}
    .admin-row{display:flex;justify-content:space-between;gap:12px;padding:10px 0;border-bottom:1px solid var(--line);color:var(--body)}.admin-row:last-child{border-bottom:0}.admin-row small{color:var(--mut)}
    @media(max-width:850px){[class*="st-key-admin-shell"]{grid-template-columns:1fr}[class*="st-key-admin-nav"]{position:static;order:-1}.admin-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}
    @media(max-width:430px){.admin-kpis{grid-template-columns:1fr 1fr}.admin-kpi b{font-size:24px}}
    </style>""")


def _set_section(section):
    st.session_state["admin_section"] = section


def _nav(section):
    with st.container(key="admin-nav"):
        ui.md('<div class="admin-nav-title"><b>لوحة الإدارة</b><span>إدارة منصة استعارة</span></div>')
        for key, label, icon in MENU:
            cls = "admin-active" if key == section else "admin-idle"
            with st.container(key=f"admin-{cls}-{key}"):
                st.button(label, key=f"admin-nav-{key}", icon=f":material/{icon}:",
                          type="tertiary", on_click=_set_section, args=(key,))
        ui.md('<div style="height:8px"></div><p class="hint">صلاحيات الإدارة كاملة. كل العمليات الحساسة ستُسجل لاحقاً.</p>')


def _kpis(s):
    cells = [(s["users"], "حسابات المستخدمين"), (s["items"], "إجمالي المنتجات"),
             (s["requests"], "طلبات الإعارة"), (s["districts"], "الأحياء النشطة")]
    ui.md('<div class="admin-kpis">' + "".join(
        f'<div class="admin-kpi"><b>{v:,}</b><span>{ui.esc(label)}</span></div>' for v, label in cells
    ) + '</div>')


def _districts(s):
    rows = sorted(s["district_users"].items(), key=lambda x: (-x[1], x[0]))
    if not rows:
        ui.md('<p class="admin-empty">لا توجد بيانات أحياء بعد.</p>')
        return
    max_n = max(n for _, n in rows) or 1
    for name, n in rows[:12]:
        products = s["district_items"].get(name, 0)
        pct = round(n / max_n * 100)
        ui.md(f'<div class="admin-row"><span><b>{ui.esc(name)}</b><br><small>{n} مستخدم · {products} منتج</small></span>'
              f'<span class="pill busy">{pct}%</span></div>')


def _overview(d, s):
    _kpis(s)
    left, right = st.columns(2, gap="large")
    with left:
        with st.container(key="admin-card-districts"):
            ui.md("<h2>إحصائيات الأحياء</h2><p class='hint'>ملخص كل إحصائيات المدينة المنورة حسب الأحياء.</p>")
            _districts(s)
    with right:
        with st.container(key="admin-card-summary"):
            ui.md("<h2>ملخص التشغيل</h2>")
            for label, value in (("المنتجات التجريبية", s["demo_items"]), ("الطلبات المفتوحة", s["open_requests"]),
                                 ("الطلبات المكتملة", s["statuses"].get("returned", 0))):
                ui.md(f'<div class="admin-row"><span>{ui.esc(label)}</span><b>{value:,}</b></div>')


def _list_section(d, section, query):
    if section == "items":
        rows = d.get("items", [])
        if query:
            rows = [i for i in rows if query in str(i.get("name", "")).lower()]
        ui.md(f"<h2>المنتجات ({len(rows)})</h2><p class='hint'>هذه نسخة عرض أولية للقائمة؛ عمليات التعديل والحذف ستضاف بعد اعتماد التصميم.</p>")
        for item in rows[:30]:
            owner = store.user(d, item.get("owner"))
            ui.md(f'<div class="admin-row"><span><b>{ui.esc(item.get("name", "بدون اسم"))}</b><br><small>{ui.esc(owner.get("name", ""))} · {ui.esc(store.CATS.get(item.get("cat"), {}).get("n", "أخرى"))}</small></span><span class="pill">{ui.esc("تجريبي" if owner.get("demo") else "حقيقي")}</span></div>')
    elif section == "users":
        rows = d.get("users", [])
        ui.md(f"<h2>المستخدمون ({len(rows)})</h2>")
        for user in rows[:30]:
            ui.md(f'<div class="admin-row"><span><b>{ui.esc(user.get("name", ""))}</b><br><small>@{ui.esc(user.get("user", ""))} · {ui.esc(store.area_name(user) or "غير محدد")}</small></span><span class="pill">{ui.esc("Admin" if admin.is_admin(user) else "مستخدم")}</span></div>')
    elif section == "requests":
        ui.md(f"<h2>طلبات الإعارة ({len(d.get('reqs', []))})</h2>")
        for req in d.get("reqs", [])[:30]:
            item = store.item(d, req.get("item")) or {}
            ui.md(f'<div class="admin-row"><span><b>{ui.esc(item.get("name", "منتج محذوف"))}</b></span><span class="pill">{ui.esc(store.STATUS.get(req.get("status"), req.get("status", "غير معروف")))}</span></div>')
    else:
        ui.md("<h2>الأحياء</h2><p class='hint'>إجمالي الأحياء النشطة: %d</p>" % s["districts"])
        _districts(s)


def page():
    d, u = db(), me()
    if not admin.is_admin(u):
        ui.md('<div class="admin-card"><h2>غير مصرح</h2><p class="hint">هذه الصفحة متاحة لحسابات الإدارة فقط.</p></div>')
        return
    _css()
    s = admin.statistics(d)
    section = st.session_state.get("admin_section", "overview")
    query = st.text_input("بحث في لوحة الإدارة", placeholder="ابحث باسم المنتج أو المستخدم...", key="admin-search")
    ui.md('<div class="admin-heading"><div><h1>كل إحصائيات المدينة المنورة</h1><p>إدارة المنتجات والمستخدمين وطلبات الإعارة من مكان واحد.</p></div></div>')
    with st.container(key="admin-shell"):
        with st.container(key="admin-main"):
            with st.container(key="admin-card-content"):
                if section == "overview":
                    _overview(d, s)
                else:
                    _list_section(d, section, (query or "").strip().lower())
        _nav(section)
