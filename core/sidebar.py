"""القائمة الجانبية: بدل شريط التبويبات اللي فوق. تنفتح يمين الصفحة بثلاث حالات:

- hidden: مخفية. زر ☰ في الشريط العلوي (جنب صورتك) يرجّعها.
- rail:   شريط ضيق فيه الأيقونات بس، وفوقه زر X يخفيه وزر ☰ يوسّعه.
- wide:   القائمة كاملة: صورتك واسمك، الصفحات بأسمائها، وتحت الوضع الليلي وتسجيل الخروج.
- auto:   الافتراضي: في الجوال rail، وفي الكمبيوتر wide (CSS يقرر حسب عرض الشاشة).

كل الأزرار أزرار Streamlit عادية، والضغطة تغيّر الحالة في on_click، فتنرسم الصفحة مرة وحدة بس.
الحالة تنحفظ في الجلسة، ولمن داخل حسابه في user["nav"] عشان تبقى لو حدّث الصفحة.
الشكل كله من CSS: القائمة ثابتة يمين الشاشة، وعلامة صغيرة داخلها (sb-s-<الحالة>) تقول لـCSS وش الحالة.

الاستخدام (app.py):
    sidebar.inject()                                  # مرة في كل تشغيل
    sidebar.menu_button()                             # داخل الشريط العلوي، جنب صورتك
    sidebar.render(u, tabs, current, badges)          # قبل محتوى الصفحة
"""
import streamlit as st

from core import avatars, rewards, store, theme, ui
from core.session import commit, db, logout

KEY = "sb_nav"          # حالة القائمة في الجلسة
STATES = ("auto", "hidden", "rail", "wide")
PHONE = 900             # أقل من هالعرض: جوال (القائمة الكبيرة تطلع فوق الصفحة)

ICON = {
    "items": "grid_view", "needs": "volunteer_activism", "mine": "sync_alt", "chats": "forum",
    "mizan": "savings", "alerts": "notifications", "me": "person",
}


# ---------- الحالة ----------
def _user():
    from core.session import me
    u = me()
    return None if u.get("guest") else u


def state() -> str:
    """حالة القائمة الحالية. أول مرة في الجلسة (أو بعد الدخول لحساب): من الحساب، وإلا auto."""
    u = _user()
    uid = u["id"] if u else ""
    s = st.session_state.get(KEY)
    if s not in STATES or st.session_state.get(KEY + "_uid") != uid:
        s = (u or {}).get("nav") if (u or {}).get("nav") in STATES else (s if s in STATES else "auto")
        st.session_state[KEY] = s
        st.session_state[KEY + "_uid"] = uid
    return s


POS_KEY = "nav_pos"     # مكان القائمة: side (على الجنب) أو top (فوق مثل أول)


def position() -> str:
    """مكان القائمة: من الحساب لمن سجّل دخول، ومن الجلسة للضيف. الافتراضي على الجنب."""
    u = _user()
    p = (u or {}).get("navpos") or st.session_state.get(POS_KEY)
    return p if p in ("side", "top") else "side"


def set_position(p):
    """يغيّر مكان القائمة ويحفظه في الحساب."""
    st.session_state[POS_KEY] = p
    u = _user()
    if u is not None and u.get("navpos") != p:
        u["navpos"] = p
        try:
            commit(rerun=False)
        except Exception:
            pass


def _set(s):
    """on_click: نغيّر الحالة، ولمن داخل حسابه نحفظها في حسابه."""
    if st.session_state.get(KEY) == s:
        return
    st.session_state[KEY] = s
    u = _user()
    s = "auto" if s == "wide" else s  # في الحساب: الكبيرة تنحفظ auto، عشان الجوال ما يفتح على قائمة مغطية الصفحة
    if u is None or u.get("nav") == s:
        return
    u["nav"] = s
    try:
        commit(rerun=False)
    except store.Conflict:  # جار حفظ بنفس اللحظة: نجيب البيانات الجديدة ونحفظ الحالة مرة ثانية
        d = st.session_state.db = store.load()
        fresh = next((x for x in d["users"] if x["id"] == u["id"]), None)
        if fresh is not None:
            fresh["nav"] = s
            try:
                store.save(d)
            except store.Conflict:
                pass  # الحالة باقية في الجلسة على الأقل


