"""الوضع الليلي: ألوان بنفسجية غامقة للموقع كله، ومفتاح شمس وقمر يبدّل بينه وبين الوضع النهاري.

- is_dark(): هل الوضع الليلي شغال؟ اللي داخل حسابه ينحفظ اختياره في حسابه (user["theme"])،
  والضيف ينحفظ اختياره في الجلسة وفي الرابط (?theme=dark) عشان يبقى لو حدّث الصفحة. الافتراضي: نهاري.
- toggle(key): المفتاح نفسه (زر صغير بأيقونة). الضغطة تبدّل الوضع في on_click، فتنرسم الصفحة مرة وحدة بس.
- inject(): سكربت صغير يحط data-theme="dark" وكلاس ist-dark على <html> (أو يشيلهم في النهاري)،
  وكل ألوان الوضع الليلي في <style> واحد. كل القواعد تبدأ بـ html[data-theme="dark"]، فالنهاري ما يتأثر.
"""
import base64
from pathlib import Path
import streamlit as st

from core import store, ui
from core.session import commit, db, me

KEY = "ist_theme"  # اختيار الوضع في الجلسة (للضيف، ولحساب ما حفظ اختيار لين الحين)
QP = "theme"       # اسم الاختيار في الرابط للضيف
D = 'html[data-theme="dark"]'


# ---------- وش الوضع الحين ----------
def _user():
    u = me()
    return None if u.get("guest") else u


def mode() -> str:
    """«dark» أو «light»."""
    u = _user()
    if u and u.get("theme") in ("dark", "light"):
        return u["theme"]
    m = st.session_state.get(KEY)
    if m in ("dark", "light"):
        return m
    return "dark" if st.query_params.get(QP) == "dark" else "light"


def is_dark() -> bool:
    return mode() == "dark"


def _sync_url(m):
    """الضيف: الرابط فيه ?theme=dark بس لما يكون الوضع ليلي، عشان الروابط العادية تبقى نظيفة."""
    if m == "dark":
        if st.query_params.get(QP) != "dark":
            st.query_params[QP] = "dark"
    elif QP in st.query_params:
        del st.query_params[QP]


def _keep(m):
    """نخلي الجلسة (والرابط للضيف) على نفس الوضع، فلو طلع من حسابه أو حدّث الصفحة يبقى نفسه."""
    st.session_state[KEY] = m
    if _user() is None:
        _sync_url(m)


# ---------- المفتاح ----------
def _flip():
    """on_click: نبدّل الوضع قبل ما تنرسم الصفحة، فما نحتاج إعادة تشغيل ثانية."""
    new = "light" if is_dark() else "dark"
    st.session_state[KEY] = new
    u = _user()
    if u is None:
        _sync_url(new)
        return
    u["theme"] = new
    try:
        commit(rerun=False)
    except store.Conflict:  # جار حفظ بنفس اللحظة: نجيب البيانات الجديدة ونحفظ الاختيار مرة ثانية
        d = st.session_state.db = store.load()
        fresh = next((x for x in d["users"] if x["id"] == u["id"]), None)
        if fresh is not None:
            fresh["theme"] = new
            try:
                store.save(d)
            except store.Conflict:
                pass  # الاختيار باقي في الجلسة على الأقل


def toggle(key="thm-top", label=None):
    """مفتاح الشمس والقمر. key لازم يبدأ بـ thm- (الشكل في CSS يعتمد عليه).
    label: لو حطيته، يطلع المفتاح في صف فيه الكلام (مثل صف في الإعدادات). بدونه يطلع المفتاح بروحه (مثل الشريط العلوي).
    مثال: theme.toggle("thm-top")  أو  theme.toggle("thm-me", "الوضع الليلي")"""
    if not key.startswith("thm-"):
        key = "thm-" + key
    dark = is_dark()
    tip = "عُد إلى الوضع النهاري" if dark else "فعّل الوضع الليلي"
    icon = ":material/dark_mode:" if dark else ":material/light_mode:"
    if not label:
        st.button(tip, key=key, type="tertiary", icon=icon, on_click=_flip)
        return
    with st.container(key=f"thmrow-{key[4:]}", horizontal=True, vertical_alignment="center"):
        ui.md(f'<div class="thm-lab"><b>{ui.esc(label)}</b><span>{"مفعّل: ألوان داكنة مريحة للعين ليلاً" if dark else "ألوان داكنة مريحة للعين ليلاً"}</span></div>')
        st.space("stretch")
        st.button(tip, key=key, type="tertiary", icon=icon, on_click=_flip)


# ---------- السكربت ----------
# يشتغل مع كل تشغيل يتغير فيه الوضع. أول تحميل للصفحة: يحط الوضع على طول بدون حركة.
# بعد ضغطة على المفتاح: الصفحة تتلاشى للوضع الجديد لحظة الضغط (View Transitions)، وإذا المتصفح ما يدعمها: الألوان تتغير بنعومة.
# ملاحظة: st.html يحذف السكربت لو فيه علامة «أصغر من»، فالمقارنات كلها مكتوبة بـ «أكبر من».
JS = """
(function () {
  var want = "__WANT__";
  var h = document.documentElement;
  var LS = "ist-theme";
  if (want === "auto") {
    try { want = localStorage.getItem(LS) === "dark" ? "dark" : "light"; } catch (e) { want = "light"; }
  }
  function apply(m) {
    if (m === "dark") { h.setAttribute("data-theme", "dark"); h.classList.add("ist-dark"); }
    else { h.removeAttribute("data-theme"); h.classList.remove("ist-dark"); }
    var mt = document.querySelector('meta[name="theme-color"]');
    if (!mt) { mt = document.createElement("meta"); mt.name = "theme-color"; document.head.appendChild(mt); }
    mt.content = m === "dark" ? "#15131e" : "#f3f3f3";
  }
  /* التبديل يصير في المتصفح لحظة الضغط، بدون انتظار السيرفر، فالحركة تطلع كل مرة.
     السيرفر يحفظ الاختيار بالخلفية، ولما يرجع يلقى الوضع جاهز وما يسوي شي. */
  window.__istSwitch = function (to) {
    var calm = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
    try { localStorage.setItem(LS, to); } catch (e) {}
    if (window.__istVT) { try { window.__istVT.skipTransition(); } catch (e) {} window.__istVT = null; }
    function done() { h.classList.remove("ist-vt", "ist-tr", "ist-to-dark", "ist-to-light"); }
    done();
    if (calm) { apply(to); return; }
    h.classList.add(to === "dark" ? "ist-to-dark" : "ist-to-light");
    if (document.startViewTransition && document.visibilityState === "visible") {
      h.classList.add("ist-vt");
      var vt = window.__istVT = document.startViewTransition(function () { apply(to); });
      vt.finished.then(done, done);
      vt.ready.catch(function () { apply(to); done(); });
      return;
    }
    h.classList.add("ist-tr");
    apply(to);
    setTimeout(done, 750);
  };
  if (!window.__istThm) {
    window.__istThm = 1;
    document.addEventListener("click", function (e) {
      var b = e.target && e.target.closest && e.target.closest('[class*="st-key-thm-"] button');
      if (!b || b.disabled) return;
      var to = h.getAttribute("data-theme") === "dark" ? "light" : "dark";
      window.__istPending = { to: to, t: Date.now() };
      window.__istSwitch(to);
    }, true);
  }
  /* رجوع السيرفر: إذا الوضع نفسه اللي غيرناه بالضغطة، ما نسوي شي */
  var cur = h.getAttribute("data-theme") === "dark" ? "dark" : "light";
  var pend = window.__istPending;
  if (pend && Date.now() - pend.t > 15000) { pend = window.__istPending = null; }
  if (pend && pend.to === cur && want !== cur) { return; }
  window.__istPending = null;
  try { localStorage.setItem(LS, want); } catch (e) {}
  if (cur !== want) { apply(want); }
})();
"""


