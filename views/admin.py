"""لوحة الإدارة: لا تظهر ولا تنفذ عملياتها إلا للحسابات المصرح لها."""
from pathlib import Path
import secrets
import streamlit as st
import folium
from streamlit_folium import st_folium

from core import admin, avatars, maps, store, ui
from core.session import commit, db, me

MENU = [
    ("overview", "نظرة عامة", "dashboard"),
    ("items", "المنتجات", "inventory_2"),
    ("users", "المستخدمون", "group"),
    ("requests", "طلبات الإعارة", "sync_alt"),
    ("districts", "الأحياء", "location_on"),
]


def _css():
    ui.md("""<style>
    /* صفحة Admin تستفيد من عرض الشاشة بدل حصرها داخل max-width الافتراضي */
    [data-testid="stMainBlockContainer"]{width:100%!important;max-width:none!important;padding-left:clamp(18px,3.5vw,64px)!important;padding-right:clamp(18px,3.5vw,64px)!important}
    [data-testid="stMainBlockContainer"] [class*="st-key-page-admin"]{width:100%!important;max-width:none!important}
    [class*="st-key-page-admin"]{background:radial-gradient(circle at 12% 8%,rgba(123,90,224,.16),transparent 30%),radial-gradient(circle at 78% 18%,rgba(87,227,216,.08),transparent 26%);border-radius:28px;padding:8px 4px 26px;animation:adminReveal .42s ease both}
    @keyframes adminReveal{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
    [class*="st-key-admin-shell"]{display:grid;grid-template-columns:minmax(0,1fr) 215px;gap:16px;direction:ltr}
    [class*="st-key-admin-main"],[class*="st-key-admin-nav"]{direction:rtl}[class*="st-key-admin-main"]{min-width:0}
    [class*="st-key-admin-nav"]{background:var(--surf);border:1px solid var(--hair2);border-radius:24px;padding:14px;box-shadow:var(--sh-2);height:max-content;position:sticky;top:76px}
    .admin-nav-title{padding:12px 12px 18px;margin-bottom:10px}.admin-nav-title b{display:block;color:var(--ink);font-size:19px;letter-spacing:-.02em}.admin-nav-title span{color:var(--mut);font-size:13px}
    [class*="st-key-admin-nav"] .stButton button{width:100%!important;text-align:right!important;justify-content:flex-start!important;border:0!important;background:transparent!important;color:var(--mut)!important;margin:2px 0!important;min-height:44px!important}
    [class*="st-key-admin-nav"] .stButton button,[class*="st-key-admin-nav"] .stButton button p,[class*="st-key-admin-nav"] .stButton button span{font-weight:600!important;text-decoration:none!important}[class*="st-key-admin-nav"] [class*="admin-active"] .stButton button{background:var(--l50)!important;color:var(--v6)!important;border-right:3px solid var(--v4)!important;border-radius:14px!important;box-shadow:var(--sh)}
    .admin-search{background:var(--surf);border:1px solid var(--hair2);border-radius:18px;padding:14px 16px;box-shadow:var(--sh);margin-bottom:16px}
    .admin-heading{display:flex;align-items:end;justify-content:space-between;gap:12px;margin:8px 0 20px}.admin-heading h1{font-size:clamp(28px,4vw,42px)!important;color:var(--ink)!important;letter-spacing:-.04em}.admin-heading p{color:var(--mut);font-size:14px;margin-top:7px}
    .admin-kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin-bottom:18px}.admin-kpi{position:relative;overflow:hidden;background:var(--surf);border:1px solid var(--hair2);border-radius:18px;padding:17px;box-shadow:var(--sh);transition:transform .18s ease}.admin-kpi:hover{transform:translateY(-3px)}.admin-kpi b{display:block;font-size:32px;line-height:1.1;color:var(--ink)}.admin-kpi span{display:block;color:var(--mut);font-size:14px;margin-top:7px}
    .admin-card{background:var(--surf);border:1px solid var(--hair2);border-radius:24px;padding:20px;box-shadow:var(--sh);margin-bottom:16px}.admin-card h2{font-size:20px!important;margin-bottom:12px!important;color:var(--ink)!important}.admin-empty{color:var(--mut);padding:20px 0}.live-dot{font-size:12px;color:var(--t7);font-weight:600;white-space:nowrap}
    .admin-row{display:flex;justify-content:space-between;gap:12px;padding:13px 0;color:var(--body);align-items:center}.admin-row small{color:var(--mut)}
    .admin-feed{display:grid;gap:10px}.admin-feed-item,.admin-stat-item{display:flex;justify-content:space-between;gap:14px;align-items:center;padding:13px 14px;border:1px solid var(--hair);border-radius:16px;background:var(--surf2)}.admin-feed-item b,.admin-stat-item b{display:block;color:var(--ink);font-size:14px}.admin-feed-item small,.admin-stat-item small{display:block;color:var(--mut);margin-top:4px;line-height:1.6}.admin-badge{flex:0 0 auto;border-radius:999px;padding:4px 9px;color:var(--t7);background:var(--t05);font-size:11px;font-weight:700;white-space:nowrap}.admin-stat-item .admin-progress{display:block;width:92px;height:5px;margin-top:8px;border-radius:99px;background:var(--line);overflow:hidden}.admin-stat-item .admin-progress i{display:block;height:100%;border-radius:inherit;background:linear-gradient(90deg,var(--v4),var(--t4))}
    .admin-product{display:grid;grid-template-columns:72px minmax(0,1fr) auto;gap:12px;align-items:center;padding:12px 0;border-bottom:1px solid var(--line)}.admin-product img{width:72px;height:58px;object-fit:cover;border-radius:12px}.admin-product b{color:var(--ink)}
    [class*="st-key-page-admin"]{background:var(--page);}
    @media(prefers-reduced-motion:reduce){[class*="st-key-page-admin"],.admin-kpi{animation:none;transition:none}}@media(max-width:850px){[class*="st-key-admin-shell"]{grid-template-columns:1fr}[class*="st-key-admin-nav"]{position:static;order:-1}.admin-kpis{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:430px){.admin-kpis{grid-template-columns:1fr 1fr}.admin-kpi b{font-size:24px}.admin-product{grid-template-columns:56px minmax(0,1fr)}.admin-product .stButton{grid-column:2}}
    </style>""")


