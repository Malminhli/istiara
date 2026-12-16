"""الزجاج السائل والحركة الناعمة (مأخوذة من قوالب Liquid Glass): البطاقات والخانات والأزرار والتصنيفات والقائمة صارت زجاج،
حافته خط ضوء رفيع يلمع فوق وتحت ويختفي في النص. والعناوين تطلع من الضبابية كلمة كلمة.
ألوان استعارة ما تغيرت. ينادى آخر شي في ui.inject() عشان يغلب القواعد اللي قبله.

ملاحظة: الأزرار نفسها نستخدم فيها ظلال داخلية بدل ::after، لأن ::after على الأزرار محجوز (عدادات القائمة ومفتاح الوضع الليلي وخط التبويب).
وسكربت st.html ما يقبل الحرف «أصغر من»."""
import streamlit as st

from core import ui

CARD = '.stApp div[class*="st-key-card-"]'
INPUTS = ('.stApp :is([data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],'
          '[data-testid="stDateInputField"],[data-testid="stSelectbox"] [role="group"])')
D = 'html[data-theme="dark"]'
# الصناديق: النماذج والطلبات والتنبيهات والميزان
PANEL = ('.stApp :is([class*="st-key-box"],[class*="st-key-rq-"],[class*="st-key-need-"],[class*="st-key-al-"],[class*="st-key-tl-"])')