# ---------- الألوان ----------
def _mix(a, b, t):
    """يخلط لونين: t = نسبة اللون الثاني."""
    a, b = a.lstrip("#"), b.lstrip("#")
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


def _tones_dark():
    """ألوان الأنواع في الليلي: خلفية غامقة من لون النوع، والرسمة أفتح عشان تبان."""
    has = ':is(.pic,.rqpic,.bigpic,.card-in,.empty,[class*="st-key-card-"],[class*="st-key-bc-"]):has(.ct-{k})'
    out = []
    for k, (_, fg) in ui.TONES.items():
        bg, ct = _mix("#1c1542", fg, .24), _mix(fg, "#ffffff", .58)
        out.append(f"{D} {has.format(k=k)}{{--cb:{bg};--ct:{ct}}}")
        b = f"{D} .stApp .st-key-chipcat-{k} .stButton button"
        out.append(f"@media (hover:hover){{{b}:hover{{background:{bg}!important;border-color:{ct}!important;color:{ct}!important}}}}"
                   f"{b}:active{{background:{bg}!important;border-color:{ct}!important;color:{ct}!important}}"
                   f'{b}[data-testid="stBaseButton-primary"]{{background:{bg}!important;border-color:{ct}!important;color:{ct}!important}}')
    return "\n".join(out)


# السكربتات (st.html بدون شي يبان) ما تاخذ مكان ولا تزيد مسافة بين العناصر
HIDE = """
[data-testid="stElementContainer"]:has(>[data-testid="stHtml"]>script:only-child),[data-testid="stElementContainer"]:has(>[data-testid="stHtml"]>script+script:last-child){display:none!important}
"""

# مفتاح الشمس والقمر (في الوضعين): مسار صغير، والدائرة فيها أيقونة الوضع الحالي وتنزلق للجهة الثانية
SWITCH = """
.stApp [class*="st-key-thm-"]{width:auto!important;flex:none!important}
.stApp [class*="st-key-thm-"] .stButton button{direction:ltr;position:relative;width:64px!important;min-width:64px;height:34px!important;min-height:34px!important;padding:3px!important;
  border-radius:999px!important;justify-content:flex-start!important;gap:0!important;text-decoration:none!important;overflow:hidden;
  background:#eceaf5!important;border:1px solid rgba(42,19,97,.12)!important;box-shadow:inset 0 1px 3px rgba(31,16,77,.14)!important;color:var(--v6)!important;
  transition:background-color var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),border-color var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),box-shadow var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1))!important}
.stApp [class*="st-key-thm-"] .stButton button>div{display:contents}
.stApp [class*="st-key-thm-"] .stButton button [data-testid="stMarkdownContainer"]{position:absolute!important;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.stApp [class*="st-key-thm-"] .stButton button [data-testid="stIconMaterial"]{position:relative;z-index:1;width:26px;height:26px;margin:0!important;border-radius:50%;display:grid;place-items:center;
  font-size:17px!important;line-height:1;background:#fff;color:#4f29b7;box-shadow:0 1px 2px rgba(31,16,77,.2),0 4px 10px -4px rgba(42,19,97,.3);
  transform:translateX(0);transition:transform var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),background-color var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),color var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)),box-shadow var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1))}
.stApp [class*="st-key-thm-"] .stButton button::after{content:"dark_mode";position:absolute;right:9px;top:50%;transform:translateY(-50%);
  font-family:"Material Symbols Rounded";font-size:15px;line-height:1;color:rgba(79,41,183,.5);pointer-events:none;transition:opacity var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1))}
.stApp [class*="st-key-thm-"] .stButton button::before,.stApp [class*="st-key-thm-"] .stButton button:active::before{content:none!important;animation:none!important}
.stApp [class*="st-key-thm-"] .stButton button:focus-visible{outline:2.5px solid var(--v4)!important;outline-offset:2px!important}
/* على الشريط البنفسجي فوق */
.st-key-topbar [class*="st-key-thm-"] .stButton button{background:rgba(255,255,255,.1)!important;border-color:rgba(255,255,255,.24)!important;box-shadow:inset 0 1px 2px rgba(10,3,36,.35)!important}
.st-key-topbar [class*="st-key-thm-"] .stButton button::after{color:rgba(226,220,250,.6)}
@media (max-width:640px){.stApp [class*="st-key-thm-"] .stButton button{height:44px!important;min-height:44px!important}}
/* مفاتيح st.toggle: الصفحة RTL فالدائرة كانت تطلع برا المفتاح لما يتفعّل، نثبت اتجاهه */
.stApp [data-testid="stCheckbox"] label:has(input[role="switch"])>div:not([data-testid]){direction:ltr!important;flex:none}
.stApp [data-testid="stCheckbox"] label:has(input[role="switch"])>div:not([data-testid])>div{transition:transform var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1))}
/* صف المفتاح في الإعدادات */
[class*="st-key-thmrow-"]{gap:12px!important;padding:10px 14px;border-radius:var(--r-s,14px);background:var(--l50);box-shadow:0 0 0 1px var(--hair)}
.thm-lab b{display:block;color:var(--ink);font-size:15px}.thm-lab span{display:block;font-size:13px;color:var(--mut);line-height:1.5}
"""