def _go(page, **extra):
    """on_click لصفحة: ننتقل، ولو القائمة الكبيرة مفتوحة نرجّعها auto (في الجوال تتسكّر لشريط الأيقونات، وفي الكمبيوتر تبقى)."""
    st.session_state.update(extra)
    st.session_state.page = page
    if st.session_state.get(KEY) == "wide":
        _set("auto")


# ---------- الأزرار ----------
def _toggle_menu():
    """إظهار/إخفاء القائمة من زر الهامبرغر في الترويسة."""
    _set("auto" if state() == "hidden" else "hidden")


def menu_button():
    """زر ☰ ثابت في الترويسة لفتح القائمة الجانبية أو إخفائها."""
    st.button("اعرض القائمة", key="sb-ham", icon=":material/menu:", type="tertiary", on_click=_toggle_menu)


def _badge_css(badges):
    rules = []
    for k, n in (badges or {}).items():
        if n:
            rules.append(f'.stApp .st-key-sbnav .st-key-sbgo-{k}>.stButton>button::after{{content:"{n if n < 100 else "99+"}"}}')
    return "".join(rules)


def render(u, tabs, current, badges=None):
    """القائمة نفسها. tabs = [(key, label)]، current = الصفحة المختارة (أو None، أو login/signup للضيف في صفحة الدخول)، badges = {key: عدد}."""
    s = state()
    guest = bool(u.get("guest"))
    d = db()
    # الخلفية المعتمة خلف القائمة الكبيرة في الجوال: الضغط عليها يصغّر القائمة
    with st.container(key="sbscrim"):
        st.button("صغّر القائمة", key="sb-scrim", type="tertiary", on_click=_set, args=("rail",))
    with st.container(key="sbnav"):
        ui.md(f'<i class="sb-mark sb-s-{s}"></i><style>{_badge_css(badges)}</style>')
        with st.container(key="sb-ctl", horizontal=True):
            st.button("أخفِ القائمة", key="sb-x", icon=":material/close:", type="tertiary", on_click=_set, args=("hidden",))
            st.button("وسّع القائمة", key="sb-open", icon=":material/menu:", type="tertiary", on_click=_set, args=("wide",))
            st.button("صغّر القائمة", key="sb-fold", icon=":material/chevron_left:", type="tertiary", on_click=_set, args=("rail",))
        if guest:
            who = '<div class="sb-who"><div><b>تتصفح كضيف</b><span>سجّل الدخول لتستعير وتعرض أغراضك</span></div></div>'
        else:
            hood = store.hood_of(d, u)
            pts = rewards.points(d, u["id"])
            sub = " · ".join(x for x in (ui.hood_label(hood) if hood else "", f"{pts} نقطة") if x)
            who = (f'<div class="sb-who">{avatars.html(u, size=48, viewer=u)}'
                   f'<div><b>{ui.esc(u["name"])}</b><span>{ui.esc(sub)}</span></div></div>')
        ui.md(who)
        with st.container(key="sb-list"):
            for k, lab in tabs:
                st.button(lab, key=f"sbgo-{k}", icon=f":material/{ICON.get(k, 'circle')}:",
                          type="primary" if k == current else "tertiary", on_click=_go, args=(k,))
        with st.container(key="sb-foot"):
            with st.container(key="sb-mode", horizontal=True, vertical_alignment="center"):
                ui.md('<div class="sb-ml"><span class="material-symbols-rounded" aria-hidden="true">dark_mode</span><b>الوضع الليلي</b></div>')
                theme.toggle("thm-side")
            if guest:
                st.button("سجّل الدخول", key="sbgo-login", icon=":material/login:", type="primary" if current == "login" else "tertiary",
                          on_click=_go, args=("auth",), kwargs={"auth_tab": "login"})
                st.button("أنشئ حساباً", key="sbgo-signup", icon=":material/person_add:", type="primary" if current == "signup" else "tertiary",
                          on_click=_go, args=("auth",), kwargs={"auth_tab": "signup"})
            elif st.button("تسجيل الخروج", key="sb-out", icon=":material/logout:", type="tertiary"):
                logout()