def _set_section(section):
    st.session_state["admin_section"] = section


def _open_item(item_id):
    """يفتح المنتج الفعلي، ولا يعتمد على رابط شكلي أو اسم المنتج."""
    st.session_state["item"] = item_id
    st.session_state["page"] = "item"
    st.rerun()


def _nav(section):
    with st.container(key="admin-nav"):
        ui.md('<div class="admin-nav-title"><b>لوحة التحكم</b><span>إدارة منصة استعارة</span></div>')
        for key, label, icon in MENU:
            with st.container(key=f"admin-{'active' if key == section else 'idle'}-{key}"):
                st.button(label, key=f"admin-nav-{key}", icon=f":material/{icon}:", type="tertiary", on_click=_set_section, args=(key,))
        ui.md('<p class="hint">تحديث البيانات يتم بعد الحفظ مباشرة، ولا تظهر هذه القائمة للحسابات العادية.</p>')


def _kpis(s):
    cells = [(s["users"], "حسابات المستخدمين"), (s["items"], "إجمالي المنتجات"), (s["requests"], "طلبات الإعارة"), (s["districts"], "الأحياء النشطة")]
    ui.md('<div class="admin-kpis">' + "".join(f'<div class="admin-kpi"><b>{v:,}</b><span>{ui.esc(label)}</span></div>' for v, label in cells) + "</div>")