# الوضع الليلي نفسه
DARK = """
/* ---- الألوان الأساسية ---- */
%D{color-scheme:dark;
  --page:#15131e;--surf:#1d1a2b;--surf2:#252136;--surf3:#302b43;--well:#191622;--acc:#b69bff;--acc2:#d3c4ff;
  --ink:#ece9f8;--body:#d6d1ea;--mut:#a9a3c7;--faint:#9a94b9;
  --line:rgba(255,255,255,.1);--hair:rgba(255,255,255,.08);--hair2:rgba(255,255,255,.14);
  --v6:#7c5cf0;--v4:#9b82ff;--l50:#2a2152;--l200:#4b3d8f;--tint:#2a2347;
  --t05:#10302e;--t7:#6fe9dc;--t9:#a6f0e7;
  --r1:#3a1a24;--r2:#7a2e38;--r7:#ff8a80;--r9:#ffc9c4;--o1:#3a2418;--o7:#ffb37a;
  --sh:0 0 0 1px rgba(255,255,255,.07),inset 0 1px 0 rgba(255,255,255,.04),0 12px 28px -16px rgba(0,0,0,.7);
  --sh-2:0 0 0 1px rgba(255,255,255,.14),inset 0 1px 0 rgba(255,255,255,.05),0 18px 36px -16px rgba(0,0,0,.75);
  --sh-3:0 0 0 1px rgba(255,255,255,.14),inset 0 1px 0 rgba(255,255,255,.05),0 28px 56px -18px rgba(0,0,0,.8);
  --hero:radial-gradient(70% 90% at 100% 0%,rgba(185,151,255,.2),transparent 60%),radial-gradient(60% 90% at 0% 100%,rgba(122,86,232,.62),transparent 65%),linear-gradient(135deg,#5920ac 0%,#6c2cc5 42%,#4d1b91 100%)}
%D body,%D .stApp{color:var(--body)}
%D .stApp a{color:var(--acc)}
%D .stApp ::selection{background:rgba(87,227,216,.3);color:#fff}
%D .stApp hr{background:linear-gradient(90deg,transparent,var(--hair2) 15%,var(--hair2) 85%,transparent)}
/* تغيّر الألوان بنعومة (للمتصفحات اللي ما تدعم الدائرة) */
html.ist-tr,html.ist-tr *,html.ist-tr *::before,html.ist-tr *::after{transition:background-color .65s ease,background .65s ease,color .65s ease,border-color .65s ease,fill .65s ease,box-shadow .65s ease!important}
html.ist-vt::view-transition-old(root),html.ist-vt::view-transition-new(root){mix-blend-mode:normal}
html.ist-vt::view-transition-group(root){animation-duration:.65s}
html.ist-vt::view-transition-old(root){animation:ist-vt-out .65s var(--ease,cubic-bezier(.2,.8,.2,1)) both}
html.ist-vt::view-transition-new(root){animation:ist-vt-in .65s var(--ease,cubic-bezier(.2,.8,.2,1)) both}
@keyframes ist-vt-out{from{opacity:1}to{opacity:0}}
@keyframes ist-vt-in{from{opacity:0}to{opacity:1}}

/* ---- الشريط العلوي والتبويبات ---- */
%D .st-key-topbar{background:#171521!important;border-bottom:1px solid rgba(255,255,255,.08)!important;box-shadow:none!important}
%D .st-key-topbar .mark{color:#c1a2ff!important}
%D .st-key-topbar .hood{background:#211d30!important;border-color:rgba(182,155,255,.22)!important;color:#e0d9ef!important}
%D .st-key-topbar .hood .location-icon{stroke:#b69bff!important}
%D .stApp .st-key-lang-toggle .stButton button{background:#1b1728!important;border-color:#9b7be0!important;color:#cbb4ff!important}
%D .stApp .st-key-hero{background:linear-gradient(120deg,#45177f 0%,#6824b5 58%,#4b1a8f 100%)!important}
%D .stApp .st-key-hero::before{background:radial-gradient(ellipse at 14% 100%,rgba(197,159,255,.28),transparent 48%),radial-gradient(ellipse at 82% 10%,rgba(255,255,255,.11),transparent 42%)!important}
%D .stApp .st-key-hero::after{background-image:radial-gradient(ellipse at 50% 125%,transparent 34%,rgba(255,255,255,.08) 35%,transparent 62%),linear-gradient(120deg,transparent 45%,rgba(255,255,255,.12) 46%,transparent 70%)!important}
%D .stApp .st-key-hero h1{color:#fff!important}
%D .stApp .st-key-hero .sub,%D .stApp .st-key-hero .sub p{color:#e6daf7!important}
%D .stApp .st-key-hero .glass{background:rgba(28,22,43,.7)!important;border-color:rgba(255,255,255,.16)!important;color:#f4efff!important}
%D .stApp .st-key-hero .glass .lbl,%D .stApp .st-key-hero .gstats span:not(.num){color:#e1d8ef!important}
%D .stApp .st-key-hero .gstats b{color:#fff!important}
%D .stApp .st-key-hero .gstats>div{border-inline-start-color:rgba(255,255,255,.18)!important}
%D .stApp .st-key-hero-add .stButton button[data-testid="stBaseButton-primary"]{background:linear-gradient(110deg,#a755ee,#7134c5)!important;border-color:#a568e4!important;color:#fff!important}
%D .stApp .st-key-hero-request .stButton button{background:rgba(20,14,31,.18)!important;border-color:rgba(218,194,255,.64)!important;color:#f1e8ff!important}
%D .st-key-navbar{background:rgba(15,11,30,.86)!important;border-bottom:1px solid var(--hair)!important;box-shadow:0 12px 26px -20px rgba(0,0,0,.9)}
@media (max-width:640px){%D .st-key-navbar{background:#120d25!important}}
%D .stApp .st-key-navbar .stButton button{color:var(--mut)!important;background:none!important}
%D .stApp .st-key-navbar [class*="st-key-navon"] .stButton button{color:var(--acc2)!important}
%D .stApp .st-key-navbar .stButton button::after{background:var(--v4)}
%D .stApp .st-key-navbar .stButton button:active{background:var(--l50)!important;color:var(--acc2)!important}
%D .rv-scrolled .st-key-navbar{box-shadow:0 14px 30px -18px rgba(0,0,0,.95)!important}

/* ---- الواجهة البنفسجية والزجاج ---- */
%D .station,%D .st-key-hero{box-shadow:0 20px 40px -28px rgba(0,0,0,.6),inset 0 -1px 0 rgba(255,255,255,.06)}
%D .glass{box-shadow:inset 0 0 0 1px rgba(255,255,255,.14)}
%D .avatar{color:#1f1a33}
%D .maphint{background:#2a2152;color:#fff;box-shadow:0 0 0 1px var(--hair2)}

/* ---- الأزرار ---- */
%D .stButton button,%D .stFormSubmitButton button,%D .stLinkButton a,%D [data-testid="stPopover"] button{background:var(--surf2)!important;color:var(--acc2)!important;border-color:var(--hair2)!important}
%D .stApp .stButton [data-testid="stBaseButton-secondary"],%D .stApp .stLinkButton a,%D .stApp .stFormSubmitButton [data-testid="stBaseButton-secondaryFormSubmit"],%D .stApp [data-testid="stPopover"] [data-testid="stBaseButton-secondary"]{background:var(--surf2)!important;border:1px solid var(--hair2)!important;color:var(--acc2)!important;box-shadow:none!important}
@media (hover:hover){%D .stApp .stButton [data-testid="stBaseButton-secondary"]:hover,%D .stApp .stLinkButton a:hover{background:var(--surf3)!important;border-color:rgba(155,130,255,.45)!important;box-shadow:none!important}}
%D .stApp .stButton [data-testid="stBaseButton-secondary"]:active,%D .stApp .stLinkButton a:active{background:var(--l50)!important;border-color:var(--l200)!important}
%D .stApp .stButton [data-testid="stBaseButton-primary"],%D .stApp [data-testid="stBaseButton-primaryFormSubmit"]{background:#6a48e0!important;border:1px solid #6a48e0!important;color:#fff!important;box-shadow:0 1px 2px rgba(0,0,0,.35)!important}
@media (hover:hover){%D .stApp .stButton [data-testid="stBaseButton-primary"]:hover,%D .stApp [data-testid="stBaseButton-primaryFormSubmit"]:hover{background:#7655ec!important;border-color:#7655ec!important}}
%D .stApp .stButton [data-testid="stBaseButton-tertiary"],%D .stApp [data-testid="stPopover"] [data-testid="stBaseButton-tertiary"]{color:var(--acc)!important;background:none!important;box-shadow:none!important}
%D .stApp .st-key-lang-toggle .stButton button[data-testid="stBaseButton-secondary"]{background:#1b1728!important;border:1.5px solid #9b7be0!important;color:#cbb4ff!important}
%D .stApp .st-key-hero-request .stButton button[data-testid="stBaseButton-secondary"]{background:rgba(20,14,31,.18)!important;border:1.5px solid rgba(218,194,255,.64)!important;color:#f1e8ff!important}
%D .stApp .st-key-segbrowse .stButton button[data-testid="stBaseButton-secondary"]{background:#211d30!important;border:1.5px solid rgba(255,255,255,.13)!important;color:#d6d1ea!important}
%D .stApp .st-key-segbrowse .stButton button[data-testid="stBaseButton-primary"]{background:#332653!important;border:1.5px solid #9970e0!important;color:#e6d6ff!important}
%D .stApp [class*="st-key-teal"] .stButton button{background:#57e3d8!important;border:1px solid #46d4c9!important;color:#1f1a33!important;box-shadow:0 1px 2px rgba(0,0,0,.35)!important}
%D .stApp [class*="st-key-ghost"] .stButton button{color:#fff!important}
%D .stApp [class*="st-key-ghost"] .stButton button:not([data-testid="stBaseButton-tertiary"]){background:rgba(255,255,255,.07)!important;border:1px solid rgba(255,255,255,.3)!important}
%D .stApp [class*="st-key-danger"] .stButton button{background:var(--r1)!important;border-color:var(--r2)!important;color:var(--r7)!important}
%D .stApp [class*="st-key-back"] .stButton button{background:none!important;color:var(--acc)!important;border:0!important}
%D .stApp [class*="st-key-rate-"] .stButton button{color:var(--ink)!important}
%D #rv-top{background:var(--surf2);color:var(--acc);box-shadow:0 0 0 1px var(--hair2),var(--sh)}

/* ---- الحقول ---- */
%D .stApp [data-testid="stWidgetLabel"] p,%D .stApp label p{color:var(--ink)!important}
%D [data-testid="stTextInputRootElement"],%D [data-testid="stTextAreaRootElement"],%D [data-testid="stNumberInputContainer"],%D [data-testid="stDateInputField"],%D [data-testid="stSelectbox"] [role="group"],%D [data-baseweb="select"]>div,%D [data-testid="stMultiSelect"] [data-baseweb="select"]>div{background:var(--well)!important;border-color:var(--hair2)!important;box-shadow:none!important;color:var(--ink)}
%D [data-baseweb="input"],%D [data-baseweb="base-input"],%D [data-baseweb="textarea"],%D [data-baseweb="select"] [data-baseweb="input"],%D .stApp input,%D .stApp textarea{background-color:transparent!important;color:var(--ink)!important;-webkit-text-fill-color:var(--ink);caret-color:var(--t4)}
%D .stApp input::placeholder,%D .stApp textarea::placeholder{color:#8b85ad!important;-webkit-text-fill-color:#8b85ad;opacity:1}
%D .stApp input:-webkit-autofill,%D .stApp textarea:-webkit-autofill{-webkit-box-shadow:0 0 0 100px var(--well) inset!important;-webkit-text-fill-color:var(--ink)!important}
%D [data-testid="stTextInputRootElement"]:focus-within,%D [data-testid="stTextAreaRootElement"]:focus-within,%D [data-testid="stNumberInputContainer"]:focus-within,%D [data-testid="stSelectbox"] [role="group"]:focus-within,%D [data-baseweb="select"]>div:focus-within{border-color:var(--v4)!important;box-shadow:0 0 0 3px rgba(155,130,255,.38)!important}
%D [data-testid="stTextInputRootElement"] button,%D [data-testid="stNumberInputContainer"] button{background:transparent!important;color:var(--mut)!important}
%D [data-testid="stNumberInputContainer"] button:hover{background:var(--l50)!important;color:var(--ink)!important}
%D [data-testid="stTextInputRootElement"] svg,%D [data-testid="stNumberInputContainer"] svg{fill:currentColor}
%D [data-testid="InputInstructions"],%D [data-testid="stTextAreaRootElement"]+div{color:var(--faint)!important}
%D [data-testid="stDateInputField"],%D [data-testid="stDateInputField"] *{color:var(--ink)!important}
%D [data-testid="stDateInputField"] [data-placeholder="true"],%D [data-testid="stDateInputField"] [data-type="literal"]{color:var(--mut)!important}
%D [data-testid="stDateInputField"] svg,%D [data-testid="stDateInput"] button{color:var(--mut)!important;fill:currentColor;background:transparent!important}
%D [data-baseweb="select"] *{color:var(--ink)}
%D [data-baseweb="select"] svg{color:var(--mut)!important;fill:var(--mut)!important}
%D .st-key-topbar [data-baseweb="select"]>div{background:rgba(255,255,255,.08)!important;border-color:rgba(255,255,255,.3)!important}
/* قائمة الاختيارات والتقويم (تنفتح برا الصفحة) */
%D [data-testid="stSelectboxVirtualDropdown"],%D [data-testid="stSelectboxVirtualDropdown"] [role="listbox"]{background:var(--surf2)!important;color:var(--ink)!important}
%D [data-testid="stSelectboxVirtualDropdown"]{border:1px solid var(--hair2)!important;border-radius:14px!important;box-shadow:0 0 0 1px var(--hair2),0 16px 32px -16px rgba(0,0,0,.8)!important}
%D [role="listbox"] [role="option"]{color:var(--ink)!important;background:transparent!important}
%D [role="listbox"] [role="option"] *{color:inherit!important}
%D [role="listbox"] [role="option"][data-focused="true"],%D [role="listbox"] [role="option"][data-hovered="true"],%D [role="listbox"] [role="option"]:hover{background:var(--l50)!important;color:#fff!important}
%D [role="listbox"] [role="option"][data-selected="true"]{background:#3a2c74!important;color:#fff!important}
%D [data-testid="stSelectbox"] button,%D [data-testid="stSelectbox"] svg{color:var(--mut)!important;fill:var(--mut)!important;background:transparent!important}
%D .st-key-topbar [data-testid="stSelectbox"] button,%D .st-key-topbar [data-testid="stSelectbox"] svg{color:#fff!important;fill:#fff!important}
%D [data-baseweb="popover"] [data-baseweb="menu"],%D [data-baseweb="popover"] ul[role="listbox"],%D [data-baseweb="popover"]>div>div{background:var(--surf2)!important;color:var(--ink)!important}
%D [data-baseweb="popover"] [data-baseweb="menu"],%D [data-baseweb="popover"] ul[role="listbox"]{border:1px solid var(--hair2)!important;border-radius:14px!important;box-shadow:0 0 0 1px var(--hair2),0 16px 32px -16px rgba(0,0,0,.8)!important}
%D [data-baseweb="popover"] li,%D [data-baseweb="popover"] [role="option"]{background:transparent!important;color:var(--ink)!important}
%D [data-baseweb="popover"] li *,%D [data-baseweb="popover"] [role="option"] *{color:inherit!important}
%D [data-baseweb="popover"] li:hover,%D [data-baseweb="popover"] [role="option"]:hover,%D [data-baseweb="popover"] li[aria-selected="true"],%D [data-baseweb="popover"] [role="option"][aria-selected="true"],%D [data-baseweb="popover"] li[data-highlighted="true"]{background:var(--l50)!important;color:#fff!important}
%D [data-testid="stDateInputCalendar"]{background:var(--surf2)!important;color:var(--ink)!important;border:1px solid var(--hair2)!important;border-radius:16px!important;box-shadow:0 0 0 1px var(--hair2),0 16px 32px -16px rgba(0,0,0,.8)!important}
%D [data-testid="stDateInputCalendar"] :is(th,h2,button,[role="button"]){color:var(--ink)!important;background-color:transparent}
%D [data-testid="stDateInputCalendar"] th{color:var(--mut)!important}
%D [data-testid="stDateInputCalendar"] svg{color:var(--ink)!important;fill:currentColor}
%D [data-testid="stDateInputCalendar"] [role="button"][data-disabled="true"],%D [data-testid="stDateInputCalendar"] button[data-disabled="true"]{color:#5f5983!important}
%D [data-testid="stDateInputCalendar"] [role="button"][data-hovered="true"]:not([data-selected="true"]),%D [data-testid="stDateInputCalendar"] [role="button"][data-focus-visible="true"]{background-color:var(--l50)!important}
%D [data-testid="stDateInputCalendar"] [role="button"][data-selected="true"]{background-color:#7c5cf0!important;color:#fff!important}
%D [data-testid="stDateInputCalendar"] select,%D [data-testid="stDateInputCalendar"] option{background:var(--surf2);color:var(--ink)}
%D [data-baseweb="calendar"],%D [data-baseweb="calendar"] *{background-color:var(--surf2)!important;color:var(--ink)!important}
%D [data-baseweb="calendar"] [role="gridcell"] div:hover,%D [data-baseweb="calendar"] [aria-selected="true"] div{background-color:var(--v6)!important;color:#fff!important}
%D [data-baseweb="calendar"] [aria-disabled="true"] *{color:#5f5983!important}
%D [data-baseweb="calendar"] svg{fill:var(--ink)!important}
%D [data-baseweb="tooltip"],%D [data-baseweb="tooltip"]>div,%D [data-testid="stTooltipContent"]{background:#2a2152!important;color:var(--ink)!important;border-radius:10px}
%D [data-testid="stTooltipIcon"] button,%D [data-testid="stTooltipHoverTarget"] svg,%D [data-testid="stTooltipIcon"] svg{color:var(--mut)!important}
/* المفاتيح والاختيارات (Streamlit 1.68: react-aria) */
%D [data-testid="stCheckbox"] label:not(:has(input[role="switch"]))>div:not([data-testid]){background-color:var(--well)!important;border-color:#7a73a8!important}
%D [data-testid="stCheckbox"] label:not(:has(input[role="switch"])):has(input:checked)>div:not([data-testid]){background-color:#7c5cf0!important;border-color:#7c5cf0!important;color:#fff}
%D [data-testid="stCheckbox"] label:has(input[role="switch"])>div:not([data-testid]){background-color:#3a3263!important;box-shadow:inset 0 0 0 1px rgba(255,255,255,.08)}
%D [data-testid="stCheckbox"] label:has(input[role="switch"]:checked)>div:not([data-testid]){background-color:#7c5cf0!important}
%D [data-testid="stCheckbox"] label:has(input[role="switch"])>div:not([data-testid])>div{background-color:#ece9f8!important}
%D [data-testid="stRadioOption"]>div>div:first-child{background-color:var(--well)!important;border-color:#7a73a8!important}
%D [data-testid="stRadioOption"][data-selected="true"]>div>div:first-child{background-color:#7c5cf0!important;border-color:#7c5cf0!important}
%D [data-testid="stRadioOption"][data-selected="true"]>div>div:first-child>div{background-color:#fff!important}
%D [data-testid="stRadioOption"] p,%D [data-testid="stCheckbox"] p{color:var(--ink)!important}
%D [data-testid="stCaptionContainer"],%D [data-testid="stCaptionContainer"] p{color:var(--mut)!important}
/* رفع الصور */
%D [data-testid="stFileUploaderDropzone"]{background:var(--well)!important;border:1.5px dashed rgba(155,130,255,.35)!important;border-radius:14px!important;color:var(--body)}
%D [data-testid="stFileUploaderDropzoneInstructions"] *,%D [data-testid="stFileUploaderDropzone"] small,%D [data-testid="stFileUploaderDropzone"] span{color:var(--mut)!important}
%D [data-testid="stFileUploaderDropzone"] svg{color:var(--acc)!important;fill:var(--acc)}
%D [data-testid="stFileUploaderDropzone"] button,%D [data-testid="stFileUploader"] [data-testid="stBaseButton-secondary"]{background:var(--surf3)!important;color:var(--acc2)!important;border:1px solid var(--hair2)!important}
%D [data-testid="stFileUploaderFile"],%D [data-testid="stFileUploaderFileName"],%D [data-testid="stFileUploaderFile"] small{color:var(--body)!important}
/* النوافذ والقوائم المنبثقة */
%D [data-testid="stDialog"] [role="dialog"],%D div[role="dialog"][aria-modal="true"]{background:var(--surf)!important;color:var(--body)!important;border:1px solid var(--hair2)!important;box-shadow:0 0 0 1px var(--hair2),0 24px 56px -24px rgba(0,0,0,.85)!important}
%D [data-testid="stDialog"] [role="dialog"] button[aria-label="Close"],%D div[role="dialog"] button[aria-label="Close"]{color:var(--mut)!important;background:transparent!important}
%D [data-testid="stDialog"]{background-color:rgba(5,3,14,.72)!important}
%D [data-testid="stPopoverBody"]{background:var(--surf2)!important;color:var(--body)!important;border:1px solid var(--hair2)!important;box-shadow:0 0 0 1px var(--hair2),0 16px 32px -16px rgba(0,0,0,.8)!important}
%D [data-testid="stExpander"] details{background:var(--surf)!important;border-color:var(--hair2)!important}
%D [data-testid="stExpander"] summary,%D [data-testid="stExpander"] summary p,%D [data-testid="stExpander"] summary svg{color:var(--ink)!important;fill:var(--ink)}
%D [data-testid="stExpander"] summary:hover{background:var(--surf2)}
%D [data-testid="stExpander"] summary:active{background:var(--l50)}
%D [data-testid="stToast"]{background:rgba(42,33,82,.96)!important;border:1px solid rgba(155,130,255,.25)!important;box-shadow:0 0 0 1px var(--hair2),0 12px 28px -12px rgba(0,0,0,.8)!important}
%D [data-testid="stToast"] p,%D [data-testid="stToast"] button,%D [data-testid="stToast"] svg{color:#fff!important}
%D [data-testid="stCode"] pre,%D [data-testid="stCode"] code,%D .stCode pre{background:var(--well)!important;color:var(--ink)!important}
%D [data-testid="stCode"]{border:1px solid var(--hair2);border-radius:12px}
%D [data-testid="stCode"] button{background:var(--surf3)!important;color:var(--ink)!important}
%D [data-testid="stAlert"]{background:var(--surf2)!important;color:var(--body)!important}
%D .stApp iframe{color-scheme:light}
%D .st-key-mapwrap,%D [class*="st-key-mapwrap"]{background:var(--surf)!important;box-shadow:0 0 0 1px var(--hair2),var(--sh)}
%D [data-testid="stIFrame"],%D .stApp iframe[title*="folium"],%D .stApp iframe[title*="st_folium"]{border-radius:14px;box-shadow:0 0 0 1px var(--hair2)}

/* ---- الصناديق والبطاقات ---- */
:where(html[data-theme="dark"]) [data-testid="stVerticalBlock"]{border-color:var(--hair2)}
%D [class*="st-key-box"],%D [class*="st-key-rq-"],%D [class*="st-key-need-"],%D [class*="st-key-al-"],%D [class*="st-key-tl-"]{background:var(--surf);box-shadow:var(--sh)}
%D [class*="st-key-box-empty"],%D .empty{background:var(--surf)!important}
%D [class*="st-key-confirm"]{background:var(--t05)!important;border-color:rgba(87,227,216,.35)!important}
%D [class*="st-key-col3-"]{background:var(--well);box-shadow:var(--sh)}
%D [class*="st-key-card-"]{background:var(--surf);border-color:var(--hair)}
@media (hover:hover){%D [class*="st-key-card-"]:hover{border-color:color-mix(in srgb,var(--ct,#7c5cf0) 55%,transparent)}}
%D [class*="st-key-card-"]:active{border-color:var(--l200)}
%D [class*="st-key-bc-"]{background:var(--surf2);box-shadow:0 0 0 1px var(--hair)}
%D [class*="st-key-bc-"]:active{background:var(--l50)}
%D .bc:is([style*="background:#fff"],[style*="background: rgb(255, 255, 255)"],[style*="background: #fff"]){background:var(--surf)!important;box-shadow:var(--sh)!important}
%D .card-in .pic::after,%D .bigpic::after{background:radial-gradient(120% 70% at 85% 0%,rgba(255,255,255,.07),transparent 55%),linear-gradient(180deg,transparent 60%,rgba(0,0,0,.18));box-shadow:inset 0 0 0 1px rgba(255,255,255,.05)}
%D :is(.pic,.bigpic,.rqpic,.thumbs,.coll,.fyc .pic) img[src^="data:image/svg"]{filter:brightness(1.6) saturate(.75)}
%D :is(.pic,.bigpic,.rqpic,.thumbs,.coll) img:not([src^="data:image/svg"]){filter:brightness(.93)}
%D .card-in .tags>.pill:first-child{background:rgba(19,14,39,.88);box-shadow:0 0 0 1px rgba(255,255,255,.1)}
%D .pill.busy{color:var(--acc2)}
%D .pill.wo{background:#3a1630;color:#ff9ccb}
%D .pill.orgb:is([style*="background:#fff"],[style*="background: rgb(255, 255, 255)"],[style*="background: #fff"]){background:var(--surf2)!important;color:var(--acc2)!important;border-color:var(--l200)!important}
%D .pill.orgb[style*="--v9"]{border-color:rgba(155,130,255,.35)!important}
%D .board-h .n{color:var(--acc2)}
%D .dot{box-shadow:0 0 0 3px rgba(255,255,255,.06)}
%D .facts div{background:var(--surf)}
%D .served b,%D .eyebrow,%D .story-h .eb{color:var(--acc)}
%D .eyebrow::before{background:var(--acc)}

/* ---- الأرقام والجداول ---- */
%D .kpi{background:var(--surf);box-shadow:var(--sh)}
%D .kpi b{color:var(--ink)}
%D .tbl,%D .tbl table{background:var(--surf)}
%D .tbl th{background:#1e1840;color:#bdb7da}
%D .tbl td{color:var(--body)}
%D .tbl tbody tr:active{background:var(--l50)}
%D .st-key-box-leaders .tbl tbody tr:first-child{background:rgba(87,227,216,.10)}
%D .st-key-box-leaders .tbl tbody tr:first-child td{background:none}
%D .track{background:#2a2347;box-shadow:inset 0 1px 2px rgba(0,0,0,.4)}
%D .fill{box-shadow:none}
%D .fill:is([style*="#c9c4d9"],[style*="rgb(201, 196, 217)"]){background:#4a4470!important;box-shadow:none}
%D .steps li:not(.done):not(.cur) .bdg{background:#2a2347;color:var(--mut)}
%D .steps li.cur .bdg{box-shadow:0 0 0 2px var(--acc)}
%D .steps li{color:#9a94b9}

/* ---- الملاحظات والتنبيهات ---- */
%D .note.fix{background:#112f2d;border-color:rgba(87,227,216,.22);color:var(--t9)}
%D .note.bad{background:#33171f;border-color:var(--r2);color:var(--r9)}
%D .callout{background:var(--surf);box-shadow:var(--sh)}
%D .call{background:#112f2d;border-color:rgba(87,227,216,.3)}
%D .codebox{box-shadow:var(--sh-2)}
%D .coll{background:var(--well);box-shadow:0 0 0 1px var(--hair)}
%D .demo{background:var(--surf3);color:var(--mut)}
%D .st-key-box-rewards [style*="dashed"]{background:var(--well)!important;border-color:var(--hair2)!important}
%D .st-key-box-rewards [style*="var(--t05)"]{background:#112f2d!important;border-color:rgba(87,227,216,.3)!important}

/* ---- المحادثة ---- */
%D .msg{background:var(--surf2);color:var(--body);box-shadow:0 0 0 1px var(--hair)}
%D .msg.me{background:#6a48e0;color:#fff;box-shadow:none}
%D .msg .loc{background:var(--surf3);color:var(--ink)}
%D .msg.me .loc{background:rgba(255,255,255,.14);color:#fff}
%D .msg.me .loc *{color:#fff}

/* ---- الأزرار الصغيرة: المفتاح والأنواع ---- */
%D [class*="st-key-seg"]{background:var(--well);box-shadow:0 0 0 1px var(--hair)}
%D .stApp [class*="st-key-seg"] .stButton [data-testid="stBaseButton-secondary"]{background:transparent!important;border:0!important;color:var(--mut)!important;box-shadow:none!important}
%D .stApp [class*="st-key-seg"] .stButton [data-testid="stBaseButton-primary"]{background:#3a2c74!important;color:#fff!important;border:0!important;box-shadow:inset 0 0 0 1px rgba(255,255,255,.12)!important}
%D .stApp [class*="st-key-seg"] .stButton button:active{background:var(--l50)!important}
%D .stApp [class*="st-key-chips"] .stButton button{background:var(--surf)!important;color:var(--body)!important;border:1px solid var(--hair2)!important;box-shadow:none!important}
%D .stApp [class*="st-key-chips"] .stButton [data-testid="stBaseButton-primary"]{background:var(--l50)!important;border-color:var(--l200)!important;color:var(--acc2)!important;box-shadow:none!important}
%D .stApp [class*="st-key-chips"] .stButton [data-testid="stBaseButton-secondary"]:active{background:var(--l50)!important}
/* فلتر الأغراض: تبويبات منفصلة بحواف مستديرة، لا شريط segmented القديم */
%D .stApp .st-key-segbrowse{background:none!important;box-shadow:none!important;padding:0!important}
%D .stApp .st-key-segbrowse .stButton button[data-testid="stBaseButton-secondary"]{background:#211d30!important;border:1.5px solid rgba(255,255,255,.13)!important;border-radius:10px!important;color:#d6d1ea!important;box-shadow:none!important}
%D .stApp .st-key-segbrowse .stButton button[data-testid="stBaseButton-primary"]{background:#332653!important;border:1.5px solid #9970e0!important;border-radius:10px!important;color:#e6d6ff!important;box-shadow:none!important}
@media(hover:hover){%D .stApp .st-key-segbrowse .stButton button[data-testid="stBaseButton-secondary"]:hover{background:#2c263e!important;border-color:#8064bd!important;color:#fff!important}}
CHIPTONES

/* ---- كيف تشتغل وليش استعارة ---- */
%D .step{background:var(--surf);box-shadow:var(--sh)}
%D .step .ic{background:var(--l50);color:var(--acc);box-shadow:none}
%D .why .w{box-shadow:0 0 0 1px rgba(255,255,255,.08)}

/* ---- مقترح لك ---- */
%D .stApp [class*="st-key-fyc-"]{background:var(--surf);border-color:var(--hair);box-shadow:var(--sh)}
%D .fyc .fyd{background:rgba(19,14,39,.88);color:var(--ink);box-shadow:0 0 0 1px rgba(255,255,255,.08)}
%D .fyc .fyp span{color:var(--acc2)}
%D .fyc .fyp span.dep{color:var(--o7)}%D .fyc .fyp span.free{color:var(--t7)}
%D .stApp [class*="st-key-fyk-"] [class*="st-key-fy-no-"] .stButton button{background:var(--l50)!important;border-color:var(--l50)!important;color:var(--acc2)!important}

/* ---- مفتاح الوضع في الليلي ---- */
%D .stApp [class*="st-key-thm-"] .stButton button{background:#241c45!important;border-color:rgba(155,130,255,.3)!important;box-shadow:inset 0 1px 3px rgba(0,0,0,.5)!important}
%D .stApp [class*="st-key-thm-"] .stButton button [data-testid="stIconMaterial"]{transform:translateX(30px);background:linear-gradient(135deg,#8af3ea,#57e3d8 55%,#2fc9bd);color:#1b0c44;box-shadow:0 2px 6px rgba(0,0,0,.5)}
%D .stApp [class*="st-key-thm-"] .stButton button::after{content:"light_mode";right:auto;left:9px;color:rgba(226,220,250,.5)}
%D .st-key-topbar [class*="st-key-thm-"] .stButton button{background:rgba(255,255,255,.08)!important}
%D [class*="st-key-thmrow-"]{background:var(--surf2)}
"""