# ---------- الشكل ----------
# الحالة تنقرا من علامة صغيرة داخل القائمة (sb-s-<الحالة>) بـ :has. auto تاخذ شكل الشريط الضيق في الجوال، والكبيرة في الكمبيوتر.
P = ".stApp .st-key-sbnav"
T = ' [class*="st-key-sb"]>.stButton>button'   # أزرار القائمة (مو مفتاح الوضع الليلي)
D = 'html[data-theme="dark"]'
WIDE_W = 292      # عرض القائمة الكبيرة
RAIL_W = 64       # عرض شريط الأيقونات
GAP = 10          # بعدها عن طرف الشاشة


def _rules(states, rules, root=P):
    """rules = [(tail, decls)] -> قاعدة CSS لكل tail، تنطبق لما تكون القائمة في وحدة من states."""
    return "\n".join(",".join(f"{root}:has(.sb-s-{s}){t}" for s in states) + f"{{{dcl}}}" for t, dcl in rules)


def _wide(states):
    return _rules(states, [
        ("", f"width:min({WIDE_W}px,calc(100vw - 28px));padding:max(14px,env(safe-area-inset-top)) 12px max(14px,env(safe-area-inset-bottom))!important"),
        (" .st-key-sb-ctl", "flex-direction:row!important;justify-content:space-between;align-items:stretch!important"),
        (' .st-key-sb-ctl [data-testid="stElementContainer"]', "flex:1 1 0!important;width:auto!important"),
        (" .st-key-sb-ctl" + T, "width:100%!important"),
        (" .st-key-sb-open", "display:none!important"),
        (" .st-key-sb-fold", "display:block!important"),
        (' [data-testid="stElementContainer"]:has(.sb-who)', "display:block!important"),
        (T, "width:100%!important"),
        (T + ' [data-testid="stMarkdownContainer"]', "opacity:1!important"),
        (' [class*="st-key-sbgo-"]>.stButton>button::after', "position:static!important;margin-inline-start:auto;box-shadow:none!important"),
        (" .st-key-sb-foot", "display:flex!important"),
        (" .st-key-sb-list" + T + ':not([data-testid="stBaseButton-primary"])', "color:#3a3452!important"),
    ])


def _shift(states, w):
    """الكمبيوتر: المحتوى يتزحزح بعرض القائمة، والمسافة الجانبية (--padx) تنحسب من العرض الباقي."""
    return _rules(states, [(' [data-testid="stMain"]',
                            f"margin-inline-start:calc({w}px + env(safe-area-inset-right));width:calc(100% - {w}px - env(safe-area-inset-right))!important;"
                            f"min-width:0!important;flex:none!important;--padx:max(calc(50vw - {w / 2}px - 590px + 4vw),max(3vw,16px))")], ".stApp")