def _districts(s, selected=None):
    all_rows = sorted(s["district_users"].items(), key=lambda x: (-x[1], x[0]))
    max_n = max((n for _, n in all_rows), default=1) or 1
    rows = all_rows
    if selected and selected not in ("الكل", "تلقائي"):
        rows = [(selected, s["district_users"].get(selected, 0))]
    if not rows:
        ui.md('<p class="admin-empty">لا توجد بيانات أحياء بعد.</p>')
        return
    for name, n in rows[:30]:
        products = s["district_items"].get(name, 0)
        pct = round(n / max_n * 100)
        ui.md(f'<div class="admin-stat-item"><span><b>{ui.esc(name)}</b><small>{n} مستخدم · {products} منتج</small><span class="admin-progress"><i style="width:{pct}%"></i></span></span><span class="admin-badge">{pct}%</span></div>')


def _district_map(s):
    """خريطة حقيقية بحدود أحياء المدينة الموجودة في data/madinah.json."""
    counts = s["district_users"]
    max_n = max(counts.values(), default=1) or 1
    # نبدأ من مكوّن الموقع الأصلي نفسه، حتى تبقى طبقات الشوارع/القمر الصناعي
    # وزر «وين أنا» متطابقة مع الخريطة المستخدمة في بقية الموقع.
    m = maps.spot_map(maps.CENTER, editable=False, zoom=12)
    for district in maps.districts():
        name = district["name"]
        if name == maps.HARAM:
            continue
        users = counts.get(name, 0)
        items = s["district_items"].get(name, 0)
        ratio = users / max_n
        color = "#57e3d8" if ratio >= .75 else ("#9d7cff" if ratio >= .35 else "#4f29b7")
        for ring in district["rings"]:
            folium.Polygon(
                ring, color=color, weight=1.4, fill=True, fill_color=color,
                fill_opacity=.22 if users else .07,
                tooltip=f"حي {name} · {users} مستخدم · {items} منتج",
            ).add_to(m)
    st_folium(m, key="admin-district-map", height=560, use_container_width=True, returned_objects=["last_clicked"])


def _activity(d):
    events = []
    for item in d.get("items", [])[-3:][::-1]:
        owner = store.user(d, item.get("owner")) or {}
        events.append(("إضافة غرض جديد", f"{owner.get('name', 'مستخدم')} أضاف {item.get('name', 'غرضًا')}"))
    for user in d.get("users", [])[-2:][::-1]:
        events.append(("حساب جديد", f"انضم {user.get('name', 'مستخدم')} إلى استعارة"))
    if not events:
        events = [("لا توجد نشاطات بعد", "ستظهر هنا آخر تحديثات المنصة")]
    ui.md('<div class="admin-feed">')
    for title, text in events[:5]:
        ui.md(f'<div class="admin-feed-item"><span><b>{ui.esc(title)}</b><small>{ui.esc(text)}</small></span><span class="admin-badge">جديد</span></div>')
    ui.md('</div>')


def _overview(d, s):
    _kpis(s)
    # الخريطة بطاقة مستقلة بعرض لوحة الإدارة كاملًا؛ لا نحشرها داخل عمود ضيق.
    with st.container(key="admin-card-map"):
        ui.md("<h2>نشاط الأحياء</h2><p class='hint'>خريطة تفاعلية بحدود المدينة الفعلية. مرّر على الحي أو اضغط للتفاصيل، وتبدّل الطبقات من زر الخريطة.</p>")
        _district_map(s)
    left, right = st.columns(2, gap="large")
    with left:
        with st.container(key="admin-card-summary"):
            ui.md("<h2>النشاط الأخير <span class='live-dot'>● مباشر</span></h2>")
            _activity(d)
    with right:
        with st.container(key="admin-card-districts"):
            ui.md("<h2>أكثر الأحياء نشاطًا</h2><p class='hint'>ترتيب مباشر من بيانات المستخدمين والمنتجات.</p>")
            _districts(s)
        with st.container(key="admin-card-operations"):
            ui.md("<h2>ملخص التشغيل</h2>")
            ui.md('<div class="admin-feed">')
            for label, value in (("المنتجات التجريبية", s["demo_items"]), ("الطلبات المفتوحة", s["open_requests"]), ("الطلبات المكتملة", s["statuses"].get("returned", 0))):
                ui.md(f'<div class="admin-feed-item"><span><b>{ui.esc(label)}</b><small>يُحدّث تلقائيًا مع بيانات المنصة</small></span><strong>{value:,}</strong></div>')
            ui.md('</div>')


