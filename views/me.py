"""حسابي: النقاط والأوسمة، والاهتمامات الخاصة، وإعدادات الحساب (الصورة والاسم وكلمة السر)، وموقع البيت، والإعدادات (الوضع المبسط، نساء فقط)، ودعوة الأقارب، وأغراضي، والقاموس، وأدوات العرض."""
import streamlit as st

from core import account, avatars, orgs, rewards, store, theme, ui
from core.session import commit, db, go, logout, me
from views.common import grid, home_picker
from views.login import save_location


def page():
    d, u = db(), me()
    hood = store.hood_of(d, u)
    lent = sum(1 for r in d["reqs"] if r["status"] == "returned" and (store.item(d, r["item"]) or {}).get("owner") == u["id"])
    bor = sum(1 for r in d["reqs"] if r["status"] == "returned" and r["borrower"] == u["id"])
    rs = rewards.stats(d, u["id"])
    ui.station(f'<div class="prof">{avatars.html(u, size=104, viewer=u)}<div><h1>{ui.esc(u["name"])}</h1>{orgs.badge_html(u)}'
               f'<p class="sub" style="margin-top:4px!important">{ui.esc(u.get("home") or "")} · {ui.hood_label(hood)}{' · <bdi dir="ltr">@' + ui.esc(u["user"]) + '</bdi>' if u.get("user") else ""}</p><div class="pstats">'
               f'<div><b>{ui.count(store.avg_rating(d, u["id"]) or "—")}</b><span>تقييمك من 5</span></div><div><b>{ui.count(lent)}</b><span>مرة أعرت</span></div>'
               f'<div><b>{ui.count(bor)}</b><span>مرة استعرت</span></div><div><b>{ui.count(rs["points"])}</b><span>نقطة</span></div></div></div></div>')
    # الضغط على الأفتار فوق يفتح نافذة «غيّر صورتك» (الزر الحقيقي مخفي، والسكربت يضغطه)
    ui.md(AV_CSS)
    with st.container(key="avedit-wrap"):
        if st.button("غيّر صورتك", key="avedit"):
            avatar_dialog()
    st.html(f'<script data-av="edit">{AV_JS}</script>', unsafe_allow_javascript=True)
    # الصفحة مقسومة أقسام بدل ما يكون كل شي ورا بعض
    TABS = [("profile", "ملفي"), ("items", "أغراضي"), ("settings", "الإعدادات"), ("help", "مساعدة")]
    if st.session_state.get("show-hood"):
        st.session_state.me_tab = "settings"
    with st.container(key="me-tabs"):
        ui.seg(TABS, st.session_state.get("me_tab", "profile"), "me_tab")  # الضغطة تغيّر me_tab بنفسها
    tab = st.session_state.get("me_tab", "profile")
    if tab == "profile":
        rewards_box(d, u, rs)
        left, right = st.columns(2, gap="large")
        with left:
            invite_box(d, u, hood)
        with right:
            interests_box(d, u)
    elif tab == "items":
        my_items = [i for i in d["items"] if i["owner"] == u["id"]]
        with st.container(horizontal=True, vertical_alignment="center"):
            ui.md(f"<h2>أغراضي ({len(my_items)})</h2>")
            st.space("stretch")
            if st.button("أضف غرضاً", type="primary"):
                go("add")
        if my_items:
            grid(my_items, cols=4, prefix="me")
        else:
            ui.md(ui.empty("لم تضف أغراضاً حتى الآن", "أضف أول غرض تعيره لجيرانك.", "other"))
    elif tab == "settings":
        settings_box(d, u, hood)
        if st.session_state.get("show-hood"):
            with st.container(key="box-home"):
                ui.md("<h2>عدّل موقع بيتك</h2>")
                res = home_picker("home", {"loc": u.get("loc"), "hood": u.get("hood"), "home": u.get("home")})
                save_location(d, u, res, "احفظ موقع بيتي")
        account_box(d, u)
    else:
        help_box()


