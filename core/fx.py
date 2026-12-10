"""حركة مع كل لمسة: أي شي تحط عليه الماوس أو إصبعك يتحرك أو يرد عليك.

- الكمبيوتر (فيه ماوس، داخل @media (hover:hover)): البطاقات ترتفع وتميل شوي ناحية الماوس، ولمعة تمشي معه،
  والشارات تنط، والأيقونات تتمايل، والعناوين والروابط يمشي تحتها خط، والصور تقرّب، وصفوف الجداول تنزلق.
- الجوال (لمس): الآيفون ما يعطي :active لكل شي، فسكربت صغير يحط كلاس .ist-press على العنصر وقت ما تلمسه.
- الحركة كلها transform/opacity/background-position بس (خفيفة)، وتوقف مع prefers-reduced-motion.
- الميلان بخصائص translate/rotate/scale المنفصلة، عشان ما تتعارض مع حركات transform اللي في core/ui.py.
- الوضع الليلي: html[data-theme="dark"].

الاستخدام: fx.inject() مرة في كل تشغيل (بعد ui.inject).
"""
import streamlit as st

# العناصر اللي تميل مع الماوس (وتنضغط مع اللمس)
TILT = ('[class*="st-key-card-"],[class*="st-key-fyc-"],[class*="st-key-bc-"],.kpi,.step,.why .w,.gwrap,.fyside,'
        '[class*="st-key-rq-"],[class*="st-key-need-"],[class*="st-key-al-"]')
# عناصر ثانية ترد على اللمس
PRESS = (TILT + ',.pill,.bdg,.tbl tbody tr,.ava,.ist-av,.avatar,.bigpic,.thumbs img,.coll,.msg,.note,.callout,.empty,'
         '.stMarkdown h1,.stMarkdown h2,.stButton button,.stLinkButton a,.stMarkdown a,[data-testid="stExpander"] summary,'
         '[data-testid="stCheckbox"] label,.facts div')

_SPRING = "cubic-bezier(.3,1.6,.5,1)"   # ترتد شوي (نطّة)
_EASE = "cubic-bezier(.2,.7,.2,1)"
_T = ":is(" + TILT + ")"