def _item_rows(d, query):
    rows = d.get("items", [])
    if query:
        rows = [i for i in rows if query in " ".join(str(i.get(k, "")) for k in ("name", "desc", "cat")).lower()
                or query in str(store.user(d, i.get("owner")).get("name", "")).lower()]
    return rows


def _items(d, query):
    rows = _item_rows(d, query)
    ui.md(f"<h2>المنتجات ({len(rows)})</h2><p class='hint'>اضغط على المنتج لفتح التفاصيل والتعديل. الوصف الطويل يظهر مختصرًا.</p>")
    if not rows:
        ui.md('<p class="admin-empty">ما لقيت منتجات مطابقة للبحث.</p>')
        return
    for item in rows[:50]:
        owner = store.user(d, item.get("owner")) or {}
        src = ui.img_src(item.get("photo"))
        # صور demo تُستخدم كمسار URL في HTML، لكن st.image يحتاج مسار ملف محلي.
        if isinstance(item.get("photo"), str) and item["photo"].startswith("demo:"):
            src = str(Path(__file__).resolve().parent.parent / "static" / "demo" / Path(item["photo"][5:]).name)
        desc = str(item.get("desc") or item.get("description") or "").strip()
        short = desc if len(desc) <= 100 else desc[:100].rstrip() + "..."
        with st.expander(f"{item.get('name', 'بدون اسم')} · {store.CATS.get(item.get('cat'), {}).get('n', 'أخرى')}"):
            cols = st.columns([1, 3])
            with cols[0]:
                if src: st.image(src, use_container_width=True)
            with cols[1]:
                st.markdown(f"**{ui.esc(item.get('name', 'بدون اسم'))}**")
                st.caption(short or "بدون وصف")
                st.caption(f"المعير: {owner.get('name', 'غير معروف')}")
            with st.form(f"edit-item-{item['id']}"):
                name = st.text_input("عنوان المنتج", value=item.get("name", ""))
                desc2 = st.text_area("الوصف", value=desc)
                cat = st.selectbox("التصنيف", list(store.CATS), format_func=lambda x: store.CATS[x]["n"], index=list(store.CATS).index(item.get("cat")) if item.get("cat") in store.CATS else 0)
                upload = st.file_uploader("استبدال الصورة", type=["jpg", "jpeg", "png", "webp"], key=f"item-photo-{item['id']}")
                if st.form_submit_button("حفظ التعديلات", type="primary"):
                    if not name.strip(): st.error("اكتب عنوانًا للمنتج.")
                    else:
                        item.update(name=name.strip(), desc=desc2.strip(), cat=cat)
                        if upload:
                            item["photo"] = ui.save_upload(upload)
                        commit("تم تحديث المنتج")
            if st.button(f"فتح صفحة المنتج: {item.get('name', 'بدون اسم')}", key=f"open-admin-item-{item['id']}", type="tertiary",
                         icon=":material/open_in_new:"):
                st.session_state["item"] = item["id"]
                st.session_state["page"] = "item"
                st.rerun()
            if st.checkbox("تأكيد حذف المنتج", key=f"archive-{item['id']}") and st.button("حذف المنتج", key=f"archive-btn-{item['id']}"):
                open_request = any(r.get("item") == item["id"] and store.ongoing(r) for r in d.get("reqs", []))
                if open_request:
                    # لا نكسر سجل الطلب المفتوح؛ نخفي المنتج عن العملاء ونحتفظ به للتدقيق.
                    item["archived"] = True
                    item["archivedBy"] = me().get("id")
                    commit("تم إخفاء المنتج لوجود طلب مفتوح")
                else:
                    owner_is_demo = bool(store.user(d, item.get("owner")).get("demo"))
                    if owner_is_demo:
                        d.setdefault("deleted_demo_items", [])
                        if item["id"] not in d["deleted_demo_items"]:
                            d["deleted_demo_items"].append(item["id"])
                    d["items"] = [x for x in d["items"] if x["id"] != item["id"]]
                    commit("تم حذف المنتج نهائيًا")