def _css():
    phone_rail = ["rail", "auto", "wide"]  # الجوال: المحتوى مزحوح بعرض شريط الأيقونات (الكبيرة تطلع فوقه)
    pad = RAIL_W + GAP - 4                 # الشريط العلوي والواجهة يوصلون لين تحت طرف الشريط بشوي
    return f"""<style>
/* ---- الحاويات اللي ما تاخذ مكان ---- */
.stApp [data-testid="stLayoutWrapper"]:has(>.st-key-sbnav),.stApp [data-testid="stLayoutWrapper"]:has(>.st-key-sbscrim){{display:contents}}
.stApp [data-testid="stLayoutWrapper"]:has(>.st-key-sbjs),.stApp .st-key-sbjs{{display:none!important}}
{P} [data-testid="stElementContainer"]:has(.sb-mark){{display:none!important}}

/* ---- القائمة: شريط أيقونات (الشكل الأساسي) ---- */
{P}{{position:fixed!important;z-index:9995;top:0;right:0;bottom:0;height:100vh;height:100dvh;box-sizing:border-box;display:flex!important;flex-direction:column!important;
 width:{RAIL_W}px;max-width:none!important;flex:none!important;background:#fff;border-radius:0;padding:max(14px,env(safe-area-inset-top)) 9px max(14px,env(safe-area-inset-bottom))!important;
 box-shadow:0 0 0 1px var(--hair,rgba(42,19,97,.08)),0 8px 24px -14px rgba(42,19,97,.22);gap:6px!important;flex-wrap:nowrap!important;
 overflow-y:auto;overflow-x:hidden;overscroll-behavior:contain;scrollbar-width:none;
 transition:width var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),padding var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),transform var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),opacity var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1)),visibility 0s linear 0s}}
{P}::-webkit-scrollbar{{display:none}}
{P} [data-testid="stElementContainer"],{P} [data-testid="stVerticalBlock"],{P} [data-testid="stHorizontalBlock"],{P} [data-testid="stLayoutWrapper"]{{width:100%!important;max-width:none!important}}
{P}{T}{{position:relative;display:flex!important;align-items:center;justify-content:flex-start!important;gap:12px;width:46px!important;min-width:0!important;height:46px;min-height:46px!important;
 padding:0 12px!important;margin:0;border:0!important;border-radius:15px!important;background:none!important;box-shadow:none!important;color:#5e5975!important;white-space:nowrap;overflow:visible;
 transition:width var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),background-color var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1)),color var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1)),transform var(--m-press,90ms) var(--ease,cubic-bezier(.2,.8,.2,1))!important}}
{P}{T}>div,{P}{T}>div>span,{P}{T}>div>span>span{{display:contents}}
{P}{T} [data-testid="stIconMaterial"]{{font-size:22px!important;width:22px;flex:none;margin:0!important;color:inherit!important}}
{P}{T} [data-testid="stMarkdownContainer"]{{display:block;flex:1 1 auto;min-width:0;overflow:hidden;opacity:0;transition:opacity var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1));text-align:start}}
{P}{T} p{{font-size:15px!important;font-weight:500!important;text-decoration:none!important;color:inherit!important;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin:0!important}}
@media (hover:hover){{{P}{T}:hover{{background:#f3f0fb!important;color:#4f29b7!important}}}}
{P}{T}:active{{transform:scale(.98)}}
{P}{T}:focus-visible{{outline:2.5px solid #6b47d6!important;outline-offset:1px!important}}
/* الصفحة المختارة */
html {P}{T}[data-testid="stBaseButton-primary"]{{background:#efeafc!important;color:#4f29b7!important;box-shadow:none!important}}
html {P}{T}[data-testid="stBaseButton-primary"] p{{font-weight:700!important}}
/* رقم غير المقروء (الرقم نفسه ينكتب مع كل تشغيل في _badge_css) */
{P} [class*="st-key-sbgo-"]>.stButton>button::after{{content:none;position:absolute;top:-4px;inset-inline-end:-6px;min-width:20px;height:20px;padding:0 5px;border-radius:10px;background:#c4303d;color:#fff;
 font:600 12px/20px var(--sans);text-align:center;box-shadow:0 0 0 2px #fff;flex:none;animation:none;transform:none}}
/* أزرار التحكم: X و ☰ */
{P} .st-key-sb-ctl{{flex-direction:column!important;gap:6px!important;align-items:center!important;padding-bottom:8px;border-bottom:1px solid #eee9f8;flex-wrap:nowrap!important}}
{P} .st-key-sb-ctl [data-testid="stElementContainer"]{{width:auto!important;flex:none!important}}
{P} .st-key-sb-ctl{T}{{width:44px!important;height:44px;min-height:44px!important;justify-content:center!important;padding:0!important;border-radius:var(--r-s,14px)!important;background:transparent!important;color:#5e5975!important;box-shadow:inset 0 0 0 1px #e6e1f4!important}}
@media (hover:hover){{{P} .st-key-sb-ctl{T}:hover{{background:#f3f0fb!important;color:#4f29b7!important}}}}
{P} .st-key-sb-ctl{T} [data-testid="stIconMaterial"]{{font-size:19px!important}}
{P} .st-key-sb-ctl{T} [data-testid="stMarkdownContainer"]{{position:absolute!important;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}}
{P} .st-key-sb-fold{{display:none!important}}
/* اسمك وصورتك، والأسفل: تظهر في القائمة الكبيرة بس */
{P} [data-testid="stElementContainer"]:has(.sb-who){{display:none!important}}
{P} .sb-who{{display:flex;align-items:center;gap:12px;padding:4px 4px 8px;animation:sb-in var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)) both}}
{P} .sb-who>div{{min-width:0}}
{P} .sb-who b{{display:block;font-size:16px;color:#1f1a33;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
{P} .sb-who span{{display:block;font-size:13px;color:#5e5975;line-height:1.5}}
{P} .st-key-sb-list{{gap:5px!important}}
{P} .st-key-sb-foot{{display:none!important;margin-top:auto;border-top:1px solid #eee9f8;padding-top:6px;gap:2px!important;animation:sb-in var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)) both}}
{P} .st-key-sb-foot{T}{{color:#5e5975!important}}
{P} .st-key-sb-mode{{gap:6px!important;padding-block:2px;padding-inline:12px 2px;min-height:46px;flex-wrap:nowrap!important;align-items:center!important}}
{P} .st-key-sb-mode [data-testid="stElementContainer"]{{width:auto!important;flex:none!important}}
{P} .st-key-sb-mode [data-testid="stElementContainer"]:has(.sb-ml){{flex:1 1 auto!important;min-width:0}}
{P} .sb-ml{{display:flex;align-items:center;gap:12px;color:#5e5975;white-space:nowrap}}
{P} .sb-ml .material-symbols-rounded{{font-family:"Material Symbols Rounded";font-size:22px;line-height:1;width:22px;font-weight:400;font-feature-settings:"liga"}}
{P} .sb-ml b{{font-size:15px;font-weight:500;color:inherit}}
@keyframes sb-in{{from{{opacity:0}}to{{opacity:1}}}}
/* مفتاح الوضع الليلي مكرر في الشريط العلوي لما القائمة الكبيرة ظاهرة (كمبيوتر): نخبي اللي فوق، واللي بالقائمة يكفي */
@media (min-width:{PHONE + 1}px){{.stApp:has(.st-key-sbnav :is(.sb-s-auto,.sb-s-wide)) .st-key-topbar .st-key-thm-top{{display:none!important}}}}

/* ---- القائمة الكبيرة ---- */
{_wide(["wide"])}
@media (min-width:{PHONE + 1}px){{
{_wide(["auto"])}
}}

/* ---- مخفية ---- */
{P}:has(.sb-s-hidden){{transform:translateX(calc(100% + 30px));opacity:0;visibility:hidden;pointer-events:none;
 transition:width var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),transform var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),opacity var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1)),visibility 0s linear var(--m-panel,220ms)}}
/* زر ☰ في الشريط العلوي: يبان بس لما تكون القائمة مخفية */
.stApp .st-key-sb-ham{{display:none!important;width:auto!important;flex:none!important}}
.stApp [class*="st-key-topend"],.stApp .st-key-topbar>:has(>[class*="st-key-topend"]){{width:auto!important;flex:none!important;gap:8px!important;flex-wrap:nowrap!important}}
.stApp [class*="st-key-topend"]>[data-testid="stElementContainer"],.stApp [class*="st-key-topend"]>[data-testid="stLayoutWrapper"]{{width:auto!important;flex:none!important}}
.stApp:not(:has(.sb-s-hidden)) .st-key-topbar>:has(>.st-key-topend-g){{display:none!important}}
.stApp:has(.sb-s-hidden) .st-key-sb-ham{{display:block!important}}
.stApp .st-key-sb-ham>.stButton>button{{width:44px!important;height:44px;min-height:44px!important;padding:0!important;border-radius:var(--r-s,14px)!important;display:grid;place-items:center;
 background:rgba(255,255,255,.12)!important;border:1px solid rgba(255,255,255,.2)!important;color:#fff!important;animation:sb-in var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1)) both}}
.stApp .st-key-sb-ham>.stButton>button>div,.stApp .st-key-sb-ham>.stButton>button>div>span,.stApp .st-key-sb-ham>.stButton>button>div>span>span{{display:contents}}
.stApp .st-key-sb-ham>.stButton>button [data-testid="stIconMaterial"]{{margin:0!important;font-size:22px!important;color:#fff!important}}
.stApp .st-key-sb-ham>.stButton>button [data-testid="stMarkdownContainer"]{{position:absolute!important;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}}
@media (hover:hover){{.stApp .st-key-sb-ham>.stButton>button:hover{{background:rgba(255,255,255,.2)!important}}}}

/* ---- الخلفية المعتمة (الجوال، والقائمة الكبيرة مفتوحة) ---- */
.stApp .st-key-sbscrim{{position:fixed!important;inset:0;z-index:9990;width:auto!important;max-width:none!important;opacity:0;visibility:hidden;pointer-events:none;
 transition:opacity var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),visibility 0s linear var(--m-panel,220ms)}}
.stApp .st-key-sbscrim [data-testid="stElementContainer"],.stApp .st-key-sbscrim .stButton{{width:100%!important;height:100%}}
.stApp .st-key-sbscrim>[data-testid="stElementContainer"]>.stButton>button{{width:100%!important;height:100%!important;min-height:0!important;border:0!important;border-radius:0!important;padding:0!important;
 background:rgba(21,12,48,.45)!important;cursor:default;transform:none!important;box-shadow:none!important}}
.stApp .st-key-sbscrim .stButton button *{{opacity:0}}
.stApp .st-key-sbscrim .stButton button::before{{content:none!important}}
@media (max-width:{PHONE}px){{
.stApp:has(.sb-s-wide) .st-key-sbscrim{{opacity:1;visibility:visible;pointer-events:auto;transition:opacity var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),visibility 0s}}
}}

/* ---- المحتوى ما ينغطى ---- */
.stApp [data-testid="stMain"]{{transition:margin var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),width var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1))}}
@media (min-width:{PHONE + 1}px){{
{_shift(["wide", "auto"], WIDE_W + GAP + 14)}
{_shift(["rail"], RAIL_W + GAP + 10)}
}}
@media (max-width:{PHONE}px){{
{_rules(phone_rail, [
    (' [data-testid="stMainBlockContainer"]', f"padding-inline-start:calc(var(--padx) + {pad}px + env(safe-area-inset-right))!important"),
], ".stApp")}
}}

/* ---- الوضع الليلي ---- */
{D} {P}{{background:#1d1a2b;box-shadow:0 0 0 1px rgba(255,255,255,.08),0 12px 28px -16px rgba(0,0,0,.7)}}
{D} {P} .st-key-sb-ctl,{D} {P} .st-key-sb-foot{{border-color:rgba(255,255,255,.08)}}
{D} {P}{T}{{color:#c9c3e6!important}}
@media (hover:hover){{{D} {P}{T}:hover{{background:rgba(255,255,255,.07)!important;color:#fff!important}}}}
{D} {P} .st-key-sb-ctl{T}{{background:transparent!important;color:#c9c3e6!important;box-shadow:inset 0 0 0 1px rgba(255,255,255,.12)!important}}
@media (hover:hover){{{D} {P} .st-key-sb-ctl{T}:hover{{background:rgba(255,255,255,.07)!important;color:#fff!important}}}}
{D} {P}{T}[data-testid="stBaseButton-primary"]{{background:rgba(155,130,255,.22)!important;color:#fff!important;box-shadow:inset 0 0 0 1px rgba(155,130,255,.35)!important}}
{D} {P} [class*="st-key-sbgo-"]>.stButton>button::after{{box-shadow:0 0 0 2px #191331}}
{D} {P} .sb-who b{{color:#ece9f8}}
{D} {P} .sb-who span,{D} {P} .sb-ml,{D} {P} .st-key-sb-foot{T}{{color:#c9c3e6!important}}
{_rules(["wide"], [(" .st-key-sb-list" + T + ":not([data-testid=\"stBaseButton-primary\"])", "color:#d8d3ef!important")], D + " " + P)}
@media (min-width:{PHONE + 1}px){{
{_rules(["auto"], [(" .st-key-sb-list" + T + ":not([data-testid=\"stBaseButton-primary\"])", "color:#d8d3ef!important")], D + " " + P)}
}}
{D} .stApp .st-key-sbscrim>[data-testid="stElementContainer"]>.stButton>button{{background:rgba(5,3,14,.62)!important}}

/* القائمة تلامس حافتي الشاشة، ويظل الوضع الليلي وتسجيل الخروج في أسفلها */
{P} .st-key-sb-foot{{margin-top:auto!important}}
.stApp .st-key-sb-ham{{display:block!important;width:auto!important;flex:none!important}}
.stApp .st-key-sb-ham>.stButton>button{{width:42px!important;height:42px;min-height:42px!important;padding:0!important;border-radius:10px!important;background:#fff!important;border:1.5px solid #6b47b5!important;color:#5b32a5!important;box-shadow:none!important;display:grid;place-items:center}}
.stApp .st-key-sb-ham>.stButton>button [data-testid="stIconMaterial"]{{font-size:21px!important;color:inherit!important}}
@media (hover:hover){{.stApp .st-key-sb-ham>.stButton>button:hover{{background:#f4effb!important}}}}
{D} .stApp .st-key-sb-ham>.stButton>button{{background:#201b2e!important;border-color:#8b6be0!important;color:#c5a5ff!important}}
@media (hover:hover){{{D} .stApp .st-key-sb-ham>.stButton>button:hover{{background:#2b2340!important}}}}

/* ---- بدون حركة لمن طلب ---- */
@media (prefers-reduced-motion:reduce){{
{P},{P} *,.stApp [data-testid="stMain"],.stApp .st-key-sbscrim,.stApp .st-key-sb-ham button{{transition-property:opacity,color,background-color,visibility!important;transition-duration:var(--m-out,120ms)!important;animation:none!important}}
{P}:has(.sb-s-hidden){{transform:none}}
{P}{T}:active{{transform:none}}
}}
</style>"""

