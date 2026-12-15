"""لمسة هادئة مع كل تفاعل: البطاقات اللي تفتح شي ترتفع 2px مع ظل أعمق، والضغط يصغّر شوي (scale .98).

- الكمبيوتر (فيه ماوس، داخل @media (hover:hover)): رفع خفيف للبطاقات المرتبطة بس، وتلوين حقول الكتابة لما تركّز.
- الجوال (لمس): الآيفون ما يعطي :active لكل شي، فسكربت صغير يحط كلاس .ist-press على العنصر وقت ما تلمسه.
- بدون ميلان ولا لمعة ولا نطّ ولا ارتداد: كل شي بنفس المنحنى (--ease) ومدد المتغيرات (--m-in / --m-out / --m-press).
- الحركة translate/scale بس (خفيفة)، ومع prefers-reduced-motion تنشال الحركة ويبقى تغيّر اللون والشفافية.
- الوضع الليلي: html[data-theme="dark"].

الاستخدام: fx.inject() مرة في كل تشغيل (بعد ui.inject).
"""
import streamlit as st

# بطاقات وصفوف تفتح شي: ترد على المرور والضغط. («مقترح لك» مو بطاقة مرتبطة كلها، فيها زرين، فما ترتفع)
LIFT = '[class*="st-key-card-"],[class*="st-key-bc-"]'
# عناصر ثانية ترد على اللمس بس (ضغطة خفيفة)
PRESS = (LIFT + ',.tbl tbody tr,.stButton button,.stLinkButton a,[data-testid="stExpander"] summary,[data-testid="stCheckbox"] label')

_L = ":is(" + LIFT + ")"

CSS = """<style>
/* ---- حاويات السكربتات ما تاخذ مكان ---- */
.st-key-fxjs,.st-key-histjs{display:none!important}
[data-testid="stLayoutWrapper"]:has(>.st-key-fxjs),[data-testid="stLayoutWrapper"]:has(>.st-key-histjs){display:none!important}

/* ---- انتقال واحد: رفع وضغط وظل (نفس المدد والمنحنى في كل مكان) ---- */
html.ist-fx L{transition:opacity var(--m-panel,220ms) var(--ease,cubic-bezier(.2,.8,.2,1)) var(--rv-d,0ms),translate var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1)),
  scale var(--m-press,90ms) var(--ease,cubic-bezier(.2,.8,.2,1)),box-shadow var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1)),
  border-color var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1)),background-color var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1))}
html.ist-fx .tbl tbody tr{transition:background-color var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1))}
html.ist-fx :is(.bigpic,.thumbs,.coll,.rqpic,.fyc .pic){overflow:hidden}
/* الروابط: خط تحتها يبان مع الـhover (بدون حركة) */
html.ist-fx .stMarkdown a:not([data-testid]){text-decoration:none}
/* حقول الكتابة: حلقة تركيز واضحة (حلقة 3px بشفافية .28 تعدّي 3:1) */
html.ist-fx :is([data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stDateInputField"],[data-baseweb="select"]>div){transition:box-shadow var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1)),border-color var(--m-in,160ms) var(--ease,cubic-bezier(.2,.8,.2,1))}
html.ist-fx :is([data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stDateInputField"],[data-baseweb="select"]>div):focus-within{
  border-color:var(--v6)!important;box-shadow:0 0 0 3px rgba(79,41,183,.28)!important}
.stApp [data-testid="stDateInputField"] :focus-visible{outline:2px solid var(--v4);outline-offset:1px}

@media (prefers-reduced-motion:no-preference){
/* ======== الكمبيوتر: hover ========
   العنصر اللي تحت المؤشر ما يتحرك (لا يطلع من تحت المؤشر ويرجف): بطاقة الغرض يرتفع سطحها اللي داخلها (ui.py)،
   والبطاقات الثانية ظلها يعمق بس، والصفوف تتلون. */
@media (hover:hover) and (pointer:fine){
html.ist-fx L:not(:has(.card-in)):hover{box-shadow:var(--sh-2)}
html.ist-fx .tbl tbody tr:hover{background:var(--l50)}
}
/* ======== اللمس (والماوس وقت الضغط): ضغطة خفيفة ======== */
html.ist-fx L:not(:has(.card-in)):is(:active,.ist-press){scale:.98}
html.ist-fx [class*="st-key-card-"]:is(:active,.ist-press) .card-in{scale:.98;transition:scale var(--m-press,90ms) var(--ease,cubic-bezier(.2,.8,.2,1))}
html.ist-fx .stApp .stButton button:is(:active,.ist-press),html.ist-fx .stApp .stLinkButton a:is(:active,.ist-press){scale:.98}
}

/* حركة أقل: بدل الحركة، يتغير اللون والشفافية شوي وقت الضغط */
@media (prefers-reduced-motion:reduce){
html.ist-fx :is(LIFTRAW,.tbl tbody tr,.stButton button).ist-press{opacity:.82}
html.ist-fx L:not(:has(.card-in)):hover{box-shadow:var(--sh-2)}
}

/* ======== الوضع الليلي ======== */
html[data-theme="dark"].ist-fx :is([data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stDateInputField"],[data-baseweb="select"]>div):focus-within{
  border-color:var(--v4)!important;box-shadow:0 0 0 3px rgba(155,130,255,.38)!important}
@media (hover:hover) and (pointer:fine){
html[data-theme="dark"].ist-fx L:not(:has(.card-in)):hover{box-shadow:var(--sh-2);border-color:rgba(255,255,255,.14)}
html[data-theme="dark"].ist-fx .tbl tbody tr:hover{background:rgba(185,165,255,.08)}
}
html[data-theme="dark"].ist-fx .tbl tbody tr.ist-press{background:rgba(185,165,255,.10)}
</style>"""
CSS = CSS.replace("LIFTRAW", LIFT).replace(" L{", " " + _L + "{").replace(" L:", " " + _L + ":")

# ملاحظة: st.html يشيل السكربت لو فيه علامة أصغر من، فالمقارنات كلها بـ > بس.
JS = """
(function () {
  if (window.__istFx) return; window.__istFx = 1;
  var D = document, R = D.documentElement;
  R.classList.add('ist-fx');
  var LIFT = 'LIFTSEL', PRESS = 'PRESSSEL';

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
    if (el) { el.classList.add('ist-press'); pressed.push(el); }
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
JS = JS.replace("LIFTSEL", LIFT.replace("'", "\\'")).replace("PRESSSEL", PRESS.replace("'", "\\'"))


def inject():
    """CSS الحركة + سكربت اللمس. السكربت يشتغل مرة وحدة بس حتى لو انرسم كل دورة."""
    st.markdown(CSS, unsafe_allow_html=True)
    with st.container(key="fxjs"):
        st.html(f"<script>{JS}</script>", unsafe_allow_javascript=True)