def _users(d, query):
    rows = d.get("users", [])
    if query:
        rows = [u for u in rows if query in " ".join(str(u.get(k, "")) for k in ("name", "user", "hood")).lower()]
    ui.md(f"<h2>المستخدمون ({len(rows)})</h2><p class='hint'>لا يتم عرض كلمات المرور؛ يمكن تعيين كلمة مرور جديدة فقط.</p>")
    if not rows: ui.md('<p class="admin-empty">ما لقيت مستخدمين مطابقين.</p>'); return
    for user in rows[:50]:
        with st.expander(f"{user.get('name', '')} · @{user.get('user', '')}"):
            with st.form(f"edit-user-{user['id']}"):
                name = st.text_input("الاسم الظاهر", value=user.get("name", ""))
                username = st.text_input("اسم المستخدم", value=user.get("user", ""))
                new_pw = st.text_input("كلمة مرور جديدة (اختياري)", type="password")
                upload = st.file_uploader("صورة المستخدم", type=["jpg", "jpeg", "png", "webp"], key=f"avatar-{user['id']}")
                if st.form_submit_button("حفظ بيانات المستخدم", type="primary"):
                    uname = username.strip().lower()
                    taken = any(x["id"] != user["id"] and x.get("user", "").lower() == uname for x in d["users"])
                    if not name.strip() or not uname: st.error("الاسم واسم المستخدم مطلوبان.")
                    elif taken: st.error("اسم المستخدم مستخدم من حساب آخر.")
                    else:
                        user.update(name=name.strip(), user=uname)
                        if new_pw:
                            if len(new_pw) < 6: st.error("كلمة المرور لازم تكون 6 خانات أو أكثر."); continue
                            salt = secrets.token_hex(16); user.update(salt=salt, pw=store._hash(new_pw, salt))
                        if upload:
                            err = avatars.set_photo(d, user["id"], upload.getvalue())
                            if err: st.error(err); continue
                        commit("تم تحديث بيانات المستخدم")


def _requests(d, query):
    rows = d.get("reqs", [])
    if query:
        rows = [r for r in rows if query in " ".join(str(x).lower() for x in ((store.item(d, r.get("item")) or {}).get("name", ""), (store.user(d, r.get("borrower")) or {}).get("name", ""), (store.user(d, r.get("owner")) or {}).get("name", ""), r.get("status", "")))]
    status_options = [("all", "كل الحالات"), *store.STATUS.items()]
    status = st.selectbox("فلترة حسب الحالة", [key for key, _ in status_options],
                          format_func=lambda key: dict(status_options)[key], key="admin-request-status")
    sort_key = st.selectbox("فرز الطلبات", ["newest", "oldest", "due"],
                            format_func=lambda key: {"newest": "الأحدث أولاً", "oldest": "الأقدم أولاً", "due": "الأقرب للإرجاع"}[key],
                            key="admin-request-sort")
    if status != "all":
        rows = [r for r in rows if r.get("status") == status]
    if sort_key == "newest":
        rows.sort(key=lambda r: (r.get("from", ""), r.get("id", "")), reverse=True)
    elif sort_key == "oldest":
        rows.sort(key=lambda r: (r.get("from", ""), r.get("id", "")))
    else:
        rows.sort(key=lambda r: (r.get("due", "9999-99-99"), r.get("id", "")))
    ui.md(f"<h2>طلبات الإعارة ({len(rows)})</h2><p class='hint'>الفلتر والفرز يتحدثان مباشرة من سجلات الطلبات الفعلية.</p>")
    if not rows: ui.md('<p class="admin-empty">ما فيه طلبات إعارة مطابقة.</p>'); return
    ui.md('<div class="admin-feed">')
    for r in rows[:50]:
        item = store.item(d, r.get("item")) or {}; borrower = store.user(d, r.get("borrower")) or {}; owner = store.user(d, r.get("owner")) or store.user(d, item.get("owner")) or {}
        ui.md(f'<div class="admin-feed-item"><span><b>{ui.esc(item.get("name", "منتج محذوف"))}</b><small>المستعير: {ui.esc(borrower.get("name", "غير معروف"))} · المعير: {ui.esc(owner.get("name", "غير معروف"))}</small></span><span class="admin-badge">{ui.esc(store.STATUS.get(r.get("status"), r.get("status", "غير معروف")))}</span></div>')
    ui.md('</div>')