def settings_box(d, u, hood):
    """الإعدادات: عناوين قصيرة، والشرح داخل علامة (؟)."""
    with st.container(key="box-settings"):
        ui.md("<h2>إعداداتك</h2>")
        simple = st.toggle("الوضع المبسط", value=bool(u.get("simple")),
                           help="خط أكبر وأزرار أقل، ورقم للاتصال. " + ui.TERMS["simple"][1])
        if simple != bool(u.get("simple")):
            u["simple"] = simple
            commit("تم التفعيل" if simple else "تم الإيقاف")
        theme.toggle("thm-me", "الوضع الليلي")
        from core import sidebar
        opts = {"side": "على الجانب", "top": "في الأعلى"}
        cur = sidebar.position()
        pick = st.radio("مكان قائمة الصفحات", list(opts), index=list(opts).index(cur), format_func=opts.get,
                        horizontal=True, key="navpos-pick")
        if pick != cur:
            sidebar.set_position(pick)
            st.rerun()
        if u["g"] == "f":
            wo = st.toggle("نساء فقط", value=bool(u.get("womenOnly")),
                           help="ترين أغراض النساء فقط، وتُعرض أغراضك الجديدة للنساء. " + ui.TERMS["women"][1])
            if wo != bool(u.get("womenOnly")):
                u["womenOnly"] = wo
                commit("تم التفعيل" if wo else "تم الإيقاف")
        ui.md(f'<p><b>بيتك: {ui.esc(u.get("home") or "")}، {ui.hood_label(hood)}</b></p>'
              '<p class="hint">يرى جيرانك المسافة إليه فقط، لا موقعه.</p>')
        with st.container(horizontal=True):
            if st.button("عدّل موقع بيتك"):
                st.session_state["show-hood"] = not st.session_state.get("show-hood", False)
                st.rerun()
            if st.button("تسجيل الخروج", key="me-out"):
                logout()


def invite_box(d, u, hood):
    """ادعُ أقاربك: تكتب الاسم، ونجهز لك رسالة تنسخها."""
    with st.container(key="box-invite"):
        ui.md('<h2>ادعُ أقاربك ومعارفك</h2><p class="hint">كلما زاد الجيران في الموقع، زادت الأغراض.</p>')
        who = st.text_input("اسم من ستدعوه", max_chars=40, placeholder="مثلاً: أخي فهد")
        err = st.empty()
        if st.button("سجّل الدعوة وجهّز الرسالة", type="primary"):
            if not who.strip():
                err.markdown('<p class="err">اكتب اسم من ستدعوه.</p>', unsafe_allow_html=True)
            else:
                d["invites"].append({"by": u["id"], "who": who.strip(), "on": store.today().isoformat()})
                st.session_state["invite_text"] = (f"أهلاً {who.strip()}، أستخدم «استعارة»، موقعاً نتبادل فيه الإعارة بين جيران حي {hood}. "
                                                   "سجّل وحدد بيتك على الخريطة، ولنتبادل الأغراض بدلاً من شرائها.")
                commit(f"سجّلنا دعوة {who.strip()}")
        if st.session_state.get("invite_text"):
            ui.md('<p class="hint">انسخ الرسالة من زر النسخ وأرسلها عبر واتساب:</p>')
            st.code(st.session_state["invite_text"], language=None, wrap_lines=True)
        mine = [x for x in d["invites"] if x["by"] == u["id"]]
        if mine:
            ui.md('<ul class="list">' + "".join(f"<li>{ui.esc(x['who'])} · {store.fmt_short(x['on'])}</li>" for x in mine) + "</ul>")


