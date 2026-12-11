"""تهدئة الشكل (النسخة 1.0): أقل زحمة ومساحات أوسع.

- البطاقات بلون واحد هادئ بدل لون لكل تصنيف، وصاحب الغرض والمسافة بسطر واحد.
- الحالة («محجوز» أو «عند مستعير») فوق الصورة بس لما الغرض مو متاح.
- مسافة أكبر بين الأقسام وبين البطاقات.
- نقاط الخلفية تبان في أطراف الصفحة، وورا المحتوى ساده.

ينادى من ui.inject بعد CSS الأساسي، فقواعده تغلب اللي قبلها.
"""
import streamlit as st

D = 'html[data-theme="dark"]'

CSS = """<style>
/* ---- البطاقة: لون واحد ---- */
.stApp [class*="st-key-card-"] .card-in .pic{background:linear-gradient(160deg,#f4f1ff,#ece7fb)!important;color:var(--v5)!important}
DK .stApp [class*="st-key-card-"] .card-in .pic{background:linear-gradient(160deg,#261d4a,#1e1740)!important;color:#b9a5ff!important}
.stApp [class*="st-key-card-"] .card-in .meta{color:var(--mut)!important}
.stApp [class*="st-key-card-"] .card-in .meta::before{display:none!important}
@media (hover:hover){.stApp [class*="st-key-card-"]:hover{border-color:var(--l200)!important}}

/* صاحب الغرض والمسافة: سطر واحد، الاسم ينقص بـ… لو طويل */
.stApp .card-in p.own{display:flex!important;align-items:center;gap:6px;white-space:nowrap;min-width:0;-webkit-line-clamp:unset;overflow:hidden;margin:0}
.card-in .own .ava{flex:none}
.card-in .own .nm{overflow:hidden;text-overflow:ellipsis;min-width:0;flex:0 1 auto}
.card-in .own .dst{flex:none;color:var(--faint);font-size:.92em}
.card-in .own .dst::before{content:"·";margin-inline-end:6px}
.card-in .cfoot{margin-top:auto;padding-top:8px;display:flex}
.card-in .cfoot .pill{font-size:12px!important;padding:2px 9px!important}

/* المسافة فوق الصورة تحت */
.card-in .pic .pdst{position:absolute;bottom:8px;inset-inline-end:8px;z-index:2;background:rgba(255,255,255,.94);color:var(--v9);
  border-radius:999px;padding:2px 9px;font-size:12px;font-weight:700;box-shadow:0 2px 8px rgba(42,19,97,.16);white-space:nowrap}
DK .card-in .pic .pdst{background:rgba(25,19,49,.9);color:#e4dcff}

/* الحالة فوق الصورة */
.card-in .pic .cstat{position:absolute;top:10px;inset-inline-start:10px;z-index:2;background:rgba(255,255,255,.95)!important;
  box-shadow:0 6px 14px -6px rgba(42,19,97,.4);font-size:12px!important;padding:3px 10px!important}
DK .card-in .pic .cstat{background:rgba(25,19,49,.92)!important}

/* «مقترح لك» أصغر شوي على الجوال */
@media (max-width:640px){.fyc .pic{aspect-ratio:16/9!important}}
.cb h3{min-height:0!important}

/* ---- مساحات ---- */
[data-testid="stMainBlockContainer"]>div>[data-testid="stVerticalBlock"]{gap:28px!important}
.cb{padding:14px 15px 16px!important;gap:6px!important}
[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] [class*="st-key-card-g-"],>[data-testid="stColumn"] [class*="st-key-card-me-"]){gap:20px!important;row-gap:20px!important}
@media (max-width:640px){
  [data-testid="stMainBlockContainer"]>div>[data-testid="stVerticalBlock"]{gap:24px!important}
  [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-g-"],>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-me-"]){gap:14px!important}
  [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-g-"],>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-me-"])>[data-testid="stColumn"]{flex:1 1 calc(50% - 7px)!important;min-width:calc(50% - 7px)!important;max-width:calc(50% - 7px)!important;width:calc(50% - 7px)!important}
  :is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .cb{padding:11px 12px 13px!important}
  .card-in .own{font-size:13px!important}
}

/* ---- الخلفية الفاتحة: النقاط في الأطراف، والوسط ساده ---- */
#ist-bgl .a-dots{-webkit-mask:radial-gradient(70% 60% at 50% 50%,transparent 40%,rgba(0,0,0,.35) 75%,#000)!important;
  mask:radial-gradient(70% 60% at 50% 50%,transparent 40%,rgba(0,0,0,.35) 75%,#000)!important}
#ist-bgl .a-blob{opacity:.6}

/* ---- أقسام «حسابي» ---- */
.st-key-me-tabs{margin-top:-6px}
.stApp [class*="st-key-mebox-"]{background:var(--surf,#fff);border-radius:18px;padding:20px 22px;box-shadow:0 0 0 1px var(--hair,rgba(42,19,97,.08)),var(--sh)}
@media (max-width:640px){.stApp [class*="st-key-mebox-"]{padding:16px}}
.stApp [data-testid="stExpander"] details{border-radius:14px}
</style>""".replace("DK", D)


def inject():
    st.markdown(CSS, unsafe_allow_html=True)