def _district_members(d, district):
    return [u for u in d.get("users", []) if admin._district(d, u) == district and not u.get("demo")]


def _district_items(d, district):
    return [i for i in d.get("items", []) if admin._district(d, store.user(d, i.get("owner")) or {}) == district]


def _district_requests(d, district):
    rows = []
    for request in d.get("reqs", []):
        item = store.item(d, request.get("item")) or {}
        borrower = store.user(d, request.get("borrower")) or {}
        owner = store.user(d, request.get("owner")) or store.user(d, item.get("owner")) or {}
        if district in {admin._district(d, borrower), admin._district(d, owner)}:
            rows.append((request, item, borrower, owner))
    return rows


def _district_details(d, s, district):
    members = _district_members(d, district)
    items = _district_items(d, district)
    requests = _district_requests(d, district)
    open_requests = sum(store.ongoing(r) for r, *_ in requests)
    choice = st.radio(
        "تفاصيل الحي",
        ["الإحصائيات", "المنتجات", "المستخدمون", "طلبات الإعارة"],
        horizontal=True,
        key=f"admin-district-view-{district}",
    )
    if choice == "الإحصائيات":
        ui.md(f'<h3>إحصائيات {ui.esc(district)}</h3><div class="admin-kpis"><div class="admin-kpi"><b>{len(members):,}</b><span>المستخدمون</span></div><div class="admin-kpi"><b>{len(items):,}</b><span>المنتجات</span></div><div class="admin-kpi"><b>{len(requests):,}</b><span>طلبات الإعارة</span></div><div class="admin-kpi"><b>{open_requests:,}</b><span>طلبات مفتوحة</span></div></div>')
    elif choice == "المنتجات":
        ui.md(f"<h3>منتجات حي {ui.esc(district)} ({len(items)})</h3>")
        if not items:
            ui.md('<p class="admin-empty">ما فيه منتجات مسجلة لهذا الحي.</p>')
        else:
            ui.md('<div class="admin-feed">')
            for item in items[:50]:
                owner = store.user(d, item.get("owner")) or {}
                category = store.CATS.get(item.get("cat"), {}).get("n", "أخرى")
                with st.container(key=f"district-item-{item['id']}"):
                    ui.md(f'<div class="admin-feed-item"><span><b>{ui.esc(item.get("name", "بدون اسم"))}</b><small>{ui.esc(category)} · المعير: {ui.esc(owner.get("name", "غير معروف"))}</small></span><span class="admin-badge">متاح</span></div>')
                    st.button("فتح تفاصيل المنتج", key=f"district-open-item-{item['id']}", type="tertiary", icon=":material/open_in_new:", on_click=_open_item, args=(item["id"],))
            ui.md('</div>')
    elif choice == "المستخدمون":
        ui.md(f"<h3>مستخدمو حي {ui.esc(district)} ({len(members)})</h3>")
        if not members:
            ui.md('<p class="admin-empty">ما فيه مستخدمين مسجلين لهذا الحي.</p>')
        else:
            ui.md('<div class="admin-feed">')
            for user in members[:50]:
                user_items = sum(1 for item in items if item.get("owner") == user.get("id"))
                ui.md(f'<div class="admin-feed-item"><span><b>{ui.esc(user.get("name", "بدون اسم"))}</b><small>@{ui.esc(user.get("user", ""))} · {user_items} منتج</small></span><span class="admin-badge">مستخدم</span></div>')
            ui.md('</div>')
    else:
        ui.md(f"<h3>طلبات إعارة حي {ui.esc(district)} ({len(requests)})</h3><p class='hint'>كل طلب يظهر فيه المنتج والمستعير والمعير والحالة.</p>")
        if not requests:
            ui.md('<p class="admin-empty">ما فيه طلبات إعارة لهذا الحي.</p>')
        else:
            ui.md('<div class="admin-feed">')
            for request, item, borrower, owner in requests[:50]:
                status = store.STATUS.get(request.get("status"), request.get("status", "غير معروف"))
                ui.md(f'<div class="admin-feed-item"><span><b>{ui.esc(item.get("name", "منتج محذوف"))}</b><small>المستعير: {ui.esc(borrower.get("name", "غير معروف"))} · المعير: {ui.esc(owner.get("name", "غير معروف"))}</small></span><span class="admin-badge">{ui.esc(status)}</span></div>')
            ui.md('</div>')