def help_box():
    """مساعدة: القاموس والخصوصية، كل واحد ينفتح لما تضغط عليه."""
    with st.expander("قاموس استعارة: معنى كل كلمة في الموقع"):
        ui.md('<dl class="gloss">' + "".join(f"<div><dt>{t}</dt><dd>{dsc}</dd></div>" for t, dsc in ui.TERMS.values()) + "</dl>")
    with st.expander("خصوصيتك"):
        ui.md('<ul class="list"><li>موقع بيتك لا يظهر لأحد. يرى جيرانك المسافة إليه فقط.</li>'
              '<li>يظهر رقم البيت لمن توافق على تسليمه غرضاً عند بيتك.</li>'
              '<li>لا يظهر اسمك في «حاجات الحي» إلا لمن تقبل عرضه.</li>'
              '<li>كلمة السر محفوظة مشفّرة، ولا يستطيع أحد رؤيتها.</li></ul>')
    with st.expander("مميزات الموقع: المبني والنموذج"):
        ui.md('<p><b>مبني ببايثون (Built in Python)، ويعمل فعلياً:</b></p><ul class="list">'
              '<li>الحسابات للأفراد والجمعيات والمؤسسات، وكلمة السر مشفّرة</li><li>الخريطة وتحديد البيت والمسافة بين الجيران</li>'
              '<li>عرض الأغراض والبحث والتصنيفات وطلب الاستعارة والإرجاع والتقييم</li><li>المحادثة بين الجيران</li>'
              '<li>«حاجات الحي» و«مقترح لك»</li><li>النقاط والأوسمة وأفضل الجيران</li><li>عدّاد التوفير («توفير الحي»)</li><li>الوضع الليلي والوضع المبسط</li></ul>'
              '<p><b>نموذج فقط (Prototype only):</b></p><ul class="list"><li>دفع قيمة الضمان إلكترونياً: حالياً اتفاق بين الجارين</li>'
              '<li>تنبيهات الجوال خارج الموقع: التنبيهات حالياً داخل الموقع فقط</li></ul>')
    with st.expander("كيف أجمع النقاط؟"):
        ui.md(f'<p>تحصل على {rewards.OFFER_PTS} نقاط لكل غرض تعرضه، و{rewards.LEND_PTS} لكل غرض تعيره ويرجع إليك، '
              f'و{rewards.ONTIME_PTS} لكل غرض ترجعه في موعده، و{rewards.RATING_PTS} لكل تقييم {rewards.GOOD_RATING} أو 5.</p>')


def rewards_box(d, u, rs):
    """نقاطك وأوسمتك: اللي حققتها، واللي باقية وكيف تحققها."""
    with st.container(key="box-rewards"):
        ui.md(f'<div style="display:flex;gap:12px;align-items:baseline;flex-wrap:wrap"><h2>نقاطك وأوسمتك</h2>'
              f'<span class="pill busy" style="font-size:15px"><span class="num">{rs["points"]:,}</span> نقطة</span></div>'
              '<p class="hint">تجمع النقاط كلما عرضت أو أعرت أو أرجعت في الموعد. التفاصيل في «مساعدة».</p>')
        cells = []
        for b in sorted(rewards.badge_list(rs), key=lambda b: not b["earned"]):  # المحققة أول
            if b["earned"]:
                cells.append(f'<div style="border:1px solid rgba(19,122,111,.22);background:var(--t05);border-radius:var(--r-s);padding:14px 16px;display:grid;gap:4px">'
                             f'<b style="color:var(--t9)">{b["name"]}</b><span class="hint">{b["desc"]}</span>'
                             '<span class="pill ok">حققته</span></div>')
            else:
                pct = round(b["have"] / b["goal"] * 100)
                cells.append(f'<div style="border:1px dashed var(--hair2);border-radius:var(--r-s);padding:14px 16px;display:grid;gap:6px;color:var(--mut)">'
                             f'<b style="color:var(--mut)">{b["name"]}</b><span class="hint">{b["how"]}</span>'
                             f'<div class="track" style="height:8px"><div class="fill" style="width:{pct}%"></div></div>'
                             f'<span class="hint">{b["have"]} من {b["goal"]}</span></div>')
        ui.md('<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr));gap:12px">' + "".join(cells) + '</div>')
        hide = st.toggle("أخفني من قائمة «أفضل الجيران»", value=bool(u.get("noRank")),
                         help="تبقى نقاطك وأوسمتك لك، لكن اسمك لا يظهر لجيرانك في «توفير الحي».")
        if hide != bool(u.get("noRank")):
            u["noRank"] = hide
            commit("أُخفي اسمك من القائمة" if hide else "اسمك يظهر في القائمة")


