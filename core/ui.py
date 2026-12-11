"""تصميم «استعارة» بنظام MSA، منقول من نسخة HTML كما هو: نفس الألوان والخط والمسافات والبطاقات.

Streamlit يرسم الأزرار والحقول بشكله الخاص، فهنا CSS يخليها تطابق نسخة HTML.
"""
import base64
import html
import io
import urllib.parse
from contextlib import contextmanager
from functools import lru_cache

import streamlit as st
from PIL import Image

from core import store

ICON = {
    "tools": '<rect x="8" y="18" width="34" height="14" rx="4"/><path d="M42 25h14"/><path d="M18 32l-4 20h11l3-20"/><path d="M26 18v-6"/>',
    "ladders": '<path d="M20 6L13 58M44 6l7 52M18.6 17h26.8M17 30h30M15.4 43h33.2"/>',
    "events": '<rect x="6" y="18" width="52" height="7" rx="2"/><path d="M14 25l8 28M50 25l-8 28M20 40h24"/>',
    "camping": '<path d="M6 52L32 12l26 40z"/><path d="M25 52l7-16 7 16"/><path d="M2 52h60"/>',
    "kids": '<path d="M14 30a18 18 0 0 1 18-18v18z"/><path d="M14 30h34l-4 12H20z"/><path d="M48 30l6-14"/><circle cx="21" cy="50" r="5"/><circle cx="43" cy="50" r="5"/>',
    "medical": '<rect x="8" y="8" width="48" height="48" rx="12"/><path d="M32 20v24M20 32h24"/>',
    "study": '<rect x="14" y="16" width="36" height="40" rx="10"/><path d="M24 16v-4a8 8 0 0 1 16 0v4"/><rect x="22" y="34" width="20" height="12" rx="3"/>',
    "office": '<rect x="14" y="8" width="36" height="48" rx="4"/><path d="M22 20h20M22 30h20M22 40h12"/>',
    "books": '<path d="M6 14h20a6 6 0 0 1 6 6v34a5 5 0 0 0-5-5H6z"/><path d="M58 14H38a6 6 0 0 0-6 6v34a5 5 0 0 1 5-5h21z"/>',
    "electronics": '<rect x="12" y="14" width="40" height="28" rx="3"/><path d="M4 50h56l-4-8H8z"/>',
    "kitchen": '<path d="M10 26h44v18a10 10 0 0 1-10 10H20a10 10 0 0 1-10-10z"/><path d="M4 30h6M54 30h6M24 26v-6h16v6"/>',
    "travel": '<rect x="10" y="20" width="44" height="34" rx="5"/><path d="M24 20v-8h16v8M22 20v34M42 20v34"/>',
    "sports": '<circle cx="32" cy="32" r="24"/><path d="M8 32h48M32 8c-10 12-10 36 0 48M32 8c10 12 10 36 0 48"/>',
    "garden": '<path d="M32 56V28"/><path d="M32 34c-14 0-20-10-20-20 12 0 20 6 20 20z"/><path d="M32 28c0-12 8-18 20-18 0 10-6 18-20 18z"/><path d="M18 56h28"/>',
    "cleaning": '<path d="M22 24h20v30a4 4 0 0 1-4 4H26a4 4 0 0 1-4-4z"/><path d="M26 24v-8h12v8M38 16h10l-4 6"/>',
    "car": '<path d="M8 40l6-16h36l6 16v10H8z"/><circle cx="20" cy="50" r="5"/><circle cx="44" cy="50" r="5"/><path d="M8 40h48"/>',
    "other": '<rect x="10" y="22" width="44" height="30" rx="3"/><path d="M10 22l8-10h28l8 10M32 22v10"/>',
}

# لون هادي لكل نوع: (خلفية فاتحة، لون الرسمة). كلها من نفس عائلة البنفسجي والفيروزي، والرسمة غامقة كفاية تنقرا على الخلفية.
TONES = {
    "tools": ("#ece7fc", "#4f29b7"),        # بنفسجي
    "office": ("#e8e8f8", "#3f3d9e"),       # نيلي
    "study": ("#e4edfb", "#2457b5"),        # أزرق
    "electronics": ("#dff3f8", "#0a6a85"),  # سماوي
    "travel": ("#e4f9f6", "#137a6f"),       # فيروزي
    "cleaning": ("#e1f6ee", "#0f7157"),     # نعناعي
    "garden": ("#e6f4e6", "#2e7d32"),       # أخضر
    "sports": ("#eef5dc", "#557a12"),       # ليموني
    "camping": ("#f6f0d6", "#7a6210"),      # زيتي
    "ladders": ("#fdf0d5", "#8a5300"),      # كهرماني
    "kitchen": ("#fdebdc", "#a64a0b"),      # برتقالي
    "books": ("#f9e6df", "#8f3a1f"),        # طوبي
    "medical": ("#fdebeb", "#b3261e"),      # أحمر
    "events": ("#fde8f1", "#8c1d4f"),       # وردي
    "kids": ("#f5e6fb", "#82259e"),         # فوشي
    "car": ("#e9ecf2", "#44506a"),          # رمادي مزرق
    "other": ("#e7e5ee", "#4f29b7"),        # نفس الشكل القديم
}


def cat_tone(cat):
    """(لون الخلفية، لون الرسمة) للنوع."""
    return TONES.get(cat, TONES["other"])


TERMS = {
    "rahn": ("قيمة الضمان", "مبلغ يحدده صاحب الغرض، ولا يُدفع عند الاستلام. يدفعه المستعير لصاحب الغرض فقط إذا لم يرجع الغرض سليماً (ضاع أو رجع فيه ضرر)."),
    "code": ("رمز التسليم", "أربعة أرقام يعطيها المعير للمستعير عند تسليم الغرض. عندما يكتبها المستعير في الموقع، نتأكد أن التسليم تم فعلاً."),
    "retcode": ("رمز الإرجاع", "فكرة رمز التسليم نفسها بالعكس: يعطيه المستعير للمعير عند إرجاع الغرض."),
    "sira": ("سيرة الغرض", "سجل كل مرة استُعير فيها الغرض: من استعاره، ومتى، وصوره عند الاستلام وعند الإرجاع."),
    "mizan": ("عدّاد التوفير", "حساب المال الذي وفّره الحي. لا نحسب الاستعارة إلا إذا قال المستعير إنه كان سيشتري الغرض."),
    "anon": ("اطلب بدون حرج", "تنشر حاجتك للحي بدون اسمك. من عنده الغرض يعرضه عليك، ولا يظهر اسمك إلا لمن تقبل عرضه."),
    "place": ("نقطة التسليم", "المكان الذي تسلّم وتستلم فيه: عند البيت، أو مكان عام مثل المسجد والبقالة، أو نقطة تحددها بدقة على الخريطة."),
    "aud": ("من يرى الغرض", "يختار صاحب الغرض: يراه الجميع، أو النساء فقط، أو الرجال فقط. ومن لا يراه لا يستطيع طلبه."),
    "women": ("نساء فقط", "إذا فعّلتِه، ترين أغراض النساء وطلباتهن فقط، وتُعرض أغراضك الجديدة للنساء تلقائياً."),
    "clean": ("نظيف", "في آخر مرة رجع فيها الغرض، تأكد المعير أنه نظيف قبل أن يعرضه مرة أخرى."),
    "verified": ("الحي المؤكَّد", "اخترت حيّك من الخريطة وأكّدته. توثيق السكن عبر نفاذ أو العنوان الوطني خطة مستقبلية."),
    "simple": ("الوضع المبسط", "خط أكبر وصفحات أقل، ورقم تتصل عليه إذا أردت أن يطلب أحد عنك. مناسب لكبار السن."),
    "board": ("لوحة الحالة", "كل أغراض الحي في ثلاث خانات: متاح، ومحجوز ينتظر التسليم، وتم التسليم وهو عند المستعير."),
}