CSS = """<style>
/* ---- حاويات السكربتات ما تاخذ مكان ---- */
.st-key-fxjs,.st-key-histjs{display:none!important}
[data-testid="stLayoutWrapper"]:has(>.st-key-fxjs),[data-testid="stLayoutWrapper"]:has(>.st-key-histjs){display:none!important}

/* ---- انتقال واحد يجمع كل شي (حركة الظهور في ui.py + الميلان + الضغط) ---- */
html.ist-fx T{transition:opacity .7s EASE var(--rv-d,0ms),filter .7s ease var(--rv-d,0ms),transform .45s EASE,box-shadow .3s ease,
  border-color .2s ease,background-color .2s ease,translate .4s SPRING,rotate .3s EASE,scale .3s SPRING}
html.ist-fx :is(.pill,.bdg,.ava,.ist-av,.avatar,.coll,.msg,.note,.callout,.empty,.facts div){transition:translate .35s SPRING,scale .35s SPRING,rotate .35s SPRING,box-shadow .3s ease}
html.ist-fx .tbl tbody tr{transition:translate .3s SPRING,background-color .2s ease}
html.ist-fx :is(.bigpic,.thumbs,.coll,.rqpic,.fyc .pic){overflow:hidden}
html.ist-fx :is(.bigpic img,.thumbs img,.coll img,.rqpic>*,.fyc .pic>*,.card-in .pic .ico){transition:scale .5s EASE,rotate .5s SPRING}
html.ist-fx .stApp [data-testid="stIconMaterial"]{transition:rotate .35s SPRING,scale .35s SPRING}
/* العناوين والروابط: خط يمشي تحتها (background-position بس) */
html.ist-fx .stMarkdown :is(h1,h2){width:fit-content;max-width:100%;padding-bottom:3px!important;
  background:linear-gradient(270deg,var(--v6) 0 50%,transparent 50%) no-repeat 0% 100%/200% 3px;transition:background-position .5s EASE}
html.ist-fx :is(.station,.st-key-hero) .stMarkdown :is(h1,h2){background-image:linear-gradient(270deg,var(--t4) 0 50%,transparent 50%)}
html.ist-fx .stMarkdown a:not([data-testid]){text-decoration:none;background:linear-gradient(270deg,currentColor 0 50%,transparent 50%) no-repeat 0% 100%/200% 1.5px;
  transition:background-position .35s EASE;padding-bottom:1px}
/* حقول الكتابة: توهج لما تكتب فيها */
html.ist-fx :is([data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stDateInputField"],[data-baseweb="select"]>div){transition:box-shadow .25s ease,border-color .25s ease}
html.ist-fx :is([data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stDateInputField"],[data-baseweb="select"]>div):focus-within{
  border-color:var(--v6)!important;box-shadow:0 0 0 4px rgba(79,41,183,.16),0 8px 22px -12px rgba(79,41,183,.55)!important}
/* لمعة الزجاج في الواجهة: تمشي مع الماوس أو الإصبع */
html.ist-fx .gwrap::after{content:"";position:absolute;inset:0;z-index:2;border-radius:28px;pointer-events:none;opacity:0;
  background:radial-gradient(240px circle at var(--fx-mx,50%) var(--fx-my,0%),rgba(255,255,255,.26),rgba(87,227,216,.10) 40%,transparent 70%);transition:opacity .35s ease}
html.ist-fx .gwrap:is(:hover,.ist-press)::after{opacity:1}
@media (max-width:640px){html.ist-fx .gwrap::after{border-radius:24px}}

@media (prefers-reduced-motion:no-preference){
/* ======== الكمبيوتر: hover ======== */
@media (hover:hover) and (pointer:fine){
html.ist-fx T:hover{translate:0 -4px;rotate:var(--fx-ax,0) var(--fx-ay,1) 0 var(--fx-ang,0deg)}
html.ist-fx .gwrap:hover{translate:0 -2px}
/* لمعة خفيفة داخل البطاقة تمشي مع الماوس */
html.ist-fx :is([class*="st-key-card-"],[class*="st-key-fyc-"],[class*="st-key-bc-"]):hover{
  background-image:radial-gradient(320px circle at var(--fx-mx,50%) var(--fx-my,50%),rgba(79,41,183,.07),transparent 60%)}
html.ist-fx :is([class*="st-key-card-"],[class*="st-key-fyc-"]):hover .pill{translate:0 -2px;scale:1.06}
html.ist-fx :is([class*="st-key-card-"],[class*="st-key-fyc-"]):hover .pill:nth-child(2){transition-delay:.04s}
html.ist-fx :is([class*="st-key-card-"],[class*="st-key-fyc-"]):hover .pill:nth-child(3){transition-delay:.08s}
html.ist-fx :is([class*="st-key-card-"],[class*="st-key-fyc-"]):hover :is(.fyc .pic>*,.card-in .pic .ico){scale:1.06}
html.ist-fx [class*="st-key-card-"]:hover .card-in .pic .ico{animation:fx-wig .7s ease-in-out}
html.ist-fx [class*="st-key-card-"]:hover :is(.avatar,.ava){scale:1.1;rotate:-6deg}
/* الشارات: تنط */
html.ist-fx :is(.pill,.bdg,.board-h .n,.vbadge):hover{scale:1.1;translate:0 -2px}
/* الأيقونات: تتمايل */
html.ist-fx .stApp :is(.stButton button,.stLinkButton a):hover [data-testid="stIconMaterial"]{rotate:-12deg;scale:1.15}
html.ist-fx .step:hover .ic{scale:1.12}
html.ist-fx .empty:hover .ei{animation:fx-wig .7s ease-in-out}
/* العناوين والروابط */
html.ist-fx .stMarkdown :is(h1,h2):hover,html.ist-fx .stMarkdown a:not([data-testid]):hover{background-position:100% 100%}
/* الصور تقرّب */
html.ist-fx :is(.bigpic,.thumbs,.coll,.rqpic):hover :is(img,svg){scale:1.06}
html.ist-fx .thumbs img:hover{scale:1.08;rotate:-1deg}
/* الأرقام */
html.ist-fx .kpi:hover b{scale:1.04}
html.ist-fx .kpi b{transition:scale .35s SPRING;transform-origin:right center}
/* صفوف الجداول (أفضل الجيران) تنزلق */
html.ist-fx .tbl tbody tr:hover{translate:-6px 0;background:var(--l50)}
html.ist-fx .tbl tbody tr:hover .bdg{scale:1.12;rotate:-8deg}
/* التبويبات والتصنيفات وأزرار التبديل: نطّة */
html.ist-fx .stApp :is(.st-key-navbar,[class*="st-key-chips"],[class*="st-key-seg"]) .stButton button{transition:color .2s ease,background-color .2s ease,border-color .2s ease,box-shadow .2s ease,translate .4s SPRING,scale .3s SPRING!important}
html.ist-fx .stApp :is(.st-key-navbar,[class*="st-key-chips"]) .stButton button:hover{translate:0 -3px}
html.ist-fx .stApp [class*="st-key-seg"] .stButton button:hover{scale:1.04}
/* الصور الرمزية */
html.ist-fx :is(.ava,.ist-av,.avatar):hover{scale:1.1;rotate:-5deg}
/* بطاقات بدون ميلان */
html.ist-fx :is(.msg,.note,.callout,.coll,.facts div):hover{translate:0 -2px}
html.ist-fx [data-testid="stCheckbox"] label:hover [data-baseweb="checkbox"]>span,html.ist-fx [data-testid="stCheckbox"] label:hover>span:first-child{scale:1.1}
}

/* ======== اللمس (والماوس وقت الضغط) ======== */
html.ist-fx T:is(:active,.ist-press){scale:.97;translate:0 0}
html.ist-fx .gwrap:is(:active,.ist-press){scale:.985}
html.ist-fx :is(.pill,.bdg,.vbadge).ist-press{scale:1.14}
html.ist-fx :is(.ava,.ist-av,.avatar).ist-press{scale:1.12;rotate:-6deg}
html.ist-fx .tbl tbody tr.ist-press{translate:-6px 0;background:var(--l50)}
html.ist-fx :is(.bigpic,.thumbs img,.coll).ist-press :is(img,svg),html.ist-fx .thumbs img.ist-press{scale:1.05}
html.ist-fx :is(.msg,.note,.callout,.empty,.facts div).ist-press{scale:.985}
html.ist-fx .stMarkdown :is(h1,h2).ist-press,html.ist-fx .stMarkdown a.ist-press{background-position:100% 100%}
html.ist-fx .stApp :is(.stButton button,.stLinkButton a).ist-press [data-testid="stIconMaterial"]{rotate:-14deg;scale:1.2}
html.ist-fx .stApp .stButton button.ist-press{scale:.96}
html.ist-fx .stApp :is(.st-key-navbar,[class*="st-key-chips"]) .stButton button.ist-press{translate:0 -2px;scale:.96}
html.ist-fx :is([class*="st-key-card-"],[class*="st-key-fyc-"]).ist-press .pill{scale:1.06}
html.ist-fx [class*="st-key-card-"].ist-press .card-in .pic .ico{animation:fx-wig .6s ease-in-out}
html.ist-fx .step.ist-press .ic{scale:1.12}
}
@keyframes fx-wig{0%,100%{rotate:0deg}25%{rotate:-9deg}55%{rotate:7deg}80%{rotate:-3deg}}

/* حركة أقل: بدل الحركة، يتغير الشفافية شوي وقت الضغط */
@media (prefers-reduced-motion:reduce){
html.ist-fx :is(TILTRAW,.pill,.tbl tbody tr,.stButton button).ist-press{opacity:.82}
}

/* ======== الوضع الليلي ======== */
html[data-theme="dark"].ist-fx .stMarkdown :is(h1,h2){background-image:linear-gradient(270deg,var(--t4) 0 50%,transparent 50%)}
html[data-theme="dark"].ist-fx :is([data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stDateInputField"],[data-baseweb="select"]>div):focus-within{
  border-color:#57e3d8!important;box-shadow:0 0 0 4px rgba(87,227,216,.16),0 8px 24px -12px rgba(87,227,216,.45)!important}
@media (hover:hover) and (pointer:fine){
html[data-theme="dark"].ist-fx :is([class*="st-key-card-"],[class*="st-key-fyc-"],[class*="st-key-bc-"]):hover{
  background-image:radial-gradient(320px circle at var(--fx-mx,50%) var(--fx-my,50%),rgba(185,165,255,.10),transparent 60%);
  box-shadow:0 18px 40px -16px rgba(0,0,0,.75),0 0 0 1px rgba(185,165,255,.22)}
html[data-theme="dark"].ist-fx .tbl tbody tr:hover{background:rgba(185,165,255,.08)}
html[data-theme="dark"].ist-fx .kpi:hover{box-shadow:0 14px 32px -14px rgba(0,0,0,.8),0 0 0 1px rgba(185,165,255,.22)}
}
html[data-theme="dark"].ist-fx .tbl tbody tr.ist-press{background:rgba(185,165,255,.10)}
</style>"""
CSS = (CSS.replace("TILTRAW", TILT).replace(" T{", " " + _T + "{").replace(" T:", " " + _T + ":")
       .replace("SPRING", _SPRING).replace("EASE", _EASE))