CSS = f"""<style>
:root{{--lg-edge:linear-gradient(180deg,rgba(255,255,255,1) 0%,rgba(255,255,255,.55) 18%,rgba(255,255,255,0) 40%,rgba(255,255,255,0) 60%,rgba(124,92,240,.22) 82%,rgba(124,92,240,.42) 100%);
  --lg-edge-hero:linear-gradient(180deg,rgba(255,255,255,.5) 0%,rgba(255,255,255,.2) 20%,rgba(255,255,255,0) 40%,rgba(255,255,255,0) 60%,rgba(255,255,255,.2) 80%,rgba(255,255,255,.5) 100%);
  --lg-ease:cubic-bezier(.22,.8,.2,1)}}
{D}{{--lg-edge:linear-gradient(180deg,rgba(255,255,255,.42) 0%,rgba(255,255,255,.14) 20%,rgba(255,255,255,0) 40%,rgba(255,255,255,0) 60%,rgba(255,255,255,.12) 80%,rgba(255,255,255,.34) 100%)}}

/* الحافة: خط 1.4px بتدرج، يلمع فوق وتحت ويختفي في الجوانب (نفس حيلة mask-composite في القالب) */
:is({CARD},{PANEL},{INPUTS},.stApp .glass)::after{{content:"";position:absolute;inset:0;border-radius:inherit;padding:1.4px;background:var(--lg-edge);
  -webkit-mask:linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0);-webkit-mask-composite:xor;mask:linear-gradient(#fff 0 0) content-box exclude,linear-gradient(#fff 0 0);
  pointer-events:none;z-index:3}}
.stApp .glass::after{{background:var(--lg-edge-hero)}}
{INPUTS},{PANEL}{{position:relative}}

/* ---- البطاقات ---- */
:is({CARD},{PANEL}){{background:linear-gradient(180deg,rgba(255,255,255,.76),rgba(255,255,255,.5))!important;-webkit-backdrop-filter:blur(18px) saturate(170%);backdrop-filter:blur(18px) saturate(170%);
  border:0!important;box-shadow:0 1px 1px rgba(31,16,77,.04),0 14px 34px -20px rgba(42,19,97,.32),inset 0 1px 1px rgba(255,255,255,.9)!important;
  transition:transform .45s var(--lg-ease),box-shadow .45s var(--lg-ease)!important}}
@media (hover:hover){{{CARD}:hover:not(:active){{transform:translateY(-3px)!important;translate:none!important}}}}
{D} :is({CARD},{PANEL}){{background:rgba(255,255,255,.035)!important;background-blend-mode:luminosity;-webkit-backdrop-filter:blur(16px) saturate(140%);backdrop-filter:blur(16px) saturate(140%);
  box-shadow:4px 4px 4px rgba(0,0,0,.05),0 18px 40px -24px rgba(0,0,0,.8),inset 0 1px 1px rgba(255,255,255,.1)!important}}


/* ---- الخانات ---- */
{INPUTS}{{background:rgba(255,255,255,.62)!important;-webkit-backdrop-filter:blur(12px) saturate(160%);backdrop-filter:blur(12px) saturate(160%);
  border-color:rgba(31,16,77,.1)!important;box-shadow:inset 0 1px 1px rgba(255,255,255,.9),0 1px 2px rgba(31,16,77,.04)!important}}
{INPUTS} :is(input,textarea,[data-baseweb="select"]>div){{background:transparent!important}}
{D} {INPUTS}{{background:rgba(255,255,255,.04)!important;background-blend-mode:luminosity;border-color:rgba(255,255,255,.08)!important;box-shadow:inset 0 1px 1px rgba(255,255,255,.1)!important}}
.stApp :is([data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stSelectbox"] [role="group"],[data-testid="stDateInputField"]):focus-within{{
  border-color:var(--v4)!important;box-shadow:0 0 0 3px rgba(107,71,214,.28),inset 0 1px 1px rgba(255,255,255,.9)!important}}

/* ---- الأزرار: الثانوية زجاج، والأساسية لونها البنفسجي مع لمعة على الحافة ---- */
.stApp .stButton [data-testid="stBaseButton-secondary"],.stApp .stLinkButton a,.stApp .stFormSubmitButton [data-testid="stBaseButton-secondaryFormSubmit"],.stApp [data-testid="stPopover"] [data-testid="stBaseButton-secondary"]{{
  background:rgba(255,255,255,.58)!important;-webkit-backdrop-filter:blur(12px) saturate(170%);backdrop-filter:blur(12px) saturate(170%);border-color:rgba(31,16,77,.1)!important;
  box-shadow:inset 0 1px 1px rgba(255,255,255,.95),inset 0 -1px 1px rgba(124,92,240,.14),0 1px 2px rgba(31,16,77,.05)!important;transition:background-color .3s var(--lg-ease),border-color .3s var(--lg-ease),transform .3s var(--lg-ease)!important}}
@media (hover:hover){{.stApp .stButton [data-testid="stBaseButton-secondary"]:hover,.stApp .stLinkButton a:hover{{background:rgba(255,255,255,.82)!important}}}}
.stApp .stButton [data-testid="stBaseButton-primary"],.stApp [data-testid="stBaseButton-primaryFormSubmit"]{{
  box-shadow:inset 0 1px 1px rgba(255,255,255,.4),inset 0 -1px 1px rgba(255,255,255,.18),0 1px 2px rgba(31,16,77,.18),0 10px 22px -12px rgba(90,52,196,.7)!important}}
{D} .stApp .stButton [data-testid="stBaseButton-secondary"],{D} .stApp .stLinkButton a,{D} .stApp .stFormSubmitButton [data-testid="stBaseButton-secondaryFormSubmit"],{D} .stApp [data-testid="stPopover"] [data-testid="stBaseButton-secondary"]{{
  background:rgba(255,255,255,.04)!important;background-blend-mode:luminosity;border-color:rgba(255,255,255,.1)!important;box-shadow:inset 0 1px 1px rgba(255,255,255,.14),inset 0 -1px 1px rgba(255,255,255,.06),0 1px 2px rgba(0,0,0,.3)!important}}
@media (hover:hover){{{D} .stApp .stButton [data-testid="stBaseButton-secondary"]:hover,{D} .stApp .stLinkButton a:hover{{background:rgba(255,255,255,.08)!important}}}}

/* الزر الشفاف اللي فوق كل بطاقة (يفتحها): بدون زجاج، وإلا يلغي ضبابية البطاقة تحته */
.stApp [class*="st-key-open-"] .stButton button{{-webkit-backdrop-filter:none!important;backdrop-filter:none!important;background:transparent!important;box-shadow:none!important;transition:none!important}}

/* ---- التصنيفات: حبوب زجاج، والمختار بنفسجي ---- */
.stApp [class*="st-key-chips"] .stButton [data-testid="stBaseButton-secondary"]{{border-radius:999px!important}}

/* ---- الواجهة البنفسجية: صندوق الأرقام وزر «لم تجد ما تريد؟» زجاج (الثاني أقوى) ---- */
.stApp .glass{{background:rgba(255,255,255,.035)!important;background-blend-mode:luminosity;-webkit-backdrop-filter:blur(4px);backdrop-filter:blur(4px);
  box-shadow:inset 0 1px 1px rgba(255,255,255,.1)!important;overflow:hidden}}
.stApp [class*="st-key-ghost"] .stButton button{{background:rgba(255,255,255,.04)!important;-webkit-backdrop-filter:blur(50px);backdrop-filter:blur(50px);border:0!important;border-radius:999px!important;
  box-shadow:4px 4px 4px rgba(0,0,0,.05),inset 0 1px 1px rgba(255,255,255,.3),inset 0 -1px 1px rgba(255,255,255,.18),inset 0 0 0 1px rgba(255,255,255,.14)!important}}
@media (hover:hover){{.stApp [class*="st-key-ghost"] .stButton button:hover{{background:rgba(255,255,255,.1)!important}}}}
.stApp [class*="st-key-teal"] .stButton button{{border-radius:999px!important}}

/* ---- القائمة الجانبية ---- */
.stApp .st-key-sbnav{{-webkit-backdrop-filter:blur(22px) saturate(170%)!important;backdrop-filter:blur(22px) saturate(170%)!important}}

/* ---- الحركة: العنوان يطلع من الضبابية كلمة كلمة، وبعده الوصف والأزرار والأرقام (مرة وحدة في الزيارة) ---- */
@keyframes lg-word{{0%{{filter:blur(10px);opacity:0;transform:translateY(.55em)}}50%{{filter:blur(5px);opacity:.5;transform:translateY(-.06em)}}100%{{filter:blur(0);opacity:1;transform:none}}}}
@keyframes lg-rise{{from{{filter:blur(10px);opacity:0;transform:translateY(18px)}}to{{filter:blur(0);opacity:1;transform:none}}}}
@keyframes lg-in{{from{{filter:blur(6px);opacity:0;transform:translateY(10px)}}to{{filter:blur(0);opacity:1;transform:none}}}}
.st-key-hero h1 .w{{display:inline-block}}
html:not(.lg-seen) .st-key-hero h1 .w{{animation:lg-word .7s ease-out backwards;animation-delay:calc(var(--i) * 100ms)}}
html:not(.lg-seen) .st-key-hero .sub{{animation:lg-rise .8s ease-out .8s backwards}}
html:not(.lg-seen) .st-key-hero [class*="st-key-teal"]{{animation:lg-rise .8s ease-out 1.1s backwards}}
html:not(.lg-seen) .st-key-hero [class*="st-key-ghost"]{{animation:lg-rise .8s ease-out 1.2s backwards}}
html:not(.lg-seen) .st-key-hero .gwrap{{animation:lg-rise .9s ease-out 1.3s backwards}}
/* كل صفحة: عنوانها والبطاقات تطلع بهدوء، والبطاقات بالتتابع */
.stApp .station .in{{animation:lg-in .55s var(--lg-ease) backwards}}
{CARD}{{animation:lg-in .55s var(--lg-ease) backwards}}
[data-testid="stColumn"]:nth-child(2) {CARD.replace('.stApp ', '')}{{animation-delay:70ms}}
[data-testid="stColumn"]:nth-child(3) {CARD.replace('.stApp ', '')}{{animation-delay:140ms}}
[data-testid="stColumn"]:nth-child(4) {CARD.replace('.stApp ', '')}{{animation-delay:210ms}}
html{{scroll-behavior:smooth}}
@media (prefers-reduced-motion:reduce){{
  html:not(.lg-seen) .st-key-hero :is(h1 .w,.sub,[class*="st-key-teal"],[class*="st-key-ghost"],.gwrap),.stApp .station .in,{CARD}{{animation:none!important}}
  {CARD}{{transition:none!important}}html{{scroll-behavior:auto}}}}

/* ===== أقوى: ألوان ورا الزجاج عشان يبين، وشفافية وحافة أوضح ===== */
/* بقع الخلفية في الفاتح: ألوان أغمق وأكبر (بنفسجي، فيروزي، وردي خفيف) */
#ist-bgl .a1{{background:radial-gradient(closest-side,rgba(110,72,224,.62),rgba(110,72,224,.24) 55%,rgba(110,72,224,0))!important}}
#ist-bgl .a2{{background:radial-gradient(closest-side,rgba(40,206,192,.6),rgba(40,206,192,.22) 55%,rgba(40,206,192,0))!important}}
#ist-bgl .a3{{background:radial-gradient(closest-side,rgba(236,120,200,.42),rgba(236,120,200,.16) 55%,rgba(236,120,200,0))!important}}
#ist-bgl .a-dots{{opacity:.5}}
/* إضاءة النقاط حول الماوس تبين حادة من ورا الزجاج، فنطفيها */
#ist-bgl .a-spot{{display:none!important}}
/* البطاقات والصناديق: زجاج حقيقي */
:is({CARD},{PANEL}){{background:linear-gradient(180deg,rgba(255,255,255,.5),rgba(255,255,255,.26))!important;
  -webkit-backdrop-filter:blur(26px) saturate(190%)!important;backdrop-filter:blur(26px) saturate(190%)!important;
  box-shadow:0 0 0 1px rgba(255,255,255,.55),0 18px 40px -22px rgba(52,24,140,.45),inset 0 1px 2px rgba(255,255,255,1),inset 0 -12px 24px -18px rgba(124,92,240,.25)!important}}
:is({CARD},{PANEL})::after{{padding:1.6px!important}}
{CARD}:hover{{box-shadow:0 0 0 1px rgba(255,255,255,.55),0 18px 40px -22px rgba(52,24,140,.45),inset 0 1px 2px rgba(255,255,255,1),inset 0 -12px 24px -18px rgba(124,92,240,.25)!important}}
{D} {CARD}:hover{{box-shadow:0 0 0 1px rgba(255,255,255,.06),0 22px 44px -24px rgba(0,0,0,.85),inset 0 1px 1px rgba(255,255,255,.22)!important}}
{D} :is({CARD},{PANEL}){{background:linear-gradient(180deg,rgba(255,255,255,.075),rgba(255,255,255,.025))!important;
  -webkit-backdrop-filter:blur(22px) saturate(150%)!important;backdrop-filter:blur(22px) saturate(150%)!important;
  box-shadow:0 0 0 1px rgba(255,255,255,.06),0 22px 44px -24px rgba(0,0,0,.85),inset 0 1px 1px rgba(255,255,255,.22)!important}}
{D}{{--lg-edge:linear-gradient(180deg,rgba(255,255,255,.6) 0%,rgba(255,255,255,.2) 20%,rgba(255,255,255,0) 40%,rgba(255,255,255,0) 60%,rgba(255,255,255,.16) 80%,rgba(255,255,255,.45) 100%)!important}}
/* صورة البطاقة: نخليها شفافة شوي بعد عشان الزجاج يبين حولها */
{CARD} .pic{{background:rgba(255,255,255,.35)!important}}
{D} {CARD} .pic{{background:rgba(255,255,255,.04)!important}}
/* الخانات */
{INPUTS}{{background:rgba(255,255,255,.42)!important;-webkit-backdrop-filter:blur(18px) saturate(190%)!important;backdrop-filter:blur(18px) saturate(190%)!important;
  border-color:rgba(255,255,255,.7)!important;box-shadow:inset 0 1px 2px rgba(255,255,255,1),0 6px 16px -10px rgba(52,24,140,.35)!important}}
{D} {INPUTS}{{background:rgba(255,255,255,.06)!important;border-color:rgba(255,255,255,.12)!important;box-shadow:inset 0 1px 1px rgba(255,255,255,.18)!important}}
/* الواجهة البنفسجية: بقعة ضوء ورا صندوق الأرقام، والصندوق زجاج أوضح */
.stApp .gwrap::before{{content:"";position:absolute;z-index:0;width:72%;aspect-ratio:1;inset-inline-start:-6%;top:-38%;border-radius:50%;pointer-events:none;
  background:radial-gradient(closest-side,rgba(87,227,216,.5),rgba(87,227,216,.14) 60%,transparent);filter:blur(6px);animation:lg-orb 14s ease-in-out infinite}}
.stApp .gwrap::after{{content:"";position:absolute;z-index:0;width:46%;aspect-ratio:1;inset-inline-end:2%;bottom:-36%;border-radius:50%;pointer-events:none;
  background:radial-gradient(closest-side,rgba(255,140,214,.45),rgba(255,140,214,.12) 60%,transparent);filter:blur(6px);animation:lg-orb 18s ease-in-out -6s infinite reverse}}
@keyframes lg-orb{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(18px,14px) scale(1.08)}}}}
.stApp .glass{{background:linear-gradient(180deg,rgba(255,255,255,.14),rgba(255,255,255,.04)),rgba(30,10,92,.34)!important;-webkit-backdrop-filter:blur(22px) saturate(160%)!important;backdrop-filter:blur(22px) saturate(160%)!important;
  box-shadow:0 20px 40px -20px rgba(16,6,48,.55),inset 0 1px 1px rgba(255,255,255,.35)!important}}
.stApp .glass::after{{background:linear-gradient(180deg,rgba(255,255,255,.85) 0%,rgba(255,255,255,.3) 20%,rgba(255,255,255,0) 40%,rgba(255,255,255,0) 60%,rgba(255,255,255,.3) 80%,rgba(255,255,255,.7) 100%)!important}}
.stApp [class*="st-key-ghost"] .stButton button{{background:rgba(255,255,255,.12)!important;-webkit-backdrop-filter:blur(20px)!important;backdrop-filter:blur(20px)!important}}
@media (prefers-reduced-motion:reduce){{.stApp .gwrap::before,.stApp .gwrap::after{{animation:none}}}}
</style>"""

JS = """
(function () {
  if (window.__lg) return; window.__lg = 1;
  var R = document.documentElement, seen = false;
  try { seen = sessionStorage.getItem('lg-intro') === '1'; } catch (e) {}
  if (seen) { R.classList.add('lg-seen'); return; }
  var mo = new MutationObserver(check);
  function check() {
    if (!document.querySelector('.st-key-hero h1 .w')) return;
    mo.disconnect();
    setTimeout(function () { try { sessionStorage.setItem('lg-intro', '1'); } catch (e) {} R.classList.add('lg-seen'); }, 2400);
  }
  mo.observe(document.body, { childList: true, subtree: true });
  check();
})();
"""


def inject():
    ui.md(CSS)
    st.html(f"<script>{JS}</script>", unsafe_allow_javascript=True)


def words(text):
    """العنوان كلمة كلمة (الكلمة كاملة، ما نقسم العربي حروف) عشان يطلع من الضبابية بالتتابع."""
    return " ".join(f'<span class="w" style="--i:{k}">{ui.esc(w)}</span>' for k, w in enumerate(str(text).split()))