# عرض الصفحة: نفس .wrap في نسخة HTML (1180px والهامش 4vw)
PADX = "max(calc(50vw - 590px + 4vw), max(4vw, 16px))"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;700&family=IBM+Plex+Sans+Arabic:wght@400;700&display=swap');
:root{--v6:#4f29b7;--v5:#5a34c4;--v4:#6b47d6;--v7:#3b1c8c;--v9:#2a1361;--l50:#f1eeff;--l100:#e2dcfa;--l200:#d9d0f5;--tint:#e7e5ee;--t4:#57e3d8;--t2:#9fe6dc;--t1:#c9f7ef;--t05:#e4f9f6;--t7:#137a6f;--t9:#0f4f48;--r1:#fdebeb;--r2:#f2b8b5;--r7:#b3261e;--r9:#5a1f1b;--o1:#fbeadc;--o7:#8a4314;--ink:#1f1a33;--body:#2d2840;--mut:#5e5975;--faint:#6e6987;--page:#f3f3f3;--line:#d9d6e4;--s1:#5a34c4;--s2:#0f9a90;--s3:#d46f2c;--s4:#3a7bd5;--sh:0 2px 11px rgba(40,20,90,.08);--sans:"IBM Plex Sans Arabic","IBM Plex Sans",system-ui,sans-serif;--mono:"IBM Plex Mono",ui-monospace,monospace;--padx:PADX}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:var(--page)!important}
.stApp{direction:rtl;color:var(--body);font-family:var(--sans)}
.stApp p,.stApp label,.stApp input,.stApp textarea,.stApp button,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp li,.stApp td,.stApp th,.stApp dt,.stApp dd,.stApp b{font-family:var(--sans)!important}
.stApp p{font-size:16px;line-height:1.6;margin:0}
[data-testid="stElementContainer"]:has(> div > div > style),[data-testid="stElementContainer"]:has(style:only-child){display:none!important}
header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stStatusWidget"]{display:none!important}
[data-testid="stMainBlockContainer"]{max-width:none!important;padding:0 var(--padx) 56px!important}
[data-testid="stMainBlockContainer"]>div>[data-testid="stVerticalBlock"]{gap:16px}
[data-testid="stMarkdownContainer"]{text-align:right;margin-bottom:0!important}
[data-testid="stMarkdown"],.stMarkdown{margin-bottom:0!important}
.station{margin-top:-16px}
iframe{direction:ltr}
h1,h2,h3,h4{color:var(--ink)!important;font-weight:700!important;margin:0!important;padding:0!important;line-height:1.2!important;text-wrap:balance}
h1{font-size:clamp(26px,4vw,36px)!important}h2{font-size:22px!important}h3{font-size:18px!important}
[data-testid="stHeaderActionElements"],[data-testid="stHeadingWithActionElements"] a{display:none!important}
a{color:var(--v6)}
/* ---- الشريط العلوي والتبويبات ---- */
.st-key-topbar{background:var(--v7);width:calc(100% + 2 * var(--padx))!important;max-width:none!important;flex:none!important;margin-inline:calc(-1 * var(--padx))!important;padding:8px var(--padx);min-height:60px;align-items:center!important;gap:8px 14px!important;flex-wrap:wrap}
.topin{display:flex;align-items:center;gap:8px 14px;flex-wrap:wrap}
.mark{font:700 24px/1 var(--sans);color:#fff;display:inline-flex;align-items:baseline;gap:3px}
.mark i{width:8px;height:8px;border-radius:2px;background:var(--t4);display:inline-block}
.mark.big{font-size:48px}.mark.big i{width:14px;height:14px;border-radius:3px}
.hood{font-size:14px;color:var(--t1);font-weight:700;display:inline-flex;gap:6px;align-items:center}
.vbadge{font-size:12px;background:rgba(87,227,216,.18);color:var(--t1);border-radius:999px;padding:1px 8px}
.st-key-topbar .swl p{color:var(--l100)!important;font-size:14px}
.st-key-topbar [data-testid="stSelectbox"]{width:190px}
.st-key-topbar [data-testid="stSelectbox"] [role="group"]{background:var(--v6)!important;border-color:rgba(255,255,255,.35)!important;min-height:38px}
.st-key-topbar [data-testid="stSelectbox"] input{color:#fff!important;-webkit-text-fill-color:#fff}
.st-key-topbar [data-testid="stSelectbox"] svg{fill:#fff!important;color:#fff!important}
.st-key-navbar{position:sticky;top:0;z-index:20;background:#fff;border-bottom:1px solid var(--line);width:calc(100% + 2 * var(--padx))!important;max-width:none!important;flex:none!important;margin-inline:calc(-1 * var(--padx))!important;margin-top:-16px;padding:0 var(--padx);gap:2px!important;flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:none}
.st-key-navbar [data-testid="stElementContainer"]{width:auto!important;flex:none}
.stApp .st-key-navbar .stButton button{background:none!important;border:0!important;border-bottom:3px solid transparent!important;border-radius:0!important;min-height:52px!important;padding:0 13px!important;color:var(--mut)!important;box-shadow:none!important}
.stApp .st-key-navbar .stButton button p{font-weight:700!important;color:inherit!important;font-size:16px!important;text-decoration:none!important}
.stApp .st-key-navbar [class*="st-key-navon"] .stButton button{color:var(--v6)!important;border-bottom-color:var(--v6)!important}
/* ---- الشريط البنفسجي (المحطة) ---- */
.station,.st-key-hero{background:var(--v6);color:var(--l100);position:relative;overflow:hidden;width:calc(100% + 2 * var(--padx))!important;max-width:none!important;flex:none!important;margin-inline:calc(-1 * var(--padx))!important;padding:clamp(28px,5vw,56px) var(--padx)!important}
.station.slim{padding-block:clamp(22px,4vw,40px)!important}
.station h1,.st-key-hero h1{color:#fff!important}
.station .in{position:relative;z-index:1}
.sub,.sub p{color:var(--l100)!important;font-size:17px!important;max-width:60ch;margin-top:10px!important}
.st-key-hero{gap:32px!important;margin-top:-16px}
.st-key-hero>[data-testid="stHorizontalBlock"]{position:relative;z-index:1;align-items:center}
.gwrap{position:relative}
.tq{position:absolute;width:56px;height:56px;border-radius:7px;background:var(--t4);top:-18px;left:-14px}
.glass{position:relative;z-index:1;border-radius:24px;padding:24px;background:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,0) 45%),rgba(42,19,97,.4);-webkit-backdrop-filter:blur(24px) saturate(140%);backdrop-filter:blur(24px) saturate(140%);box-shadow:0 24px 64px rgba(16,6,48,.45),inset 0 1px 0 rgba(255,255,255,.45);color:var(--l100)}
.glass::before{content:"";position:absolute;inset:0;border-radius:inherit;padding:1px;background:linear-gradient(135deg,rgba(255,255,255,.85),rgba(255,255,255,.22) 40%,rgba(255,255,255,.08) 70%,rgba(255,255,255,.45));-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude;pointer-events:none}
.glass .lbl{color:var(--t4);font-weight:700;font-size:14px}
.gstats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:12px}
.gstats b{display:block;color:#fff;font-size:clamp(28px,4vw,40px);line-height:1.05}
.gstats span{font-size:14px}
.gnote{display:block;margin-top:12px;font-size:13px;color:var(--l100)}
.px{position:absolute;left:max(4vw,16px);bottom:0;width:90px;height:60px;pointer-events:none;z-index:0}
.px i{position:absolute;border-radius:3px;background:var(--v5)}
.px i:nth-child(1){width:24px;height:24px;left:0;bottom:0}.px i:nth-child(2){width:16px;height:16px;left:28px;bottom:0;background:var(--v4)}
.px i:nth-child(3){width:16px;height:16px;left:0;bottom:28px;background:var(--v4)}.px i:nth-child(4){width:10px;height:10px;left:48px;bottom:20px;background:var(--t4)}
.st-key-hero [data-testid="stElementContainer"]:has(.px){position:absolute!important;inset:auto auto 0 0;width:0!important}
.prof{display:flex;flex-wrap:wrap;gap:18px;align-items:center;position:relative;z-index:1}
.avatar{width:68px;height:68px;border-radius:12px;background:var(--t4);color:var(--ink);display:grid;place-items:center;font:700 30px var(--sans);flex:none}
.pstats{display:flex;gap:28px;flex-wrap:wrap;margin-top:8px}.pstats b{display:block;color:#fff;font-size:28px;line-height:1.1}
/* ---- الأزرار ---- */
.stButton button,.stFormSubmitButton button,.stLinkButton a,[data-testid="stPopover"] button{font:700 16px/1.2 var(--sans)!important;min-height:44px;padding:10px 18px!important;border-radius:12px!important;border:2px solid var(--line)!important;background:#fff!important;color:var(--v6)!important;box-shadow:none!important}
.stButton button p,.stFormSubmitButton button p,.stLinkButton a p,[data-testid="stPopover"] button p{font-weight:700!important;color:inherit!important;font-size:inherit!important}
@media (hover:hover){.stButton button:hover,.stFormSubmitButton button:hover{border-color:var(--v6)!important}}
.stApp .stButton [data-testid="stBaseButton-primary"],.stApp [data-testid="stBaseButton-primaryFormSubmit"]{background:var(--v6)!important;border-color:var(--v6)!important;color:#fff!important}
@media (hover:hover){.stApp .stButton [data-testid="stBaseButton-primary"]:hover,.stApp [data-testid="stBaseButton-primaryFormSubmit"]:hover{background:var(--v7)!important;border-color:var(--v7)!important}}
.stApp .stButton [data-testid="stBaseButton-tertiary"],.stApp [data-testid="stPopover"] [data-testid="stBaseButton-tertiary"]{border:0!important;background:none!important;color:var(--v6)!important;padding:8px 4px!important;min-height:36px!important}
[data-testid="stBaseButton-tertiary"] p{font-size:14px!important;text-decoration:underline}
.stApp [class*="st-key-teal"] .stButton button{background:var(--t4)!important;border-color:var(--t4)!important;color:var(--ink)!important}
.stApp [class*="st-key-ghost"] .stButton button{background:transparent!important;border-color:rgba(255,255,255,.5)!important;color:#fff!important}
.stApp [class*="st-key-danger"] .stButton button{background:var(--r1)!important;border-color:var(--r2)!important;color:var(--r7)!important}
.stApp [class*="st-key-back"] .stButton button{border:0!important;background:none!important;padding:0!important;min-height:44px}
[class*="st-key-back"] button p{text-decoration:none!important;font-size:16px!important}
/* ---- الحقول ---- */
[data-testid="stWidgetLabel"] p,.stApp label p{font-weight:700!important;color:var(--ink)!important;font-size:15px!important}
[data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stDateInputField"],[data-testid="stSelectbox"] [role="group"]{border:1.5px solid var(--line)!important;border-radius:12px!important;background:#fff!important;min-height:44px}
.stApp input,.stApp textarea{font-size:16px!important;color:var(--ink)!important}
[data-testid="stTextInputRootElement"]:focus-within,[data-testid="stTextAreaRootElement"]:focus-within{border-color:var(--v6)!important;outline:3px solid var(--l200)}
[data-testid="stRadio"] label{direction:rtl}
.code-in input{font:700 24px var(--mono)!important;letter-spacing:.3em;text-align:center;direction:ltr}
/* ---- الحاويات ---- */
[class*="st-key-box"],[class*="st-key-rq-"],[class*="st-key-need-"],[class*="st-key-al-"],[class*="st-key-tl-"]{background:#fff;border-radius:12px;padding:18px;box-shadow:var(--sh);gap:14px!important}
[class*="st-key-rq-"].late{border:1.5px solid var(--r2)}
[class*="st-key-act-"]{border-top:1px solid var(--line);padding-top:14px;gap:12px!important}
[class*="st-key-confirm"]{background:var(--t05)!important;border:2px solid var(--t2)}
[class*="st-key-card-"]{background:#fff;border-radius:12px;box-shadow:var(--sh);overflow:hidden;position:relative;gap:0!important;border:1.5px solid transparent}
@media (hover:hover){[class*="st-key-card-"]:hover{border-color:var(--l200)}}
[class*="st-key-card-"] [data-testid="stElementContainer"]:has(.stButton){position:absolute!important;inset:0;z-index:3;width:100%!important;height:100%}
[class*="st-key-card-"] .stButton,[class*="st-key-card-"] .stButton button{width:100%!important;height:100%!important;opacity:0}
[class*="st-key-bc-"]{background:var(--page);border-radius:10px;position:relative;gap:0!important}
@media (hover:hover){[class*="st-key-bc-"]:hover{background:var(--l50)}}
[class*="st-key-bc-"] [data-testid="stElementContainer"]:has(.stButton){position:absolute!important;inset:0;z-index:3;width:100%!important;height:100%}
[class*="st-key-bc-"] .stButton,[class*="st-key-bc-"] .stButton button{width:100%!important;height:100%!important;opacity:0}
[class*="st-key-col3-"]{background:#fff;border-radius:12px;box-shadow:var(--sh);padding:12px;gap:10px!important}
[class*="st-key-seg"]{background:#fff;border-radius:12px;padding:4px;box-shadow:var(--sh);gap:0!important;width:fit-content!important;flex-wrap:nowrap!important}
[class*="st-key-seg"] [data-testid="stElementContainer"]{width:auto!important}
.stApp [class*="st-key-seg"] .stButton button{border:0!important;border-radius:9px!important;min-height:40px!important;padding:0 16px!important;color:var(--mut)!important;background:none!important}
.stApp [class*="st-key-seg"] .stButton [data-testid="stBaseButton-primary"]{background:var(--v6)!important;color:#fff!important}
[class*="st-key-chips"]{gap:8px!important;flex-wrap:nowrap!important;overflow-x:auto;padding-bottom:4px}
[class*="st-key-chips"] [data-testid="stElementContainer"]{width:auto!important;flex:none}
.stApp [class*="st-key-chips"] .stButton button{border-radius:999px!important;min-height:40px!important;padding:0 14px!important;border:1.5px solid var(--line)!important;color:var(--body)!important;background:#fff!important}
.stApp [class*="st-key-chips"] .stButton [data-testid="stBaseButton-primary"]{background:var(--v6)!important;border-color:var(--v6)!important;color:#fff!important}
[class*="st-key-chips"] button p{font-size:15px!important}
.st-key-mapwrap{position:relative;border-radius:12px;overflow:hidden;background:#fff;box-shadow:var(--sh);gap:0!important}
.st-key-mapwrap [data-testid="stElementContainer"]:has(.maphint){position:absolute!important;top:10px;left:0;right:0;z-index:5;pointer-events:none;width:100%!important}
.maphint{margin-inline:auto;width:fit-content;max-width:calc(100% - 20px);background:var(--ink);color:#fff;font-weight:700;font-size:14px;padding:8px 16px;border-radius:999px;text-align:center}
/* ---- عناصر منقولة من نسخة HTML ---- */
.card-in .pic{aspect-ratio:4/3;background:var(--tint);display:grid;place-items:center;color:var(--v6);overflow:hidden}
.pic img,.bigpic img,.rqpic img{width:100%;height:100%;object-fit:cover}
.pic svg{width:42%;height:auto}.bigpic svg{width:38%}.rqpic svg{width:62%}
.ico{fill:none;stroke:currentColor;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}
.cb{padding:12px 14px 16px;display:grid;gap:4px}
.cb h3{font-size:18px!important}
.meta{font-size:13px;color:var(--mut);font-weight:700}
.own{font-size:14px;color:var(--mut)}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.pill{font-size:13px;font-weight:700;border-radius:999px;padding:3px 10px;background:var(--tint);color:var(--body);white-space:nowrap;width:fit-content;display:inline-block}
.pill.ok{background:var(--t05);color:var(--t7)}.pill.busy{background:var(--l50);color:var(--v6)}.pill.bad{background:var(--r1);color:var(--r7)}.pill.out{background:var(--o1);color:var(--o7)}.pill.wo{background:#fde8f1;color:#8c1d4f}
.bigpic,.rqpic{background:var(--tint);display:grid;place-items:center;color:var(--v6);overflow:hidden}
.bigpic{aspect-ratio:4/3;border-radius:12px;box-shadow:var(--sh)}
.rqpic{width:72px;height:72px;border-radius:12px;flex:none}
.facts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:0}
.facts div{background:#fff;border-radius:12px;padding:10px 12px;box-shadow:var(--sh)}
.facts dt{font-size:13px;color:var(--mut)}.facts dd{margin:0;font-weight:700;color:var(--ink);white-space:nowrap}
.note{border-radius:12px;padding:14px 16px;border:2px solid;display:grid;gap:4px}
.note.fix{background:var(--t05);border-color:var(--t2);color:var(--t9)}.note.fix b{color:var(--t7)}
.note.bad{background:var(--r1);border-color:var(--r2);color:var(--r9)}.note.bad b{color:var(--r7)}
.callout{background:var(--tint);border-radius:12px;padding:16px 18px;display:grid;gap:6px}.callout b{color:var(--ink)}
.call{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center;justify-content:space-between;background:var(--t05);border:2px solid var(--t2);border-radius:12px;padding:16px 18px}
.call b{color:var(--t9);font-size:20px}.call .num{font:700 24px var(--mono);color:var(--ink);direction:ltr}
.hint{font-size:14px;color:var(--mut)}
.demo{font-size:13px;color:var(--mut);background:var(--tint);border-radius:8px;padding:4px 10px;width:fit-content}
.err{color:var(--r7);font-weight:700;font-size:14px}
.rqh{display:grid;grid-template-columns:72px minmax(0,1fr);gap:14px;align-items:center}
.steps{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px}
.steps li{display:flex;align-items:center;gap:8px;font-size:14px;color:var(--faint);font-weight:700}
.steps li.done,.steps li.cur{color:var(--ink)}
.bdg{flex:none;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font:700 15px var(--sans);color:#fff;background:#ececf2;text-shadow:0 1px 1px rgba(0,0,0,.25)}
.steps li:not(.done):not(.cur) .bdg{color:var(--mut);text-shadow:none;background:#ececf2}
.steps li.cur .bdg{box-shadow:0 0 0 4px var(--l200)}
.s1{background:var(--s1)}.s2{background:var(--s2)}.s3{background:var(--s3)}.s4{background:var(--s4)}
.codebox{display:flex;flex-wrap:wrap;align-items:center;gap:16px;background:var(--v9);border-radius:12px;padding:16px 18px}
.codebox b{font:700 clamp(32px,6vw,44px)/1 var(--mono)!important;color:var(--t4);letter-spacing:.18em;direction:ltr}
.codebox span{display:block;font-size:13px;color:var(--t1);font-weight:700;margin-bottom:6px}
.codebox p{flex:1 1 220px;color:var(--l100)!important;font-size:15px!important}
.far{margin-top:8px!important;display:inline-block;background:var(--t05);color:var(--t9);border-radius:999px;padding:3px 12px;font-size:15px!important}.far b{color:var(--t9)}
.st-key-cookiejar{display:none!important}
.coll{display:flex;gap:12px;align-items:center;background:var(--page);border-radius:12px;padding:10px}
.coll img{width:56px;height:42px;object-fit:cover;border-radius:6px;flex:none}.coll b{display:block;color:var(--ink)}.coll span{font-size:14px;color:var(--mut)}
.ba{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px}.ba figure{margin:0}
.thumbs{display:grid;grid-template-columns:1fr 1fr;gap:6px}.thumbs img{aspect-ratio:4/3;object-fit:cover;border-radius:8px;width:100%}
.ba figcaption{font-size:13px;color:var(--mut);margin-top:4px;font-weight:700}
.sirahead{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:end;gap:12px;border-bottom:1px solid var(--line);padding-bottom:12px}
.served{display:flex;align-items:baseline;gap:10px}.served b{font-size:48px;line-height:1;color:var(--v6)}.served span{color:var(--mut);font-size:15px}
.tlh{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center}.tlh span{color:var(--mut);font-size:14px}
.needh{display:flex;gap:12px;align-items:center}.needh .rqpic{width:52px;height:52px}
.board-h{display:flex;align-items:center;gap:8px;font-size:17px;font-weight:700;color:var(--ink);padding:4px 4px 8px;border-bottom:1px solid var(--line)}
.board-h .n{margin-inline-start:auto;color:var(--mut);font-size:15px}
.dot{width:12px;height:12px;border-radius:3px;flex:none;display:inline-block}
.bc{display:grid;grid-template-columns:52px minmax(0,1fr);gap:10px;align-items:center;padding:8px}
.bc .rqpic{width:52px;height:52px;border-radius:9px}.bc b{display:block;color:var(--ink);font-size:15px;line-height:1.3}.bc span{font-size:13px;color:var(--mut)}
.chath{display:flex;gap:12px;align-items:center}.chath .rqpic{width:52px;height:52px}.chath b{color:var(--ink);font-size:17px}
.msgs{display:flex;flex-direction:column;gap:8px}
.msg{max-width:78%;padding:10px 14px;border-radius:14px;background:#fff;box-shadow:var(--sh);align-self:flex-end;font-size:15px}
.msg.me{align-self:flex-start;background:var(--v6);color:#fff}
.msg time{display:block;font-size:12px;opacity:.75;margin-top:2px}
.msg .loc{display:grid;gap:4px;margin-top:6px;background:#fff;color:var(--ink);border-radius:10px;padding:8px 10px}
.st-key-msgsbox{background:var(--page)!important;border-radius:0;padding:16px!important}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:14px}
.kpi{background:#fff;border-radius:12px;padding:16px;box-shadow:var(--sh)}
.kpi b{display:block;font-size:clamp(28px,4vw,38px);line-height:1.1;color:var(--ink);white-space:nowrap}.kpi span{font-size:14px;color:var(--mut)}
.bar{display:grid;grid-template-columns:minmax(0,13em) minmax(0,1fr) 7.5em;gap:12px;align-items:center;margin:8px 0}
.bar .lab{font-weight:700;color:var(--ink);font-size:15px}.bar .lab small{display:block;font-weight:400;color:var(--mut);font-size:13px}
.track{height:28px;background:var(--page);border-radius:8px;overflow:hidden}.fill{height:100%;border-radius:8px;background:var(--s1)}
.bar .val{font-weight:700;color:var(--ink);white-space:nowrap;font-variant-numeric:tabular-nums}
.tbl{background:#fff;border-radius:12px;box-shadow:var(--sh);overflow:hidden;overflow-x:auto}
.tbl table{width:100%;border-collapse:collapse;background:#fff}.tbl th,.tbl td{padding:10px 12px;text-align:start;border-bottom:1px solid var(--line)}
.tbl th{font-size:14px;color:var(--mut)}.n{text-align:end;font-variant-numeric:tabular-nums;white-space:nowrap}
.gloss{display:grid;gap:12px;margin:0}.gloss dt{font-weight:700;color:var(--ink)}.gloss dd{margin:0;color:var(--body);font-size:15px}
.list{display:grid;gap:8px;padding-inline-start:22px;margin:0}
.how{list-style:none;padding:0;margin:24px 0 0;display:grid;gap:14px}.how li{display:flex;gap:12px;align-items:center;color:#fff;font-size:17px}
.maplegend{display:flex;flex-wrap:wrap;gap:14px;font-size:13px;color:var(--mut)}
.maplegend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-inline-end:6px;vertical-align:-1px}
.foot{padding:20px 0 0;color:var(--faint);font-size:13px;text-align:center}
.stApp [class*="st-key-rate-"] .stButton button{width:48px;height:48px;min-height:48px;border-radius:50%!important;padding:0!important;color:var(--ink)!important}
@media (hover:hover){.stApp [class*="st-key-rate-"] .stButton button:hover{background:var(--v6)!important;border-color:var(--v6)!important;color:#fff!important}}
[class*="st-key-codein"] input{font:700 24px var(--mono)!important;letter-spacing:.3em;text-align:center;direction:ltr}
.st-key-msgsbox{border-radius:12px}
[data-testid="stForm"]{border:0!important;padding:0!important}
[data-testid="stExpander"] details{border-radius:12px;border-color:var(--line);background:#fff}
[data-testid="stToast"]{background:var(--ink)!important;color:#fff!important;border-radius:12px!important}
[data-testid="stToast"] p{color:#fff!important;font-weight:700!important}
@media(max-width:640px){.bar{grid-template-columns:minmax(0,1fr) max-content}.bar .track{grid-column:1/-1;grid-row:2}.steps li{flex-direction:column;align-items:flex-start;gap:4px;font-size:13px}.ba{grid-template-columns:minmax(0,1fr)}.msg{max-width:88%}.facts{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
FXCSS</style>
""".replace("PADX", PADX)

# ---------- الحركة والألوان: دخول ناعم، رفعة عند المرور، لون لكل نوع، وعدّاد للأرقام ----------
_FX = """
@property --k{syntax:"<integer>";inherits:false;initial-value:0}
@property --r{syntax:"<integer>";inherits:false;initial-value:0}
@counter-style ist-pad3{system:extends decimal;pad:3 "0"}
@keyframes ist-rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes ist-fade{from{opacity:0}to{opacity:1}}
@keyframes ist-cnt{from{--k:0;--r:0}}
@keyframes ist-cnt-th{from{--k:1;--r:0}}
@keyframes ist-grow{from{transform:scaleX(0)}to{transform:none}}
@keyframes ist-float{0%,100%{transform:none}50%{transform:translateY(-6px) rotate(-4deg)}}
@keyframes ist-shine{0%{transform:translateX(-120%) skewX(-20deg)}14%,100%{transform:translateX(320%) skewX(-20deg)}}
@keyframes ist-ring{0%{outline:0 solid rgba(87,227,216,.6);outline-offset:0}100%{outline:10px solid rgba(87,227,216,0);outline-offset:3px}}
/* لون النوع: الصورة أو الرسمة عليها كلاس ct-النوع، والحاوية تاخذ لونها من :has */
.pic,.rqpic,.bigpic{background:var(--cb,var(--tint))!important;color:var(--ct,var(--v6))!important}
.card-in .meta{color:var(--ct,var(--mut));display:flex;align-items:center;gap:6px}
.card-in .meta::before{content:"";width:8px;height:8px;border-radius:2px;background:var(--ct,var(--v6));flex:none}
.stApp .cnt{font-size:inherit;color:inherit;font-weight:inherit;display:inline;font-variant-numeric:tabular-nums;counter-reset:k var(--k) r var(--r)}
.cnt::after{content:counter(r);content:counter(r) / ""}
.cnt.th::after{content:counter(k) "," counter(r,ist-pad3);content:counter(k) "," counter(r,ist-pad3) / ""}
.cnt .cv{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
/* البطاقات والصفوف اللي تنضغط */
[class*="st-key-card-"]{transition:transform .25s cubic-bezier(.2,.7,.2,1),box-shadow .25s ease,border-color .2s ease}
@media (hover:hover){[class*="st-key-card-"]:hover{box-shadow:0 14px 32px rgba(40,20,90,.16);border-color:var(--l200);border-color:color-mix(in srgb,var(--ct,#4f29b7) 45%,#fff)}}
[class*="st-key-card-"]:has(button:focus-visible),[class*="st-key-bc-"]:has(button:focus-visible){outline:3px solid var(--v4);outline-offset:2px}
.card-in .pic>*{transition:transform .45s cubic-bezier(.2,.7,.2,1)}
[class*="st-key-bc-"]{transition:background .2s ease,box-shadow .2s ease,transform .2s ease}
@media (hover:hover){[class*="st-key-bc-"]:hover{box-shadow:inset -3px 0 0 var(--ct,var(--v6)),0 6px 16px rgba(40,20,90,.10)}}
.kpi{position:relative;transition:transform .25s ease,box-shadow .25s ease}
.kpi::before{content:"";position:absolute;top:16px;left:16px;width:10px;height:10px;border-radius:2px;background:var(--s1)}
.kpi:nth-child(2)::before{background:var(--s2)}.kpi:nth-child(3)::before{background:var(--s3)}.kpi:nth-child(4)::before{background:var(--s4)}
@media (hover:hover){.kpi:hover{box-shadow:0 12px 28px rgba(40,20,90,.14)}}
/* الأزرار: ضغطة محسوسة، وزر الإضافة الفيروزي يلمع بهدوء */
.stButton button,.stFormSubmitButton button,.stLinkButton a,[data-testid="stPopover"] button{transition:transform .12s ease,background-color .2s ease,border-color .2s ease,color .2s ease}
.stApp [class*="st-key-teal"] .stButton button{position:relative;overflow:hidden;isolation:isolate}
@media (hover:hover){.stApp [class*="st-key-teal"] .stButton button:hover{background:#6ff0e5!important;border-color:#6ff0e5!important}}
.stApp [class*="st-key-teal"] .stButton button::after{content:"";position:absolute;top:-10%;bottom:-10%;left:0;width:38%;background:linear-gradient(90deg,rgba(255,255,255,0),rgba(255,255,255,.55),rgba(255,255,255,0));transform:translateX(-120%) skewX(-20deg);pointer-events:none;z-index:-1}
/* أزرار الأنواع: لون النوع عند المرور والاختيار */
CHIPS
@media (prefers-reduced-motion:no-preference){
[class*="st-key-card-"],[class*="st-key-box"],[class*="st-key-rq-"],[class*="st-key-need-"],[class*="st-key-al-"],[class*="st-key-tl-"],[class*="st-key-col3-"],.kpi,.gwrap,.note,.callout,.tbl,.facts div,.bigpic{animation:ist-rise .6s cubic-bezier(.2,.7,.2,1) backwards}
[data-testid="stColumn"]:nth-child(2) [class*="st-key-card-"]{animation-delay:.07s}
[data-testid="stColumn"]:nth-child(3) [class*="st-key-card-"],[data-testid="stColumn"]:nth-child(3) [class*="st-key-col3-"]{animation-delay:.14s}
[data-testid="stColumn"]:nth-child(4) [class*="st-key-card-"]{animation-delay:.21s}
[data-testid="stColumn"]:nth-child(2) [class*="st-key-col3-"],[data-testid="stColumn"]:nth-child(2) [class*="st-key-box"]{animation-delay:.07s}
.kpi:nth-child(2){animation-delay:.07s}.kpi:nth-child(3){animation-delay:.14s}.kpi:nth-child(4){animation-delay:.21s}
.facts div:nth-child(2){animation-delay:.06s}.facts div:nth-child(3){animation-delay:.12s}
.gwrap{animation-delay:.1s}
.gstats>div{animation:ist-rise .6s cubic-bezier(.2,.7,.2,1) .25s backwards}.gstats>div:nth-child(2){animation-delay:.35s}.gstats>div:nth-child(3){animation-delay:.45s}
[class*="st-key-bc-"]{animation:ist-fade .5s ease backwards}
.cnt{animation:ist-cnt 1.4s cubic-bezier(.15,.8,.25,1) .2s backwards}.cnt.th{animation-name:ist-cnt-th}
.fill{transform-origin:right center;animation:ist-grow 1s cubic-bezier(.2,.7,.2,1) .2s backwards}
.tq{animation:ist-float 7s ease-in-out infinite}
@media (hover:hover){
[class*="st-key-card-"]:hover{transform:translateY(-5px)}
[class*="st-key-card-"]:hover .pic>*{transform:scale(1.05)}
[class*="st-key-bc-"]:hover{transform:translateY(-2px)}
.kpi:hover{transform:translateY(-3px)}
}
[class*="st-key-card-"]:active,[class*="st-key-bc-"]:active,.kpi:active{transform:scale(.97)}
.stButton button:active,.stFormSubmitButton button:active,.stLinkButton a:active,[data-testid="stPopover"] button:active{transform:scale(.97)}
.stApp [class*="st-key-teal"] .stButton button{animation:ist-ring 2.4s ease-out 1.2s 3}
.stApp [class*="st-key-teal"] .stButton button::after{animation:ist-shine 6s ease-in-out 2s infinite}
}
"""

# ---------- الطبقة الفخمة: عمق ناعم، زجاج خفيف، ضغطة محسوسة على الجوال، ومسافات أريح ----------
# كل التأثيرات بـ transform و opacity بس، والـ blur على عنصرين بس (الشريط والصندوق الزجاجي) عشان الجوال يبقى سريع.
# ما نحط letter-spacing على العربي لأنه يقطّع الحروف المتصلة؛ التضييق على الأرقام بس.
_LUX = """
:root{--page:#f6f5fa;--hair:rgba(42,19,97,.08);--hair2:rgba(42,19,97,.14);--rad:18px;--rad-s:14px;
--sh:0 1px 2px rgba(31,16,77,.05),0 6px 18px -6px rgba(42,19,97,.12);
--sh-2:0 2px 4px rgba(31,16,77,.05),0 16px 34px -12px rgba(42,19,97,.24);
--sh-3:0 4px 10px rgba(31,16,77,.06),0 28px 54px -18px rgba(42,19,97,.36);
--ease:cubic-bezier(.2,.7,.2,1);--hero:radial-gradient(70% 90% at 100% 0%,rgba(87,227,216,.22),transparent 60%),radial-gradient(60% 90% at 0% 100%,rgba(122,86,232,.6),transparent 65%),linear-gradient(155deg,#5a34c4 0%,#4f29b7 38%,#3b1c8c 78%,#2a1361 100%)}
[data-testid="stLayoutWrapper"]:has(>.st-key-cookiejar),[data-testid="stElementContainer"]:has(>[data-testid="stHtml"]>style:only-child){display:none!important}
html,.stApp{-webkit-tap-highlight-color:transparent;-webkit-text-size-adjust:100%;text-size-adjust:100%}
.stApp{-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;text-rendering:optimizeLegibility}
.stApp button,.stApp a,.stApp [role="button"],.stApp label,.stApp summary{-webkit-tap-highlight-color:transparent;touch-action:manipulation}
.stApp ::selection{background:rgba(87,227,216,.35)}
/* الخط: سطور أريح للعربي، والعناوين أكبر وأوضح */
.stApp p{line-height:1.75}
h1,h2,h3,h4{line-height:1.35!important}
h1{font-size:clamp(28px,4.2vw,40px)!important}h2{font-size:clamp(20px,2.3vw,24px)!important}
.hint{line-height:1.7}
.gstats b,.kpi b,.pstats b,.served b,.facts dd,.val,.n,.pill,.call .num,.board-h .n,.cnt,.tbl td{font-variant-numeric:tabular-nums lining-nums}
.gstats .cnt,.kpi .cnt,.pstats b,.served b{letter-spacing:-.02em}
/* الشريط العلوي */
.st-key-topbar{background:radial-gradient(60% 160% at 100% 0%,rgba(87,227,216,.16),transparent 60%),linear-gradient(180deg,#341a7c,#2a1361)!important;box-shadow:inset 0 -1px 0 rgba(255,255,255,.07);padding-top:max(8px,env(safe-area-inset-top))!important}
.mark i{box-shadow:0 0 14px rgba(87,227,216,.75)}
.hood{color:var(--t2)}
/* التبويبات: زجاج خفيف ومؤشر ناعم تحت التبويب المختار */
.st-key-navbar{background:rgba(255,255,255,.86)!important;-webkit-backdrop-filter:saturate(180%) blur(14px);backdrop-filter:saturate(180%) blur(14px);border-bottom:1px solid var(--hair)!important;box-shadow:0 10px 24px -20px rgba(42,19,97,.45)}
.stApp .st-key-navbar .stButton button{position:relative;transition:color .2s ease,background-color .2s ease!important}
.stApp .st-key-navbar [class*="st-key-navon"] .stButton button{border-bottom-color:transparent!important}
.stApp .st-key-navbar .stButton button::after{content:"";position:absolute;inset-inline:10px;bottom:0;height:3px;border-radius:3px 3px 0 0;background:linear-gradient(90deg,var(--v4),var(--v6));transform:scaleX(0);transition:transform .35s var(--ease)}
.stApp .st-key-navbar [class*="st-key-navon"] .stButton button::after{transform:none}
.stApp .st-key-navbar .stButton button:active{background:var(--l50)!important;color:var(--v6)!important}
/* الواجهة البنفسجية: تدرج عميق، وهج يتحرك ببطء، ونقاط خفيفة */
.station,.st-key-hero{background:var(--hero);isolation:isolate;border-radius:0 0 clamp(22px,3vw,36px) clamp(22px,3vw,36px);box-shadow:0 18px 40px -28px rgba(42,19,97,.7)}
.station::before,.st-key-hero::before{content:"";position:absolute;inset:-45% -25%;z-index:0;pointer-events:none;background:radial-gradient(closest-side at 28% 38%,rgba(87,227,216,.20),transparent),radial-gradient(closest-side at 72% 64%,rgba(176,148,255,.30),transparent);will-change:transform}
.station::after,.st-key-hero::after{content:"";position:absolute;inset:0;z-index:0;pointer-events:none;background-image:radial-gradient(rgba(255,255,255,.16) 1px,transparent 1.3px);background-size:22px 22px;-webkit-mask-image:linear-gradient(200deg,#000 0%,transparent 55%);mask-image:linear-gradient(200deg,#000 0%,transparent 55%)}
.station h1,.st-key-hero h1{font-size:clamp(30px,4.8vw,46px)!important;text-shadow:0 2px 22px rgba(16,6,48,.35)}
.sub,.sub p{color:rgba(226,220,250,.92)!important;line-height:1.75!important}
.px{opacity:.7}
/* الصندوق الزجاجي للأرقام */
.glass{border-radius:28px;padding:clamp(20px,2.6vw,28px);background:linear-gradient(160deg,rgba(255,255,255,.17),rgba(255,255,255,.04) 55%),rgba(42,19,97,.34);box-shadow:0 30px 60px -22px rgba(10,3,36,.65),0 10px 24px -14px rgba(10,3,36,.45),inset 0 1px 0 rgba(255,255,255,.35)}
.glass .lbl{display:inline-flex;align-items:center;gap:8px;font-size:13px;color:var(--t1);background:rgba(87,227,216,.12);border:1px solid rgba(87,227,216,.28);padding:3px 12px 3px 14px;border-radius:999px}
.glass .lbl::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--t4);box-shadow:0 0 0 3px rgba(87,227,216,.22);flex:none}
.gstats{gap:0;margin-top:18px}
.gstats>div{padding-inline:14px;border-inline-start:1px solid rgba(255,255,255,.14);min-width:0}
.gstats>div:first-child{border-inline-start:0;padding-inline-start:0}
.gstats b{font-size:clamp(28px,3.3vw,42px);white-space:nowrap;text-shadow:0 2px 18px rgba(87,227,216,.25)}
.gstats span{display:block;margin-top:4px;font-size:13px;color:var(--l200)}
.tq{border-radius:16px;background:linear-gradient(135deg,#8af3ea,#57e3d8 55%,#2fc9bd);box-shadow:0 14px 30px -10px rgba(87,227,216,.7)}
/* صفحة حسابي */
.avatar{border-radius:20px;background:linear-gradient(135deg,#8af3ea,#57e3d8 55%,#2fc9bd);box-shadow:0 12px 26px -10px rgba(87,227,216,.75),inset 0 1px 0 rgba(255,255,255,.6)}
.pstats{gap:10px;margin-top:14px}
.pstats>div{background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);border-radius:16px;padding:10px 16px;min-width:88px}
.pstats span{font-size:13px;color:var(--l200)}
/* الأزرار */
.stButton button,.stFormSubmitButton button,.stLinkButton a,[data-testid="stPopover"] button{border-radius:14px!important;min-height:46px;transition:transform .16s var(--ease),background-color .2s ease,border-color .2s ease,color .2s ease,box-shadow .2s ease!important}
.stApp .stButton [data-testid="stBaseButton-secondary"],.stApp .stLinkButton a,.stApp .stFormSubmitButton [data-testid="stBaseButton-secondaryFormSubmit"],.stApp [data-testid="stPopover"] [data-testid="stBaseButton-secondary"]{border:1px solid var(--hair2)!important;background:linear-gradient(180deg,#fff,#faf9fe)!important;box-shadow:0 1px 2px rgba(31,16,77,.06),0 4px 10px -6px rgba(42,19,97,.14)!important}
.stApp .stButton [data-testid="stBaseButton-primary"],.stApp [data-testid="stBaseButton-primaryFormSubmit"]{background:linear-gradient(180deg,#6743d4 0%,#4f29b7 55%,#4622ab 100%)!important;border:1px solid #4622ab!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.22),0 10px 22px -10px rgba(79,41,183,.75),0 2px 4px rgba(42,19,97,.16)!important}
.stApp [class*="st-key-teal"] .stButton button{background:linear-gradient(180deg,#86f2e9,#57e3d8 60%,#46d4c9)!important;border:1px solid #46d4c9!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.55),0 12px 26px -12px rgba(87,227,216,.9)!important}
.stApp [class*="st-key-ghost"] .stButton button:not([data-testid="stBaseButton-tertiary"]){background:rgba(255,255,255,.07)!important;border:1px solid rgba(255,255,255,.34)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.12)!important}
.stApp [class*="st-key-danger"] .stButton button{border:1px solid var(--r2)!important;box-shadow:0 1px 2px rgba(90,31,27,.08)!important}
.stApp [class*="st-key-back"] .stButton button{box-shadow:none!important;background:none!important}
@media (hover:hover){
.stApp .stButton [data-testid="stBaseButton-secondary"]:hover,.stApp .stLinkButton a:hover{border-color:var(--l200)!important;box-shadow:0 2px 4px rgba(31,16,77,.06),0 10px 20px -10px rgba(42,19,97,.28)!important}
.stApp .stButton [data-testid="stBaseButton-primary"]:hover,.stApp [data-testid="stBaseButton-primaryFormSubmit"]:hover{background:linear-gradient(180deg,#5b37c8,#45219f)!important}
.stApp [class*="st-key-teal"] .stButton button:hover{background:linear-gradient(180deg,#9af6ee,#6ff0e5)!important}
}
.stApp .stButton [data-testid="stBaseButton-secondary"]:active,.stApp .stLinkButton a:active{background:var(--l50)!important;border-color:var(--l200)!important;box-shadow:0 1px 1px rgba(31,16,77,.06)!important}
.stApp .stButton [data-testid="stBaseButton-primary"]:active,.stApp [data-testid="stBaseButton-primaryFormSubmit"]:active{background:linear-gradient(180deg,#4a26ad,#3b1c8c)!important;box-shadow:inset 0 2px 6px rgba(16,6,48,.35),0 2px 6px -2px rgba(79,41,183,.5)!important}
.stApp [class*="st-key-teal"] .stButton button:active{background:#46d4c9!important;box-shadow:inset 0 2px 6px rgba(15,79,72,.3)!important}
.stApp [class*="st-key-ghost"] .stButton button:not([data-testid="stBaseButton-tertiary"]):active{background:rgba(255,255,255,.18)!important}
.stApp .stButton [data-testid="stBaseButton-tertiary"]:active{opacity:.6}
.stApp .stButton button:focus-visible,.stApp .stFormSubmitButton button:focus-visible,.stApp .stLinkButton a:focus-visible,.stApp [data-testid="stPopover"] button:focus-visible{outline:2.5px solid var(--v4)!important;outline-offset:2px!important}
.st-key-topbar .stButton button:focus-visible,.station .stButton button:focus-visible,.st-key-hero .stButton button:focus-visible{outline-color:var(--t4)!important}
.stApp a:focus-visible,.stApp summary:focus-visible{outline:2.5px solid var(--v4);outline-offset:2px;border-radius:8px}
/* الحقول */
[data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stDateInputField"],[data-testid="stSelectbox"] [role="group"]{border:1px solid var(--hair2)!important;border-radius:14px!important;min-height:48px;box-shadow:inset 0 1px 2px rgba(31,16,77,.04);transition:border-color .2s ease,box-shadow .2s ease}
[data-testid="stTextInputRootElement"]:focus-within,[data-testid="stTextAreaRootElement"]:focus-within,[data-testid="stNumberInputContainer"]:focus-within,[data-testid="stSelectbox"] [role="group"]:focus-within{border-color:var(--v4)!important;outline:0!important;box-shadow:0 0 0 4px rgba(107,71,214,.14)}
.st-key-topbar [data-testid="stSelectbox"] [role="group"]{border:1px solid rgba(255,255,255,.3)!important;background:rgba(255,255,255,.08)!important}
/* الصناديق */
[class*="st-key-box"],[class*="st-key-rq-"],[class*="st-key-need-"],[class*="st-key-al-"],[class*="st-key-tl-"]{border-radius:var(--rad);padding:clamp(18px,2.2vw,24px);box-shadow:0 0 0 1px var(--hair),var(--sh)}
[class*="st-key-col3-"]{border-radius:var(--rad);padding:14px;background:linear-gradient(180deg,#fff,#faf9fe);box-shadow:0 0 0 1px var(--hair),var(--sh)}
[class*="st-key-confirm"]{border:1px solid var(--t2)!important}
[class*="st-key-act-"]{border-top:0;background:linear-gradient(90deg,transparent,var(--hair2) 15%,var(--hair2) 85%,transparent) top/100% 1px no-repeat}
/* بطاقة الغرض */
[class*="st-key-card-"]{border-radius:var(--rad);border:1px solid rgba(42,19,97,.07);box-shadow:var(--sh);transition:transform .3s var(--ease),box-shadow .3s ease,border-color .2s ease}
@media (hover:hover){[class*="st-key-card-"]:hover{box-shadow:var(--sh-3)}}
[class*="st-key-card-"]:active{box-shadow:0 1px 2px rgba(31,16,77,.08),0 4px 10px -6px rgba(42,19,97,.2);border-color:var(--l200);transition-duration:.12s}
[data-testid="stColumn"]>[data-testid="stVerticalBlock"]:has(>[data-testid="stLayoutWrapper"]>[class*="st-key-card-g-"],>[data-testid="stLayoutWrapper"]>[class*="st-key-card-me-"]){height:100%}
[data-testid="stLayoutWrapper"]:has(>[class*="st-key-card-"]){flex-grow:1}
[class*="st-key-card-"]>[data-testid="stElementContainer"]:has(.card-in){flex:1 1 auto}
[class*="st-key-card-"] [data-testid="stElementContainer"]:has(.card-in) :is(.stMarkdown,.stMarkdown>div,[data-testid="stMarkdownContainer"]){height:100%}
.card-in{position:relative;display:flex;flex-direction:column;height:100%}
.card-in .pic{position:relative;margin:6px 6px 0;border-radius:13px;isolation:isolate}
.card-in .pic::after,.bigpic::after{content:"";position:absolute;inset:0;pointer-events:none;border-radius:inherit;background:radial-gradient(120% 70% at 85% 0%,rgba(255,255,255,.42),transparent 55%),linear-gradient(180deg,transparent 60%,rgba(42,19,97,.07));box-shadow:inset 0 0 0 1px rgba(42,19,97,.06)}
.bigpic{position:relative;border-radius:24px;box-shadow:0 0 0 1px var(--hair),var(--sh-2)}
.cb{padding:12px 14px 14px;gap:5px;flex:1 1 auto;display:flex;flex-direction:column}
.cb h3{line-height:1.4!important;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:2.8em}
.card-in .meta{font-size:12.5px}
.card-in .own{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.card-in .tags{margin-top:auto;padding-top:6px}
.card-in .tags>.pill:first-child{position:absolute;top:16px;inset-inline-start:16px;z-index:2;display:inline-flex;align-items:center;gap:6px;background:rgba(255,255,255,.94);box-shadow:0 6px 14px -6px rgba(42,19,97,.4),0 0 0 1px rgba(42,19,97,.05);padding:4px 11px 4px 10px}
.card-in .tags>.pill:first-child::before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor;flex:none}
.pill{line-height:1.5}
.st-key-box-rewards [style*="dashed"]{border:1.5px dashed var(--hair2)!important;border-radius:16px!important;background:#fcfbff}
.st-key-box-rewards [style*="var(--t05)"]{border:1px solid rgba(19,122,111,.22)!important;border-radius:16px!important;background:linear-gradient(160deg,#f1fdfb,#dff7f3)!important;box-shadow:0 10px 22px -14px rgba(19,122,111,.55)}
.pstats>div{flex:0 0 auto}
@media (max-width:640px){.pstats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;width:100%}.pstats>div{min-width:0;padding:10px 8px;text-align:center}.pstats b{font-size:24px}.pstats span{font-size:12.5px}}
.tags:has(>.pill.ok:first-child,>.pill.busy:first-child,>.pill.out:first-child) .pill[class="pill"]{background:linear-gradient(180deg,#341a7c,#2a1361);color:#fff;box-shadow:0 4px 10px -6px rgba(42,19,97,.8)}
.pill.ok{background:var(--t05);color:var(--t7)}
/* لوحة الحالة */
[class*="st-key-bc-"]{background:#fff;border-radius:14px;box-shadow:0 0 0 1px var(--hair),0 1px 2px rgba(31,16,77,.04)}
[class*="st-key-bc-"]:active{background:var(--l50);box-shadow:inset -3px 0 0 var(--ct,var(--v6)),0 0 0 1px var(--l200);transition-duration:.12s}
.bc .rqpic{border-radius:11px}
.board-h{border-bottom:0;background:linear-gradient(90deg,transparent,var(--hair2) 12%,var(--hair2) 88%,transparent) bottom/100% 1px no-repeat;padding-bottom:12px}
.board-h .n{background:var(--l50);color:var(--v6);border-radius:999px;padding:1px 10px;font-size:14px;font-weight:700}
.dot{border-radius:50%;box-shadow:0 0 0 3px rgba(79,41,183,.08)}
/* الأرقام والجداول */
.kpi{border-radius:var(--rad);padding:20px 18px 16px;background:linear-gradient(180deg,#fff,#fbfaff);box-shadow:0 0 0 1px var(--hair),var(--sh);overflow:hidden}
.kpi::after{content:"";position:absolute;inset:0 0 auto 0;height:3px;background:linear-gradient(270deg,var(--s1),transparent 80%)}
.kpi:nth-child(2)::after{background:linear-gradient(270deg,var(--s2),transparent 80%)}.kpi:nth-child(3)::after{background:linear-gradient(270deg,var(--s3),transparent 80%)}.kpi:nth-child(4)::after{background:linear-gradient(270deg,var(--s4),transparent 80%)}
.kpi::before{border-radius:50%}
.kpi b{color:var(--v9);margin-bottom:4px}
.facts div{border-radius:14px;box-shadow:0 0 0 1px var(--hair),var(--sh)}
.tbl{border-radius:var(--rad);box-shadow:0 0 0 1px var(--hair),var(--sh)}
.tbl th{background:#faf9fe;font-size:13px;font-weight:700}
.tbl th,.tbl td{border-bottom-color:var(--hair)!important;border-inline:0!important;border-top:0!important;padding:12px 14px}
.tbl table{border:0!important}
.tbl tbody tr:last-child td{border-bottom:0}
.tbl tbody tr{transition:background-color .2s ease}
.tbl tbody tr:active{background:var(--l50)}
.st-key-box-leaders .tbl tbody tr:first-child td{background:linear-gradient(270deg,rgba(87,227,216,.12),transparent 70%)}
.track{border-radius:999px;background:#efedf6;box-shadow:inset 0 1px 2px rgba(31,16,77,.06)}.fill{border-radius:999px;background-image:linear-gradient(180deg,rgba(255,255,255,.22),transparent)}
/* تنبيهات وملاحظات */
.note{border-width:1px;border-radius:16px;padding:16px 18px}
.note.fix{background:linear-gradient(135deg,#f1fdfb,#e4f9f6);border-color:rgba(19,122,111,.18);box-shadow:inset -4px 0 0 var(--t4)}
.note.bad{background:linear-gradient(135deg,#fff5f5,#fdebeb);box-shadow:inset -4px 0 0 var(--r7)}
.callout{border-radius:var(--rad);background:linear-gradient(160deg,#fff,#f4f1fd);box-shadow:0 0 0 1px var(--hair),var(--sh);padding:18px 20px}
.call{border-width:1px;border-radius:var(--rad);background:linear-gradient(135deg,#f1fdfb,#e4f9f6)}
.codebox{border-radius:var(--rad);background:radial-gradient(80% 120% at 100% 0%,rgba(87,227,216,.16),transparent 60%),linear-gradient(160deg,#3b1c8c,#2a1361);box-shadow:var(--sh-2),inset 0 1px 0 rgba(255,255,255,.08)}
.demo{border-radius:999px}
.coll{border-radius:14px;box-shadow:0 0 0 1px var(--hair)}
.msg{border-radius:18px;box-shadow:0 0 0 1px var(--hair),0 2px 6px -2px rgba(42,19,97,.12)}
.msg.me{background:linear-gradient(180deg,#5d37c8,#4f29b7);box-shadow:0 6px 16px -8px rgba(79,41,183,.6)}
.sirahead{border-bottom:0;background:linear-gradient(90deg,transparent,var(--hair2) 12%,var(--hair2) 88%,transparent) bottom/100% 1px no-repeat}
.stApp hr{border:0!important;height:1px;background:linear-gradient(90deg,transparent,var(--hair2) 15%,var(--hair2) 85%,transparent);margin:8px 0}
.foot{margin-top:8px;padding:24px 0 calc(8px + env(safe-area-inset-bottom));background:linear-gradient(90deg,transparent,var(--hair2) 20%,var(--hair2) 80%,transparent) top/100% 1px no-repeat}
/* عناوين الأقسام والحالات الفاضية (ui.section و ui.empty) */
.eyebrow{display:inline-flex;align-items:center;gap:8px;font-size:12.5px;font-weight:700;color:var(--v6);margin-bottom:6px}
.eyebrow::before{content:"";width:18px;height:3px;border-radius:3px;background:linear-gradient(270deg,var(--v6),var(--t4))}
.sech{display:flex;flex-wrap:wrap;align-items:end;justify-content:space-between;gap:6px 16px}.sech .hint{margin-top:4px}
.station .eyebrow,.st-key-hero .eyebrow{color:var(--t1)}
.rowh{align-items:center;padding-top:6px}
.empty{display:grid;justify-items:center;text-align:center;gap:8px;padding:34px 20px;border-radius:var(--rad);background:radial-gradient(80% 100% at 50% 0%,rgba(87,227,216,.10),transparent 70%),#fff;box-shadow:0 0 0 1px var(--hair),var(--sh)}
.empty .ei{width:72px;height:72px;border-radius:22px;display:grid;place-items:center;background:var(--cb,var(--l50));color:var(--ct,var(--v6));box-shadow:0 10px 24px -12px rgba(42,19,97,.35);margin-bottom:6px}
.empty .ei svg{width:40px;height:40px}.empty b{font-size:18px;color:var(--ink)}.empty p{max-width:44ch;color:var(--mut)}
[class*="st-key-box-empty"]{align-items:center;text-align:center;padding:32px 22px!important;background:radial-gradient(80% 100% at 50% 0%,rgba(87,227,216,.10),transparent 70%),#fff}
/* القطع الصغيرة */
[class*="st-key-seg"]{border-radius:14px;padding:4px;background:#eceaf5;box-shadow:inset 0 1px 2px rgba(31,16,77,.08)}
.stApp [class*="st-key-seg"] .stButton [data-testid="stBaseButton-secondary"]{box-shadow:none!important;background:transparent!important}
.stApp [class*="st-key-seg"] .stButton [data-testid="stBaseButton-primary"]{background:#fff!important;color:var(--v6)!important;border:0!important;box-shadow:0 1px 2px rgba(31,16,77,.1),0 6px 14px -6px rgba(42,19,97,.3)!important}
.stApp [class*="st-key-seg"] .stButton button:active{background:rgba(255,255,255,.6)!important}
[class*="st-key-chips"]{scrollbar-width:none;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 28px);mask-image:linear-gradient(90deg,transparent 0,#000 28px);padding:4px 2px 8px}
[class*="st-key-chips"]::-webkit-scrollbar,.st-key-navbar::-webkit-scrollbar{display:none}
.stApp [class*="st-key-chips"] .stButton button{border:1px solid var(--hair2)!important;min-height:42px!important;padding:0 16px!important;box-shadow:0 1px 2px rgba(31,16,77,.05)!important}
.stApp [class*="st-key-chips"] .stButton [data-testid="stBaseButton-primary"]{box-shadow:0 8px 18px -8px rgba(79,41,183,.65)!important}
.stApp [class*="st-key-chips"] .stButton [data-testid="stBaseButton-secondary"]:active{background:var(--l50)!important}
.st-key-mapwrap,[class*="st-key-mapwrap"]{border-radius:var(--rad);box-shadow:0 0 0 1px var(--hair),var(--sh)}
[data-testid="stExpander"] details{border-radius:16px!important;border-color:var(--hair2)!important;box-shadow:var(--sh)}
[data-testid="stExpander"] summary:active{background:var(--l50)}
[data-testid="stToast"]{background:rgba(31,26,51,.94)!important;border-radius:16px!important;box-shadow:0 18px 40px -12px rgba(16,6,48,.55)!important}
[data-testid="stToastContainer"]{bottom:calc(16px + env(safe-area-inset-bottom))!important}
[data-testid="stMainBlockContainer"]{padding-bottom:calc(56px + env(safe-area-inset-bottom))!important}
.bdg{box-shadow:inset 0 1px 0 rgba(255,255,255,.25)}
.steps li.cur .bdg{box-shadow:0 0 0 4px var(--l200),inset 0 1px 0 rgba(255,255,255,.25)}
/* الجوال: كل نص أساسي 16px أو أكثر، والأغراض في عمودين مثل التطبيقات */
@media (max-width:640px){
.hint{font-size:15px}.own{font-size:14.5px}.meta{font-size:13px}
.station h1,.st-key-hero h1{font-size:30px!important}
.station .px,.st-key-hero .px{display:none}
[data-testid="stMainBlockContainer"]>div>[data-testid="stVerticalBlock"]{gap:18px}
[data-testid="stHorizontalBlock"]:not(.st-key-topbar):not([class*="st-key-"]){row-gap:18px!important}
.glass{border-radius:24px}
.gstats>div{padding-inline:10px}
[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-g-"],>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-me-"]){flex-wrap:wrap!important;gap:12px!important}
[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-g-"],>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-me-"])>[data-testid="stColumn"]{flex:1 1 calc(50% - 6px)!important;min-width:calc(50% - 6px)!important;max-width:calc(50% - 6px)!important;width:calc(50% - 6px)!important}
[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] [class*="st-key-card-g-"],>[data-testid="stColumn"] [class*="st-key-card-me-"])>[data-testid="stColumn"]:not(:has([class*="st-key-card-"])){display:none!important}
:is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .cb{padding:10px 11px 12px}
:is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .cb h3{font-size:16px!important}
:is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .tags{gap:4px}
:is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .tags .pill{font-size:12px;padding:2px 8px}
:is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .tags>.pill:first-child{top:12px;inset-inline-start:12px}
.kpi{padding:16px 14px 14px}
.tbl th,.tbl td{padding:10px 10px}
}
@media (prefers-reduced-motion:no-preference){
@keyframes lux-aurora{0%,100%{transform:translate3d(0,0,0) rotate(0)}50%{transform:translate3d(5%,-4%,0) rotate(7deg)}}
@keyframes lux-pulse{0%,100%{box-shadow:0 0 0 3px rgba(87,227,216,.22)}50%{box-shadow:0 0 0 6px rgba(87,227,216,0)}}
.station::before,.st-key-hero::before{animation:lux-aurora 18s ease-in-out infinite}
.glass .lbl::before{animation:lux-pulse 2.6s ease-in-out infinite}
}
@media (prefers-reduced-motion:reduce){
.stApp *,.stApp *::before,.stApp *::after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;scroll-behavior:auto!important}
[class*="st-key-card-"]:active,[class*="st-key-bc-"]:active,.kpi:active,.stButton button:active{transform:none!important}
}
"""


def _tone_css():
    has = ":is(.pic,.rqpic,.bigpic,.card-in,.empty,[class*=\"st-key-card-\"],[class*=\"st-key-bc-\"]):has(.ct-{k})"
    out = [has.format(k=k) + "{--cb:%s;--ct:%s}" % (bg, fg) for k, (bg, fg) in TONES.items()]
    for k, (bg, fg) in TONES.items():
        b = f'.stApp .st-key-chipcat-{k} .stButton button'
        out.append(f'@media (hover:hover){{{b}:hover{{background:{bg}!important;border-color:{fg}!important;color:{fg}!important}}}}'
                   f'{b}:active{{background:{bg}!important;border-color:{fg}!important;color:{fg}!important}}'
                   f'.stApp .st-key-chipcat-{k} .stButton button[data-testid="stBaseButton-primary"]{{background:{fg}!important;border-color:{fg}!important;color:#fff!important}}')
    return "\n".join(out)


# الجوال: نوقف الحركات اللي تدور بلا نهاية والضبابية (blur)، لأنها تشغّل المعالج طول الوقت وتثقّل التمرير.
_PHONE_PERF = """
/* الجوال: الحركات تبقى، بس نشيل الضبابية (blur) لأنها أثقل شي على المعالج */
@media (max-width:640px){
.st-key-navbar{-webkit-backdrop-filter:none!important;backdrop-filter:none!important;background:#fff!important}
.glass{-webkit-backdrop-filter:none!important;backdrop-filter:none!important;background:linear-gradient(180deg,rgba(255,255,255,.1),rgba(255,255,255,.02)),rgba(42,19,97,.55)!important}
}
/* ---- حركة مع كل ضغطة ---- */
/* الصفحة الجديدة تدخل بنعومة */
[class*="st-key-page-"]{animation:mv-page .45s cubic-bezier(.2,.7,.2,1) both}
@keyframes mv-page{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
/* خط التبويب المختار يتمدد من النص */
.stApp .st-key-navbar [class*="st-key-navon"] .stButton button::after{animation:mv-line .45s cubic-bezier(.2,.7,.2,1) both}
@keyframes mv-line{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.stApp .st-key-navbar [class*="st-key-navon"] .stButton button [data-testid="stIconMaterial"]{animation:mv-pop .5s cubic-bezier(.3,1.6,.5,1) both}
/* زر الاختيار والتصنيف المختار: ينبض لحظة ويتعبّى */
.stApp [class*="st-key-seg"] [data-testid="stBaseButton-primary"],.stApp [class*="st-key-chips"] [data-testid="stBaseButton-primary"]{animation:mv-fill .45s cubic-bezier(.3,1.4,.5,1) both}
@keyframes mv-fill{0%{transform:scale(.9);filter:brightness(1.25)}60%{transform:scale(1.04)}100%{transform:none;filter:none}}
.stApp [class*="st-key-chips"] [data-testid="stBaseButton-primary"] [data-testid="stIconMaterial"]{animation:mv-pop .55s cubic-bezier(.3,1.6,.5,1) both}
@keyframes mv-pop{0%{transform:scale(.4) rotate(-20deg)}70%{transform:scale(1.2) rotate(4deg)}100%{transform:none}}
/* موجة عند اللمس على الأزرار */
.stApp .stButton button,.stApp .stFormSubmitButton button{overflow:hidden}
.stApp .stButton button:active::before,.stApp .stFormSubmitButton button:active::before{content:"";position:absolute;inset:0;border-radius:inherit;background:radial-gradient(circle at center,rgba(255,255,255,.45) 0,rgba(255,255,255,0) 60%);animation:mv-ripple .5s ease-out;pointer-events:none}
@keyframes mv-ripple{from{transform:scale(.2);opacity:1}to{transform:scale(2.2);opacity:0}}
/* بطاقات الأغراض تدخل وحدة ورا الثانية مع كل فلتر */
[class*="st-key-page-"] [class*="st-key-card-"]{animation:mv-card .5s cubic-bezier(.2,.7,.2,1) both}
@keyframes mv-card{from{opacity:0;transform:translateY(18px) scale(.97)}to{opacity:1;transform:none}}
@media (prefers-reduced-motion:reduce){[class*="st-key-page-"],[class*="st-key-page-"] *,.st-key-navbar *{animation:none!important}}

/* ---- الظهور مع النزول ---- */
.rv{opacity:0;transform:translateY(30px) scale(.985);filter:blur(2px);transition:opacity .8s cubic-bezier(.2,.7,.2,1) var(--rv-d,0ms),transform .8s cubic-bezier(.2,.7,.2,1) var(--rv-d,0ms),filter .8s ease var(--rv-d,0ms)}
.rv:not(.rv-in){animation:none!important}
.rv.rv-in{opacity:1;transform:none;filter:none}
#rv-progress{position:fixed;top:0;right:0;left:0;height:3px;z-index:100000;background:linear-gradient(270deg,var(--t4),var(--v6) 70%,var(--v9));transform:scaleX(0);transform-origin:right;pointer-events:none;transition:transform .1s linear}
#rv-top{position:fixed;left:18px;bottom:calc(20px + env(safe-area-inset-bottom));z-index:100000;width:46px;height:46px;border-radius:50%;border:0;background:var(--v6);color:#fff;font:700 22px/1 var(--sans);box-shadow:0 10px 24px -8px rgba(42,19,97,.6);opacity:0;transform:translateY(16px) scale(.8);transition:opacity .3s ease,transform .3s cubic-bezier(.3,1.4,.5,1);pointer-events:none;cursor:pointer}
#rv-top.show{opacity:1;transform:none;pointer-events:auto}
#rv-top:active{transform:scale(.9)}
.rv-scrolled .st-key-navbar{box-shadow:0 12px 28px -18px rgba(42,19,97,.55)!important}
.st-key-hero>[data-testid="stHorizontalBlock"],.station .in{will-change:transform,opacity}
/* ---- قسم «كيف تشتغل» و«ليش استعارة» ---- */
.story{margin-top:28px;display:grid;gap:18px}
.story-h{display:grid;gap:4px}.story-h .eb{font-size:13px;font-weight:700;color:var(--v6)}.story-h h2{font-size:24px!important}
.steps4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;counter-reset:st}
.step{position:relative;background:#fff;border-radius:18px;padding:20px 18px 18px;box-shadow:var(--sh);overflow:hidden}
.step::before{counter-increment:st;content:counter(st);position:absolute;left:14px;top:6px;font:700 56px/1 var(--sans);color:var(--l50)}
.step .ic{width:46px;height:46px;border-radius:14px;display:grid;place-items:center;background:var(--v6);color:#fff;margin-bottom:12px;position:relative}
.step .ic svg{width:24px;height:24px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
.step b{display:block;color:var(--ink);font-size:17px;margin-bottom:4px;position:relative}.step span{color:var(--mut);font-size:15px;position:relative}
.why{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.why .w{border-radius:18px;padding:18px;color:#fff;position:relative;overflow:hidden;min-height:150px;display:flex;flex-direction:column;justify-content:flex-end}
.why .w::after{content:"";position:absolute;width:120px;height:120px;border-radius:30px;right:-30px;top:-30px;background:rgba(255,255,255,.12);transform:rotate(20deg)}
.why .w b{font-size:18px;position:relative}.why .w span{font-size:14px;opacity:.9;position:relative}
.why .w1{background:linear-gradient(135deg,#4f29b7,#2a1361)}.why .w2{background:linear-gradient(135deg,#0f9a90,#0f4f48)}
.why .w3{background:linear-gradient(135deg,#d46f2c,#8a4314)}.why .w4{background:linear-gradient(135deg,#3a7bd5,#1d3f7a)}
@media (hover:hover){.step,.why .w{transition:transform .35s cubic-bezier(.2,.7,.2,1),box-shadow .35s ease}.step:hover,.why .w:hover{transform:translateY(-4px);box-shadow:0 18px 40px -18px rgba(42,19,97,.45)}}
.step:active,.why .w:active{transform:scale(.98)}
@media (max-width:900px){.steps4,.why{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (prefers-reduced-motion:reduce){.rv{opacity:1!important;transform:none!important;filter:none!important}}
/* ---- بطاقات «كيف تشتغل» و«ليش استعارة» تتحرك ---- */
/* ليش استعارة: التدرج يتموّج، والمربع الشفاف يدور ويطفو، ولمعة تمر كل شوي */
.why .w{background-size:220% 220%!important;animation:mv-grad 9s ease-in-out infinite,mv-bob 6s ease-in-out infinite}
.why .w1{animation-delay:0s,0s}.why .w2{animation-delay:-2s,-1.5s}.why .w3{animation-delay:-4s,-3s}.why .w4{animation-delay:-6s,-4.5s}
.why .w::after{animation:mv-spin 14s linear infinite}
.why .w::before{content:"";position:absolute;inset:0;background:linear-gradient(115deg,transparent 30%,rgba(255,255,255,.22) 48%,transparent 66%);transform:translateX(120%);animation:mv-sweep 5.5s ease-in-out infinite;pointer-events:none}
.why .w2::before{animation-delay:1.4s}.why .w3::before{animation-delay:2.8s}.why .w4::before{animation-delay:4.2s}
.why .w b,.why .w span{z-index:1}
@keyframes mv-grad{0%,100%{background-position:0% 30%}50%{background-position:100% 70%}}
@keyframes mv-bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-5px)}}
@keyframes mv-spin{from{transform:rotate(20deg)}to{transform:rotate(380deg)}}
@keyframes mv-sweep{0%,55%{transform:translateX(120%)}100%{transform:translateX(-120%)}}
/* كيف تشتغل: الأيقونة تتمايل، والرقم الكبير ينبض، وحد ملوّن يمشي حول البطاقة */
.step .ic{animation:mv-wiggle 4s ease-in-out infinite}
.step:nth-child(2) .ic{animation-delay:-1s}.step:nth-child(3) .ic{animation-delay:-2s}.step:nth-child(4) .ic{animation-delay:-3s}
.step::before{animation:mv-num 4s ease-in-out infinite}
.step:nth-child(2)::before{animation-delay:-1s}.step:nth-child(3)::before{animation-delay:-2s}.step:nth-child(4)::before{animation-delay:-3s}
.step::after{content:"";position:absolute;inset:0;border-radius:inherit;padding:1.5px;background:conic-gradient(from var(--mv-a,0deg),transparent 0 70%,var(--t4) 80%,var(--v6) 90%,transparent 100%);-webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;mask-composite:exclude;animation:mv-ring 5s linear infinite;pointer-events:none}
.step:nth-child(2)::after{animation-delay:-1.25s}.step:nth-child(3)::after{animation-delay:-2.5s}.step:nth-child(4)::after{animation-delay:-3.75s}
@property --mv-a{syntax:'<angle>';inherits:false;initial-value:0deg}
@keyframes mv-ring{to{--mv-a:360deg}}
@keyframes mv-wiggle{0%,100%{transform:translateY(0) rotate(0)}25%{transform:translateY(-4px) rotate(-6deg)}50%{transform:translateY(0) rotate(0)}75%{transform:translateY(-2px) rotate(5deg)}}
@keyframes mv-num{0%,100%{transform:translateY(0);color:var(--l50)}50%{transform:translateY(4px);color:var(--l200)}}
@media (prefers-reduced-motion:reduce){.why .w,.why .w::after,.why .w::before,.step .ic,.step::before,.step::after{animation:none!important}}

"""
CSS = CSS.replace("FXCSS", _FX.replace("CHIPS", _tone_css()) + _LUX + _PHONE_PERF)

# الوضع المبسط: خط أكبر، وأزرار أعلى، والأغراض في عمود واحد على الجوال عشان الخط الكبير ياخذ راحته
SIMPLE_CSS = """<style>.stApp p,.stApp li{font-size:19px!important}.stButton button{font-size:19px!important;min-height:56px}.cb h3{font-size:21px!important}.meta{font-size:15px}.hint{font-size:17px}.own{font-size:16px}.pill{font-size:15px}
.stApp [data-testid="stWidgetLabel"] p,.stApp label p{font-size:17px!important}
@media (max-width:640px){[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-g-"],>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-me-"])>[data-testid="stColumn"]{flex:1 1 100%!important;min-width:100%!important;max-width:100%!important;width:100%!important}
[class*="st-key-card-g-"] .cb h3{font-size:20px!important}[class*="st-key-card-g-"] .card-in .pic{aspect-ratio:16/10}[class*="st-key-card-g-"] .tags .pill{font-size:14px;padding:3px 10px}}</style>"""


REVEAL_JS = """
(function () {
  if (window.__rv) return; window.__rv = 1;
  var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var SEL = '[class*="st-key-card-"],[class*="st-key-box"],[class*="st-key-need-"],[class*="st-key-rq-"],[class*="st-key-al-"],' +
            '[class*="st-key-tl-"],[class*="st-key-col3-"],.kpi,.note,.callout,.tbl,.bar,.rv-item,.story-h';
  var io = calm ? null : new IntersectionObserver(function (es) {
    es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('rv-in'); io.unobserve(e.target); } });
  }, { rootMargin: '0px 0px -6% 0px', threshold: 0.06 });
  function scan() {
    if (calm) return;
    var h = window.innerHeight;
    document.querySelectorAll(SEL).forEach(function (el) {
      if (el.__rv) return; el.__rv = 1;
      var r = el.getBoundingClientRect();
      if (r.top > h * 0.9) {
        var i = 0, n = el; while ((n = n.previousElementSibling)) i++;
        el.style.setProperty('--rv-d', ((i % 4) * 80) + 'ms');
        el.classList.add('rv'); io.observe(el);
      }
    });
  }
  var mo = new MutationObserver(function () { clearTimeout(window.__rvT); window.__rvT = setTimeout(scan, 40); });
  mo.observe(document.body, { childList: true, subtree: true });
  scan();
  var bar = document.createElement('div'); bar.id = 'rv-progress'; document.body.appendChild(bar);
  var top = document.createElement('button'); top.id = 'rv-top'; top.type = 'button'; top.setAttribute('aria-label', 'إلى الأعلى'); top.textContent = '↑';
  document.body.appendChild(top);
  function scroller() {
    var c = document.querySelector('[data-testid="stMain"]');
    while (c && c !== document.body) {
      var o = getComputedStyle(c).overflowY;
      if ((o === 'auto' || o === 'scroll') && c.scrollHeight > c.clientHeight + 5) return c;
      c = c.parentElement;
    }
    return null;
  }
  var tick = 0;
  function onScroll() {
    if (tick) return; tick = 1;
    requestAnimationFrame(function () {
      tick = 0;
      var c = scroller();
      var y = c ? c.scrollTop : window.scrollY;
      var max = c ? c.scrollHeight - c.clientHeight : document.documentElement.scrollHeight - window.innerHeight;
      bar.style.transform = 'scaleX(' + (max > 0 ? Math.min(1, y / max) : 0) + ')';
      document.body.classList.toggle('rv-scrolled', y > 12);
      top.classList.toggle('show', y > 700);
      if (!calm) {
        var hero = document.querySelector('.st-key-hero > [data-testid="stHorizontalBlock"], .station .in');
        if (hero && 900 > y) { hero.style.transform = 'translateY(' + (y * 0.22) + 'px)'; hero.style.opacity = String(Math.max(0, 1 - y / 650)); }
      }
    });
  }
  document.addEventListener('scroll', onScroll, { capture: true, passive: true });
  window.addEventListener('scroll', onScroll, { passive: true });
  top.addEventListener('click', function () { var c = scroller(); (c || window).scrollTo({ top: 0, behavior: calm ? 'auto' : 'smooth' }); });
})();
"""


def inject(simple=False):
    st.markdown(CSS, unsafe_allow_html=True)
    # داخل الدالة عشان ما يصير استيراد دائري (هالوحدات تستورد ui)
    from core import avatars, bgopt_dark, bgopt_light, calm, theme
    theme.inject()
    # الخلفية: «شبكة ناعمة» في الفاتح، و«أشكال زجاجية» في الداكن (كل وحدة تختفي في الوضع الثاني)
    bgopt_light.inject("A")
    bgopt_dark.inject("c")
    avatars.inject()
    calm.inject()  # النسخة 1.0: أقل زحمة ومساحات أوسع
    # الظهور مع النزول، وشريط التقدم، وزر «لفوق»: سكربت واحد للصفحة كلها، وما ياخذ مكان
    st.html(f"<script>{REVEAL_JS}</script>", unsafe_allow_javascript=True)
    if simple:
        st.markdown(SIMPLE_CSS, unsafe_allow_html=True)


def hood_label(h) -> str:
    """«حي قباء»، أو «منطقتك» إذا الضيف اختار نقطة على الخريطة بدون اسم حي."""
    h = (h or "").strip()
    if not h:
        return "منطقتك"
    return esc(h if h.startswith("حي") else "حي " + h)


def esc(x) -> str:
    return html.escape(str(x if x is not None else ""))


def md(h):
    st.markdown(h, unsafe_allow_html=True)


PIXELS = '<div class="px" aria-hidden="true"><i></i><i></i><i></i><i></i></div>'


def station(inner, slim=True):
    md(f'<section class="station{" slim" if slim else ""}"><div class="in">{inner}</div>{PIXELS}</section>')


def _ck(cat):
    return cat if cat in ICON else "other"


def ico(cat):
    """رسمة النوع. كلاس ct-النوع يلوّن الرسمة وخلفيتها بلون النوع (من CSS)."""
    return f'<svg class="ico ct-{_ck(cat)}" viewBox="0 0 64 64" aria-hidden="true">{ICON.get(cat, ICON["other"])}</svg>'


def count(n, suffix=""):
    """رقم يعد من صفر لين قيمته (CSS بس). بدون دعم الحركة يطلع الرقم نفسه على طول.
    مثال: ui.count(1900) يطلع 1,900 بعد ما يعد، و ui.count(60, "%") يطلع 60%."""
    try:
        n = int(n)
    except (TypeError, ValueError):
        return esc(n) + esc(suffix)
    if n < 0 or n >= 1_000_000:
        num = f"{n:,}"
    else:
        k, r = divmod(n, 1000)
        num = f'<span class="cnt{" th" if k else ""}" style="--k:{k};--r:{r}"><span class="cv">{n:,}</span></span>'
    return f'<bdi dir="ltr">{num}{esc(suffix)}</bdi>' if suffix else num


# ---------- الصور ----------
def ph_svg(cat, tag, tone="out"):
    cb, fg = cat_tone(cat)
    bg = "#e4f9f6" if tone == "in" else cb
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 120"><rect width="160" height="120" fill="{bg}"/>'
           f'<rect x="134" y="8" width="10" height="10" rx="1.5" fill="#d9d0f5"/><rect x="146" y="20" width="7" height="7" rx="1" fill="#57e3d8"/>'
           f'<g transform="translate(52 16) scale(.875)" fill="none" stroke="{fg}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round">{ICON.get(cat, ICON["other"])}</g>'
           f'<text x="80" y="108" font-size="11" text-anchor="middle" fill="#5e5975" font-family="sans-serif">{esc(tag)}</text></svg>')
    return "data:image/svg+xml;charset=utf-8," + urllib.parse.quote(svg)


@lru_cache(maxsize=256)
def _file_uri(name):
    data = store.get_photo(name)
    return "data:image/jpeg;base64," + base64.b64encode(data).decode() if data else None


def img_src(photo):
    """الصورة ملف مرفوع، أو رسمة بسيطة للنوع مكتوبة كذا: ph:النوع:الكلام:out/in"""
    if not photo:
        return None
    if photo.startswith("ph:"):
        _, c, tag, tone = photo.split(":")
        return ph_svg(c, tag, tone)
    return _file_uri(photo)


def pic(it):
    src = img_src(it.get("photo"))
    return f'<img class="ct-{_ck(it.get("cat"))}" src="{src}" alt="">' if src else ico(it.get("cat"))


def fig(cap, photos):
    imgs = "".join('<img src="%s" alt="%s">' % (img_src(p), cap) for p in photos or [] if img_src(p))
    return f'<figure><div class="thumbs">{imgs}</div><figcaption>{cap}</figcaption></figure>'


def save_upload(f):
    if f is None:
        return None
    im = Image.open(io.BytesIO(f.getvalue())).convert("RGB")
    im.thumbnail((640, 640))
    name = store.new_id("p") + ".jpg"
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    store.put_photo(name, buf.getvalue())
    return name


def photo_inputs(key, n=2, label="الصورة", cat="other"):
    """يطلب n صور حقيقية (من الكاميرا أو المعرض)."""
    cols = st.columns(n)
    files = [c.file_uploader(f"{label} {k + 1}" if n > 1 else label, type=["jpg", "jpeg", "png", "webp"], key=f"{key}-{k}")
             for k, c in enumerate(cols)]
    if any(f is None for f in files):
        return None
    return [save_upload(f) for f in files]


# ---------- الحالة والشارات ----------
def tags(db, it):
    b = store.busy(db, it["id"])
    if b:
        s = '<span class="pill busy">محجوز</span>' if b["status"] == "approved" else f'<span class="pill out">عند مستعير حتى {store.fmt_short(b["due"])}</span>'
    else:
        s = '<span class="pill ok">متاح</span>'
    if it.get("coll"):
        s += f'<span class="pill">قيمة الضمان {it.get("dep", 0):,} ريال</span>'
    if it.get("cleanedOn"):
        s += '<span class="pill ok">نظيف</span>'
    if it.get("aud", "all") != "all":
        s += f'<span class="pill wo">{store.AUD[it["aud"]]}</span>'
    return f'<div class="tags">{s}</div>'


def card_status(db, it):
    """حالة الغرض فوق صورة البطاقة، بس لما يكون مو متاح."""
    b = store.busy(db, it["id"])
    if not b:
        return ""
    if b["status"] == "approved":
        return '<span class="pill busy cstat">محجوز</span>'
    return f'<span class="pill out cstat">عند مستعير حتى {store.fmt_short(b["due"])}</span>'


def status_pill(r):
    L = store.late(r)
    cls = {"returned": "ok", "lost": "bad", "rejected": "bad", "cancelled": "", "pending": "busy", "approved": "busy",
           "returning": "busy", "active": "bad" if L > 0 else "out"}[r["status"]]
    label = "متأخر" if r["status"] == "active" and L > 0 else store.STATUS[r["status"]]
    return f'<span class="pill {cls}">{label}</span>'


def steps(r, me_id):
    n = {"pending": 1, "rejected": 1, "cancelled": 1, "approved": 2, "active": 3, "returning": 3, "returned": 4, "lost": 4}[r["status"]]
    fin = r["status"] == "lost" or (r["status"] == "returned" and (r.get("rb") if r["borrower"] == me_id else r.get("rl")))
    lis = []
    for k, lab in enumerate(["الطلب", "الاستلام", "الإرجاع", "التقييم"], start=1):
        cls = "done" if fin or k < n else "cur" if k == n else ""
        lis.append(f'<li class="{cls}"><span class="bdg s{k}">{k}</span>{lab}</li>')
    return f'<ol class="steps">{"".join(lis)}</ol>'


def codebox(code, title, text):
    md(f'<div class="codebox"><div><span>{esc(title)}</span><b>{esc(code)}</b></div><p>{esc(text)}</p></div>')


def coll(r):
    c = r.get("coll")
    if not c:
        return ""
    pic = f'<img src="{img_src(c["photo"])}" alt="">' if c.get("photo") else f'<div class="rqpic">{ico("other")}</div>'
    return f'<div class="coll">{pic}<div><b>قيمة الضمان: {esc(str(c.get("desc", "")).removeprefix("مبلغ "))}</b><span>{store.COLL[c["status"]]}</span></div></div>'


def explain(key, label=None):
    """زر «؟» يشرح الكلمة، بدل الكلمات اللي عليها علامة استفهام في نسخة HTML."""
    t, d = TERMS[key]
    with st.popover(label or f"ما معنى {t}؟", type="tertiary"):
        md(f"<b>{esc(t)}</b>")
        st.write(d)


def bar(label, small, pct, val, color="var(--s1)"):
    return (f'<div class="bar"><div class="lab">{esc(label)}{f"<small>{esc(small)}</small>" if small else ""}</div>'
            f'<div class="track"><div class="fill" style="width:{max(0, min(100, pct)):.1f}%;background:{color}"></div></div>'
            f'<div class="val">{esc(val)}</div></div>')


@contextmanager
def box(key):
    with st.container(key=key):
        yield


def seg(options, current, key):
    """أزرار مثل .seg في نسخة HTML: يرجّع الخيار المختار."""
    from core import widgets  # هنا عشان ما يصير استيراد دائري
    return widgets.seg(options, current, key)


def chips(options, current, key):
    """أزرار الأنواع: يرجّع النوع اللي انضغط (لو غير الحالي)، أو None."""
    from core import widgets
    return widgets.chips(options, current, key)


# ---------- عناوين الأقسام والحالة الفاضية بالشكل الفخم ----------
def section(title, eyebrow=None, hint=None, tag="h2"):
    """عنوان قسم: كلمة صغيرة فوق (eyebrow) والعنوان وسطر شرح. يرجّع HTML.
    مثال: ui.md(ui.section("الجمعيات الخيرية والمؤسسات", "قريب منك", "منشآت حولك تسلّف أغراضها للحي."))"""
    eb = f'<span class="eyebrow">{esc(eyebrow)}</span>' if eyebrow else ""
    hn = f'<p class="hint">{esc(hint)}</p>' if hint else ""
    return f'<div class="sech"><div>{eb}<{tag}>{esc(title)}</{tag}>{hn}</div></div>'


def empty(title, text="", cat="other"):
    """حالة فاضية: رسمة النوع في مربع ملوّن، وعنوان، وسطر شرح. يرجّع HTML.
    مثال: ui.md(ui.empty("ما فيه أغراض حولك لين الحين", "كن أول واحد يعرض غرض لجيرانه.", "tools"))"""
    p = f"<p>{esc(text)}</p>" if text else ""
    return f'<div class="empty"><div class="ei ct-{_ck(cat)}">{ico(cat)}</div><b>{esc(title)}</b>{p}</div>'


_STEP_IC = {
    "find": '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>',
    "ask": '<svg viewBox="0 0 24 24"><path d="M4 5h16v11H8l-4 4z"/></svg>',
    "take": '<svg viewBox="0 0 24 24"><path d="M3 12l4-4 4 4M7 8v12M21 12l-4 4-4-4M17 16V4"/></svg>',
    "back": '<svg viewBox="0 0 24 24"><path d="M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6 6.6 19.5l1.2-6L3.3 9.3l6.1-.7z"/></svg>',
}


def story_html():
    """«كيف تشتغل استعارة» و«ليش استعارة»: تحت الأغراض، وتظهر بحركة مع النزول."""
    steps = [("find", "ابحث قريباً منك", "تصفّح أغراض جيرانك وكم تبعد عنك."),
             ("ask", "اطلب الغرض", "حدد عدد الأيام التي تحتاجه فيها، وتواصل مع صاحبه في المحادثة."),
             ("take", "استلم", "اتفقا على مكان التسليم، وأكّد الاستلام برمز التسليم."),
             ("back", "أرجعه وقيّم", "أرجعه في موعده لتحصل على نقاط، ولا تدفع قيمة الضمان ما دام سليماً.")]
    whys = [("w1", "وفّر مالك", "لماذا تشتري شيئاً تستخدمه مرة في السنة؟"),
            ("w2", "هدر أقل", "كل استعارة تعني غرضاً لم يُشترَ ولم يُرمَ."),
            ("w3", "قرّب جيرانك", "الحي الذي يُعير بعضه بعضاً، يعرف بعضه بعضاً."),
            ("w4", "بأمان", "قيمة ضمان، وتقييمات، وسجل لكل غرض.")]
    st_html = "".join(f'<div class="step rv-item"><div class="ic">{_STEP_IC[k]}</div><b>{t}</b><span>{x}</span></div>' for k, t, x in steps)
    w_html = "".join(f'<div class="w {c} rv-item"><b>{t}</b><span>{x}</span></div>' for c, t, x in whys)
    return (f'<section class="story"><div class="story-h"><span class="eb">أربع خطوات</span><h2>كيف تعمل استعارة؟</h2></div>'
            f'<div class="steps4">{st_html}</div>'
            f'<div class="story-h"><span class="eb">لماذا نستعير؟</span><h2>لماذا استعارة؟</h2></div><div class="why">{w_html}</div></section>')
