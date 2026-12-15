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
/* ---- صورة الغرض: لون واحد هادئ في كل مكان (البطاقة، «مقترح لك»، صفحة الغرض، الطلبات، لوحة الحالة، المحادثات) ---- */
.stApp :is([class*="st-key-card-"] .card-in .pic,.fyc .pic,.bigpic,.rqpic){background:linear-gradient(160deg,#f4f1ff,#ece7fb)!important;color:var(--v5)!important}
DK .stApp :is([class*="st-key-card-"] .card-in .pic,.fyc .pic,.bigpic,.rqpic){background:linear-gradient(160deg,#261d4a,#1e1740)!important;color:#b9a5ff!important}
.stApp [class*="st-key-card-"] .card-in .meta{color:var(--mut)!important}
.stApp [class*="st-key-card-"] .card-in .meta::before{display:none!important}

/* صاحب الغرض والمسافة: سطر واحد، الاسم ينقص بـ… لو طويل */
.stApp .card-in p.own{display:flex!important;align-items:center;gap:6px;white-space:nowrap;min-width:0;-webkit-line-clamp:unset;overflow:hidden;margin:0}
.card-in .own .ava{flex:none}
.card-in .own .nm{overflow:hidden;text-overflow:ellipsis;min-width:0;flex:0 1 auto}
.card-in .own .dst{flex:none;color:var(--faint);font-size:.92em}
.card-in .own .dst::before{content:"·";margin-inline-end:6px}
.card-in .cfoot{margin-top:auto;padding-top:8px;display:flex}
.card-in .cfoot .pill{font-size:13px!important;padding:2px 9px!important}

/* المسافة فوق الصورة تحت */
.card-in .pic .pdst{position:absolute;bottom:8px;inset-inline-end:8px;z-index:2;background:rgba(255,255,255,.94);color:var(--v9);
  border-radius:999px;padding:2px 9px;font-size:13px;font-weight:600;box-shadow:0 0 0 1px var(--hair);white-space:nowrap}
DK .card-in .pic .pdst{background:rgba(25,19,49,.9);color:#e4dcff}

/* الحالة فوق الصورة: تلتف لسطرين بدل ما تنقص («عند مستعير حتى 17 ديسمبر» على الجوال) */
.card-in .pic .cstat{position:absolute;top:10px;inset-inline-start:10px;z-index:2;background:rgba(255,255,255,.95)!important;
  box-shadow:0 0 0 1px var(--hair);font-size:13px!important;padding:3px 10px!important;
  max-width:calc(100% - 20px);white-space:normal;line-height:1.35;text-align:start}
DK .card-in .pic .cstat{background:rgba(25,19,49,.92)!important}

/* «مقترح لك» أصغر شوي على الجوال */
@media (max-width:640px){.fyc .pic{aspect-ratio:16/9!important}}
.cb h3{min-height:0!important}

/* ---- مساحات: 20 بين العناصر، و64 بين الأقسام (الجوال 16 و32). فوق العنوان مسافة أكبر من تحته ---- */
@media (max-width:640px){:root{--gap:16px;--sec:32px}}
.stApp [class*="st-key-page-"]{gap:var(--gap)!important}
/* الصفحات اللي تبدأ بعنوان (بدون الواجهة البنفسجية): مسافة تحت الشريط العلوي */
.stApp [class*="st-key-page-"]:not(:has(.st-key-hero,.station)){padding-top:calc(var(--sec) / 2)}
/* بعد الواجهة البنفسجية، وبعد البحث والتصنيفات (قبل الأغراض) */
.stApp [data-testid="stLayoutWrapper"]:has(>.st-key-hero),.stApp [class*="st-key-page-"]>[data-testid="stElementContainer"]:has(.station){margin-bottom:calc(var(--sec) * .75 - var(--gap))}
.stApp [data-testid="stLayoutWrapper"]:has(>.st-key-filterbox){margin-bottom:calc(var(--sec) / 2 - var(--gap))}
/* بداية قسم جديد: «مقترح لك»، عناوين الأقسام، «كيف تعمل»، «سيرة الغرض» */
.stApp [data-testid="stLayoutWrapper"]:has(>.st-key-box-foryou){margin-block:calc(var(--sec) / 2 - var(--gap)) calc(var(--sec) * .75 - var(--gap))}
.stApp [class*="st-key-page-"]>[data-testid="stElementContainer"]:has(>.stMarkdown .sech){margin-top:calc(var(--sec) - var(--gap))}
.stApp .story{margin-top:calc(var(--sec) - var(--gap))!important;gap:24px!important}
.stApp .story-h{margin-top:0!important}.stApp .story-h~.story-h{margin-top:calc(var(--sec) - 24px)!important}
.stApp .sirahead{margin-top:calc(var(--sec) - var(--gap))!important}
.cb{padding:16px 20px 20px!important;gap:6px!important}
[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] [class*="st-key-card-g-"],>[data-testid="stColumn"] [class*="st-key-card-me-"]){gap:20px!important;row-gap:20px!important}
@media (max-width:640px){
  [data-testid="stMainBlockContainer"]>div>[data-testid="stVerticalBlock"]{gap:24px!important}
  [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-g-"],>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-me-"]){gap:14px!important}
  [data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-g-"],>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-me-"])>[data-testid="stColumn"]{flex:1 1 calc(50% - 7px)!important;min-width:calc(50% - 7px)!important;max-width:calc(50% - 7px)!important;width:calc(50% - 7px)!important}
  :is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .cb{padding:12px 12px 14px!important}
  .card-in .own{font-size:13px!important}
}

/* ---- الخلفية الفاتحة: النقاط في الأطراف، والوسط ساده ---- */
#ist-bgl .a-dots{-webkit-mask:radial-gradient(70% 60% at 50% 50%,transparent 40%,rgba(0,0,0,.35) 75%,#000)!important;
  mask:radial-gradient(70% 60% at 50% 50%,transparent 40%,rgba(0,0,0,.35) 75%,#000)!important}
#ist-bgl .a-blob{opacity:.6}

/* ---- أقسام «حسابي» ---- */
.st-key-me-tabs{margin-top:-6px}
.stApp [class*="st-key-mebox-"]{background:var(--surf,#fff);border-radius:var(--r-m);padding:24px;box-shadow:var(--sh)}
@media (max-width:640px){.stApp [class*="st-key-mebox-"]{padding:20px}}
.stApp [data-testid="stExpander"] details{border-radius:var(--r-m)}
</style>""".replace("DK", D)


def inject():
    st.markdown(CSS, unsafe_allow_html=True)