# ---------- أيقونتا الشمس والقمر (assets/theme) ----------
def _icon(name):
    f = Path(__file__).resolve().parent.parent / "assets" / "theme" / f"{name}.webp"
    try:
        return "data:image/webp;base64," + base64.b64encode(f.read_bytes()).decode()
    except OSError:
        return ""


def _icons_css():
    sun, moon = _icon("sun"), _icon("moon")
    if not (sun and moon):
        return ""
    K = '.stApp [class*="st-key-thm-"] .stButton button'
    I = K + ' [data-testid="stIconMaterial"]'
    css = f""":root{{--ist-sun:url({sun});--ist-moon:url({moon})}}
{I}{{font-size:0!important;color:transparent!important;width:26px!important;height:26px!important;min-width:26px!important;min-height:26px!important;flex:none!important;align-self:center!important;background:#fff var(--ist-sun) center/21px no-repeat!important;
  transform:translateX(0) rotate(0deg);transition:transform .6s cubic-bezier(.65,0,.35,1),background-color .45s ease,box-shadow .45s ease!important}}
{K}::after{{content:""!important;width:15px;height:15px;font-size:0;background:var(--ist-moon) center/contain no-repeat;opacity:.5;right:10px;left:auto}}
%D {I}{{transform:translateX(30px) rotate(-360deg);
  background:var(--ist-moon) center/20px no-repeat,radial-gradient(circle at 35% 30%,#3d2f82,#1c1442 75%)!important;
  box-shadow:0 2px 6px rgba(0,0,0,.5)!important}}
%D {K}::after{{background-image:var(--ist-sun);right:auto;left:10px;opacity:.55}}
"""
    css += f"html {I}{{rotate:none!important;scale:none!important;translate:none!important;margin:0!important}}\n"
    for k in ("top", "me", "side"):
        n = f"ist-k-{k}"
        css += (f'.stApp .st-key-thm-{k} [data-testid="stIconMaterial"]{{view-transition-name:{n}}}'
                f"html.ist-vt::view-transition-group({n}){{animation-duration:.65s;animation-timing-function:cubic-bezier(.65,0,.35,1)}}"
                f"html.ist-vt::view-transition-old({n}){{animation:ist-k-out .65s cubic-bezier(.65,0,.35,1) both}}"
                f"html.ist-vt::view-transition-new({n}){{animation:ist-k-in .65s cubic-bezier(.65,0,.35,1) both}}\n")
    css += ("@keyframes ist-k-out{from{opacity:1;transform:rotate(0) scale(1)}to{opacity:0;transform:rotate(200deg) scale(.3)}}"
            "@keyframes ist-k-in{from{opacity:0;transform:rotate(-200deg) scale(.3)}to{opacity:1;transform:rotate(0) scale(1)}}")
    return css


ICONS = _icons_css()


def _css():
    return "<style>" + HIDE + SWITCH + (DARK + ICONS).replace("CHIPTONES", _tones_dark()).replace("%D", D) + "</style>"


CSS = _css()




def inject():
    """ينادى مرة في كل تشغيل، بعد CSS الأساسي (ui.inject). يحط الوضع على <html> ويضيف ألوان الليلي."""
    m = mode()
    _keep(m)
    # أول تحميل قبل ما نعرف مين داخل (نقرا الكوكي): نستخدم آخر وضع انحفظ في المتصفح، عشان ما تومض الصفحة بالأبيض
    first = "uid" not in st.session_state and "_ck_read" not in st.session_state and m == "light"
    st.html(f"<script>{JS.replace('__WANT__', 'auto' if first else m)}</script>", unsafe_allow_javascript=True)
    st.markdown(CSS, unsafe_allow_html=True)