# مكان القائمة من فوق: تحت الشريط العلوي، ولما تنزل في الصفحة وتختفي الشريط تطلع القائمة لفوق.
# ملاحظة: st.html يشيل السكربت لو فيه علامة «أصغر من»، فالمقارنات كلها بـ«أكبر من».
JS = """
(function () {
  if (window.__istSb) return; window.__istSb = 1;
  var h = document.documentElement, q = 0;
  function upd() {
    q = 0;
    var t = document.querySelector('.st-key-topbar'), y = 12;
    if (t) { var b = t.getBoundingClientRect().bottom + 12; if (b > y) y = b; }
    h.style.setProperty('--sb-top', Math.round(y) + 'px');
  }
  function req() { if (!q) { q = 1; requestAnimationFrame(upd); } }
  /* زر Esc يصغّر القائمة الكبيرة لو كانت فوق الصفحة */
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    var s = document.querySelector('.st-key-sbscrim');
    if (s && getComputedStyle(s).pointerEvents === 'auto') { var b = s.querySelector('button'); if (b) b.click(); }
  });
})();
"""

CSS = _css()


def inject():
    """CSS القائمة وسكربت مكانها. ينادى مرة في كل تشغيل (بعد ui.inject و theme.inject)."""
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="sbjs"):
        st.html(f"<script>{JS}</script>", unsafe_allow_javascript=True)