def interests_box(d, u):
    """الاهتمامات اللي نستخدمها في «مقترح لك»: وش محفوظ، وزر يمسحها، وزر يوقّفها."""
    ints = u.get("interests") or {}
    n_needs = sum(1 for n in d["needs"] if n["by"] == u["id"])
    with st.container(key="box-interests"):
        ui.md('<h2>اهتماماتك (خاصة بك)</h2><p class="hint">نستخدمها في «مقترح لك»، ولا يراها أحد غيرك.</p>')
        if ints:
            top = sorted(ints.items(), key=lambda kv: -kv[1])
            ui.md('<div class="tags">' + "".join(f'<span class="pill">{store.CATS[c]["n"]} · {v}</span>' for c, v in top if c in store.CATS) + '</div>')
        else:
            ui.md('<p class="hint">لا توجد اهتمامات محفوظة الآن.</p>')
        if n_needs:
            ui.md(f'<p class="hint">وتُحتسب طلباتك ({n_needs}) حتى تحذفها من «حاجات الحي».</p>')
        off = st.toggle("أوقف الاقتراحات ولا تحفظ اهتماماتي", value=bool(u.get("noRecs")),
                        help="نحفظ عدد مرات فتحك لأغراض كل تصنيف، ونحتسب طلباتك في «حاجات الحي». لا نحفظ ما فتحته بالتحديد.")
        if off != bool(u.get("noRecs")):
            u["noRecs"] = off
            if off:
                u["interests"] = {}
            commit("أُوقفت الاقتراحات ومُسحت اهتماماتك" if off else "عادت الاقتراحات")
        if ints and st.button("امسح اهتماماتي", key="me-clear-ints"):
            rewards.clear_interests(d, u["id"])
            commit("مُسحت اهتماماتك")


def account_box(d, u):
    """إعدادات الحساب: الصورة، والاسم (أو اسم المنشأة)، وكلمة السر."""
    org = orgs.is_org(u)
    with st.container(key="box-account"):
        ui.md(ui.section("إعدادات الحساب", hint="تظهر صورتك واسمك لجيرانك في الأغراض والمحادثات و«توفير الحي»."))
        left, right = st.columns(2, gap="large")
        with left:
            photo_box(d, u, org)
            with st.form("acc-name", border=False):
                name = st.text_input("اسم المنشأة" if org else "اسمك", value=u["name"], max_chars=account.NAME_MAX,
                                     help=f"من {account.NAME_MIN} إلى {account.NAME_MAX} حرفاً. هذا هو الاسم الذي يراه الناس.")
                save = st.form_submit_button("احفظ الاسم", type="primary")
                if save:
                    e = account.change_name(d, u["id"], name)
                    if e:
                        ui.md(f'<p class="err">{ui.esc(e)}</p>')
                    else:
                        commit("تغيّر اسم المنشأة" if org else "تغيّر اسمك")
        with right:
            ui.md('<h3>كلمة السر</h3><p class="hint">للتأكد من أنك صاحب الحساب، اكتب كلمة السر الحالية أولاً.</p>')
            with st.form("acc-pw", border=False, clear_on_submit=True):
                old = st.text_input("كلمة السر الحالية", type="password", autocomplete="current-password")
                new = st.text_input("كلمة السر الجديدة", type="password", autocomplete="new-password",
                                    help=f"{account.PW_MIN} خانات أو أكثر.")
                again = st.text_input("أكّد كلمة السر الجديدة", type="password", autocomplete="new-password")
                if st.form_submit_button("غيّر كلمة السر", type="primary"):
                    e = account.change_password(d, u["id"], old, new, again)
                    if e:
                        ui.md(f'<p class="err">{ui.esc(e)}</p>')
                    else:
                        commit("تغيّرت كلمة السر. استخدم الجديدة في المرة القادمة.")