# ملاحظة: st.html يشيل السكربت لو فيه علامة أصغر من، فالمقارنات كلها بـ > بس.
JS = """
(function () {
  if (window.__istFx) return; window.__istFx = 1;
  var D = document, R = D.documentElement;
  R.classList.add('ist-fx');
  var TILT = 'TILTSEL', PRESS = 'PRESSSEL';
  var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var fine = window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)');

  function at(el, x, y) {
    var r = el.getBoundingClientRect();
    if (!r.width || !r.height) return null;
    return { px: Math.max(0, Math.min(1, (x - r.left) / r.width)), py: Math.max(0, Math.min(1, (y - r.top) / r.height)), w: r.width };
  }
  function shine(el, p) {
    el.style.setProperty('--fx-mx', (p.px * 100).toFixed(1) + '%');
    el.style.setProperty('--fx-my', (p.py * 100).toFixed(1) + '%');
  }
  function clear(el) {
    ['--fx-ax', '--fx-ay', '--fx-ang'].forEach(function (k) { el.style.removeProperty(k); });
  }

  /* ---- الماوس: الميلان ناحية الماوس ---- */
  var cur = null, last = null, raf = 0;
  function tilt() {
    raf = 0;
    if (!cur || !last) return;
    var p = at(cur, last.clientX, last.clientY);
    if (!p) return;
    shine(cur, p);
    if (calm) return;
    var m = cur.matches('.gwrap') ? 3 : (p.w > 420 ? 2 : 4);
    var rx = (p.py * 2 - 1) * m, ry = (1 - p.px * 2) * m, a = Math.sqrt(rx * rx + ry * ry);
    if (a > 0.05) {
      cur.style.setProperty('--fx-ax', rx.toFixed(3));
      cur.style.setProperty('--fx-ay', ry.toFixed(3));
      cur.style.setProperty('--fx-ang', a.toFixed(2) + 'deg');
    } else clear(cur);
  }
  D.addEventListener('pointerover', function (e) {
    if (e.pointerType !== 'mouse' || !fine || !fine.matches) return;
    var el = e.target && e.target.closest ? e.target.closest(TILT) : null;
    if (el === cur) return;
    if (cur) clear(cur);
    cur = el;
    if (el && el.parentElement && !el.parentElement.__fxP) { el.parentElement.__fxP = 1; el.parentElement.style.perspective = '1000px'; }
  }, true);
  D.addEventListener('pointermove', function (e) {
    if (!cur || e.pointerType !== 'mouse') return;
    last = e;
    if (!raf) raf = requestAnimationFrame(tilt);
  }, { capture: true, passive: true });
  D.addEventListener('pointerleave', function () { if (cur) clear(cur); cur = null; }, true);

  /* ---- اللمس: .ist-press على اللي تحت إصبعك (الآيفون ما يعطي :active لكل شي) ---- */
  var pressed = [], sx = 0, sy = 0, tm = 0;
  function release() {
    pressed.forEach(function (el) { el.classList.remove('ist-press'); });
    pressed = [];
  }
  D.addEventListener('touchstart', function (e) {
    clearTimeout(tm); release();
    var t = e.touches && e.touches[0];
    if (!t || !e.target || !e.target.closest) return;
    sx = t.clientX; sy = t.clientY;
    var el = e.target.closest(PRESS);
    while (el && pressed.length !== 2) {
      el.classList.add('ist-press'); pressed.push(el);
      if (el.matches('.gwrap')) { var p = at(el, t.clientX, t.clientY); if (p) shine(el, p); }
      el = el.parentElement ? el.parentElement.closest(TILT) : null;
    }
  }, { capture: true, passive: true });
  D.addEventListener('touchmove', function (e) {
    var t = e.touches && e.touches[0];
    if (!t || !pressed.length) return;
    if (Math.abs(t.clientX - sx) + Math.abs(t.clientY - sy) > 12) release();  /* يمرر الصفحة، مو ضغطة */
  }, { capture: true, passive: true });
  function later() { clearTimeout(tm); tm = setTimeout(release, 140); }
  D.addEventListener('touchend', later, { capture: true, passive: true });
  D.addEventListener('touchcancel', release, { capture: true, passive: true });
})();
"""
JS = JS.replace("TILTSEL", TILT.replace("'", "\\'")).replace("PRESSSEL", PRESS.replace("'", "\\'"))


def inject():
    """CSS الحركة + سكربت اللمس والميلان. السكربت يشتغل مرة وحدة بس حتى لو انرسم كل دورة."""
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="fxjs"):
        st.html(f"<script>{JS}</script>", unsafe_allow_javascript=True)