def _district_section(d, s, query=""):
    names = sorted({x["name"] for x in maps.districts() if x["name"] != maps.HARAM})
    query = (query or "").strip().lower()
    if query:
        names = [name for name in names if query in name.lower()]
        if not names:
            ui.md("<h2>الأحياء</h2><p class='admin-empty'>ما لقيت أحياء مطابقة للبحث.</p>")
            return
    options = ["تلقائي", "الكل"] + names
    selected = st.selectbox("اختيار الحي", options, key="admin-district-filter")
    label = "أعلى الأحياء نشاطًا" if selected == "تلقائي" else ("كل الأحياء" if selected == "الكل" else selected)
    ui.md(f"<h2>الأحياء</h2><p class='hint'>عرض: {ui.esc(label)} · إجمالي الأحياء النشطة: {s['districts']}</p>")
    _districts(s, selected if selected != "تلقائي" else None)
    if selected not in ("تلقائي", "الكل"):
        with st.container(key=f"admin-district-details-{selected}"):
            _district_details(d, s, selected)


def page():
    d, u = db(), me()
    if not admin.is_admin(u):
        ui.md('<div class="admin-card"><h2>غير مصرح</h2><p class="hint">هذه الصفحة متاحة لحسابات الإدارة فقط.</p></div>'); return
    _css(); s = admin.statistics(d)
    requested = st.query_params.get("admin_section")
    if requested in {x[0] for x in MENU}:
        st.session_state["admin_section"] = requested
    section = st.session_state.get("admin_section", "overview")
    query = st.text_input("بحث في لوحة الإدارة", placeholder="ابحث باسم المنتج أو المستخدم أو الحي أو الحالة...", key="admin-search")
    ui.md('<div class="admin-heading"><div><h1>كل إحصائيات المدينة المنورة</h1><p>تحكم آمن في المنتجات والمستخدمين وطلبات الإعارة والأحياء.</p></div></div>')
    with st.container(key="admin-shell"):
        with st.container(key="admin-main"):
            with st.container(key="admin-card-content"):
                if section == "overview": _overview(d, s)
                elif section == "items": _items(d, (query or "").strip().lower())
                elif section == "users": _users(d, (query or "").strip().lower())
                elif section == "requests": _requests(d, (query or "").strip().lower())
                else: _district_section(d, s, (query or "").strip().lower())
        _nav(section)