def photo_box(d, u, org, pre=""):
    """«غيّر صورتك»: ترفع صورة (نقصها مربع ونصغّرها)، أو ترجع للأفتار التلقائي."""
    ui.md(f"<h3>{'شعار المنشأة' if org else 'صورتك'}</h3>")
    has = bool(u.get("avatar"))
    now = "صورتك المرفوعة." if has else ("الشعار التلقائي للمنشآت." if org else "الصورة الرمزية التلقائية لحسابك.")
    who = ("تظهر صورتك للنساء فقط، ويرى الرجال الصورة الرمزية التلقائية." if u.get("g") == "f" and not org
           else "تظهر لجيرانك في الأغراض والمحادثات.")
    ui.md(f'<div class="avprev">{avatars.html(u, size=88, viewer=u)}<p class="hint">{now} يمكنك رفع صورة PNG أو JPG أو WEBP، '
          f'أقل من 3 ميغابايت، ونقصّها مربعاً من المنتصف.<br>{who}</p></div>')
    v = st.session_state.get(f"{pre}av-v", 0)  # نغيّر المفتاح بعد الحفظ عشان يفضى مكان الرفع
    f = st.file_uploader("غيّر الشعار" if org else "غيّر صورتك", type=avatars.TYPES, key=f"{pre}av-up-{v}", max_upload_size=3)
    if f is not None:
        data = f.getvalue()
        try:
            out = avatars.process(data)
        except ValueError as e:
            ui.md(f'<p class="err">{ui.esc(e)}</p>')
            out = None
        if out:
            ui.md(f'<div class="avprev">{avatars.html(u, size=88, src=avatars.preview_uri(out))}'
                  f'<p class="hint">هكذا ستظهر صورتك. {who}</p></div>')
            with st.container(horizontal=True):
                if st.button("احفظ الصورة", type="primary", key=f"{pre}av-save"):
                    e = avatars.set_photo(d, u["id"], data)
                    if e:
                        ui.md(f'<p class="err">{ui.esc(e)}</p>')
                    else:
                        st.session_state[f"{pre}av-v"] = v + 1
                        commit("تغيّرت صورتك")
                if st.button("لا، أبقها كما هي", key=f"{pre}av-cancel"):
                    st.session_state[f"{pre}av-v"] = v + 1
                    st.rerun()
    if has and st.button("العودة إلى الصورة التلقائية", key=f"{pre}av-reset"):
        if avatars.clear_photo(d, u["id"]):
            commit("عدت إلى الصورة التلقائية")


@st.dialog("غيّر صورتك")
def avatar_dialog():
    d, u = db(), me()
    photo_box(d, u, orgs.is_org(u), pre="dlg-")


AV_CSS = """<style>
.st-key-avedit-wrap{position:absolute!important;width:1px!important;height:1px!important;overflow:hidden!important;opacity:0!important;pointer-events:none!important}
[data-testid="stElementContainer"]:has(script[data-av="edit"]){display:none!important}
.prof .ava{cursor:pointer}
.prof .ava::after{content:"غيّر";position:absolute;left:50%;bottom:-6px;transform:translateX(-50%);z-index:3;padding:2px 10px;border-radius:999px;
  background:var(--t4,#57e3d8);color:#14313a;font:600 13px/1.6 var(--sans);box-shadow:0 0 0 2px rgba(42,19,97,.25);opacity:.95}
.prof .ava:hover::after{opacity:1}
</style>"""

# بدون علامة «أصغر من» داخل السكربت (st.html يشيله)
AV_JS = """
(function () {
  if (window.__avEdit) return; window.__avEdit = 1;
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('.prof .ava');
    if (!a) return;
    var b = document.querySelector('.st-key-avedit button');
    if (b) b.click();
  });
})();
""".replace("(function", "(function", 1)
