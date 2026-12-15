"""تصميم «استعارة» بنظام MSA، منقول من نسخة HTML كما هو: نفس الألوان والخط والمسافات والبطاقات.

Streamlit يرسم الأزرار والحقول بشكله الخاص، فهنا CSS يخليها تطابق نسخة HTML.
"""
import base64
from pathlib import Path
import html
import io
import re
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
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;700&family=IBM+Plex+Sans+Arabic:wght@400;500;600;700&display=swap');
:root{--v6:#4f29b7;--v5:#5a34c4;--v4:#6b47d6;--v7:#3b1c8c;--v9:#2a1361;--l50:#f1eeff;--l100:#e2dcfa;--l200:#d9d0f5;--tint:#e7e5ee;--t4:#57e3d8;--t2:#9fe6dc;--t1:#c9f7ef;--t05:#e4f9f6;--t7:#137a6f;--t9:#0f4f48;--r1:#fdebeb;--r2:#f2b8b5;--r7:#b3261e;--r9:#5a1f1b;--o1:#fbeadc;--o7:#8a4314;--ink:#1f1a33;--body:#2d2840;--mut:#5e5975;--faint:#645e7c;--page:#f3f3f3;--line:#d9d6e4;--s1:#5a34c4;--s2:#0c847b;--s3:#b65f25;--s4:#3673c8;--sans:"IBM Plex Sans Arabic","IBM Plex Sans",system-ui,sans-serif;--mono:"IBM Plex Mono",ui-monospace,monospace;--padx:PADX}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:var(--page)!important}
.stApp{direction:rtl;color:var(--body);font-family:var(--sans)}
.stApp p,.stApp label,.stApp input,.stApp textarea,.stApp button,.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp li,.stApp td,.stApp th,.stApp dt,.stApp dd,.stApp b{font-family:var(--sans)!important}
.stApp p{font-size:16px;line-height:1.6;margin:0}
[data-testid="stElementContainer"]:has(> div > div > style),[data-testid="stElementContainer"]:has(style:only-child){display:none!important}
header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"],[data-testid="stStatusWidget"]{display:none!important}
[data-testid="stMainBlockContainer"]{max-width:none!important;padding:0 var(--padx) 56px!important}
[data-testid="stMainBlockContainer"]>div>[data-testid="stVerticalBlock"]{gap:16px}
[data-testid="stMarkdownContainer"]{text-align:start;margin-bottom:0!important}
[data-testid="stMarkdown"],.stMarkdown{margin-bottom:0!important}
.station{margin-top:-16px}
iframe{direction:ltr}
h1,h2,h3,h4{color:var(--ink)!important;font-weight:700!important;margin:0!important;padding:0!important;line-height:1.2!important;text-wrap:balance;letter-spacing:0!important}
h1{font-size:clamp(26px,4vw,36px)!important}h2{font-size:22px!important}h3{font-size:18px!important}
[data-testid="stHeaderActionElements"],[data-testid="stHeadingWithActionElements"] a{display:none!important}
a{color:var(--v6)}
/* ---- الشريط العلوي والتبويبات ---- */
.st-key-topbar{background:var(--v7);width:calc(100% + 2 * var(--padx))!important;max-width:none!important;flex:none!important;margin-inline:calc(-1 * var(--padx))!important;padding:8px var(--padx);min-height:60px;align-items:center!important;gap:8px 14px!important;flex-wrap:wrap}
.topin{display:flex;align-items:center;gap:8px 14px;flex-wrap:wrap}
.mark{font:700 24px/1 var(--sans);color:#fff;display:inline-flex;align-items:baseline;gap:3px}
.mark i{width:8px;height:8px;border-radius:2px;background:var(--t4);display:inline-block}
.mark.big{font-size:48px}.mark.big i{width:14px;height:14px;border-radius:3px}
.hood{font-size:14px;color:var(--t1);font-weight:600;display:inline-flex;gap:6px;align-items:center}
.vbadge{font-size:13px;background:rgba(87,227,216,.18);color:var(--t1);border-radius:999px;padding:1px 8px}
.st-key-topbar .swl p{color:var(--l100)!important;font-size:14px}
.st-key-topbar [data-testid="stSelectbox"]{width:190px}
.st-key-topbar [data-testid="stSelectbox"] [role="group"]{background:var(--v6)!important;border-color:rgba(255,255,255,.35)!important;min-height:38px}
.st-key-topbar [data-testid="stSelectbox"] input{color:#fff!important;-webkit-text-fill-color:#fff}
.st-key-topbar [data-testid="stSelectbox"] svg{fill:#fff!important;color:#fff!important}
.st-key-navbar{position:sticky;top:0;z-index:20;background:#fff;border-bottom:1px solid var(--line);width:calc(100% + 2 * var(--padx))!important;max-width:none!important;flex:none!important;margin-inline:calc(-1 * var(--padx))!important;margin-top:-16px;padding:0 var(--padx);gap:2px!important;flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:none}
.st-key-navbar [data-testid="stElementContainer"]{width:auto!important;flex:none}
.stApp .st-key-navbar .stButton button{background:none!important;border:0!important;border-bottom:3px solid transparent!important;border-radius:0!important;min-height:52px!important;padding:0 13px!important;color:var(--mut)!important;box-shadow:none!important}
.stApp .st-key-navbar .stButton button p{font-weight:600!important;color:inherit!important;font-size:16px!important;text-decoration:none!important}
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
.glass{position:relative;z-index:1;border-radius:var(--r-l);padding:22px 24px;background:rgba(255,255,255,.06);box-shadow:inset 0 0 0 1px rgba(255,255,255,.14);color:var(--l100)}
.glass .lbl{display:inline-flex;align-items:center;gap:8px;color:#f1eeff;font-weight:500;font-size:14px}
.glass .lbl::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--t4);flex:none}
.gstats{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:12px}
.gstats b{display:block;color:#fff;font:500 clamp(24px,2.4vw,30px)/1.1 var(--sans)}
.gstats span:not(.num){font-size:14px;color:#f1eeff}
.gnote{display:block;margin-top:12px;font-size:13px;color:var(--l100)}
.px{position:absolute;inset-inline-end:max(4vw,16px);bottom:0;width:90px;height:60px;pointer-events:none;z-index:0;opacity:.5}
.px i{position:absolute;border-radius:3px;background:var(--v5)}
.px i:nth-child(1){width:24px;height:24px;left:0;bottom:0}.px i:nth-child(2){width:16px;height:16px;left:28px;bottom:0;background:var(--v4)}
.px i:nth-child(3){width:16px;height:16px;left:0;bottom:28px;background:var(--v4)}.px i:nth-child(4){width:10px;height:10px;left:48px;bottom:20px;background:var(--t4)}
.st-key-hero [data-testid="stElementContainer"]:has(.px){position:absolute!important;inset:auto auto 0 0;width:0!important}
.prof{display:flex;flex-wrap:wrap;gap:18px;align-items:center;position:relative;z-index:1}
.avatar{width:68px;height:68px;border-radius:12px;background:var(--t4);color:var(--ink);display:grid;place-items:center;font:700 30px var(--sans);flex:none}
.pstats{display:flex;gap:28px;flex-wrap:wrap;margin-top:8px}.pstats b{display:block;color:#fff;font:500 24px/1.15 var(--sans)}
/* ---- الأزرار ---- */
.stButton button,.stFormSubmitButton button,.stLinkButton a,[data-testid="stPopover"] button{font:600 16px/1.2 var(--sans)!important;min-height:44px;padding:10px 18px!important;border-radius:var(--r-s)!important;border:2px solid var(--line)!important;background:#fff!important;color:var(--v6)!important;box-shadow:none!important}
.stButton button p,.stFormSubmitButton button p,.stLinkButton a p,[data-testid="stPopover"] button p{font-weight:600!important;color:inherit!important;font-size:inherit!important}
.stApp .stButton [data-testid="stBaseButton-primary"] p,.stApp [data-testid="stBaseButton-primaryFormSubmit"] p{font-weight:700!important}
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
[data-testid="stWidgetLabel"] p,.stApp label p{font-weight:600!important;color:var(--ink)!important;font-size:15px!important}
[data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stDateInputField"],[data-testid="stSelectbox"] [role="group"]{border:1.5px solid var(--line)!important;border-radius:var(--r-s)!important;background:#fff!important;min-height:44px}
.stApp input,.stApp textarea{font-size:16px!important;color:var(--ink)!important}
[data-testid="stTextInputRootElement"]:focus-within,[data-testid="stTextAreaRootElement"]:focus-within{border-color:var(--v6)!important;outline:3px solid var(--l200)}
[data-testid="stRadio"] label{direction:rtl}
.code-in input{font:700 24px var(--mono)!important;letter-spacing:.3em;text-align:center;direction:ltr}
/* ---- الحاويات ---- */
[class*="st-key-box"],[class*="st-key-rq-"],[class*="st-key-need-"],[class*="st-key-al-"],[class*="st-key-tl-"]{background:#fff;border-radius:var(--r-m);padding:18px;box-shadow:var(--sh);gap:14px!important}
[class*="st-key-rq-"].late{border:1.5px solid var(--r2)}
[class*="st-key-act-"]{border-top:1px solid var(--line);padding-top:14px;gap:12px!important}
[class*="st-key-confirm"]{background:var(--t05)!important;border:2px solid var(--t2)}
[class*="st-key-card-"]{background:#fff;border-radius:var(--r-m);box-shadow:var(--sh);overflow:hidden;position:relative;gap:0!important;border:1.5px solid transparent}
@media (hover:hover){[class*="st-key-card-"]:hover{border-color:var(--l200)}}
[class*="st-key-card-"] [data-testid="stElementContainer"]:has(.stButton){position:absolute!important;inset:0;z-index:3;width:100%!important;height:100%}
[class*="st-key-card-"] .stButton,[class*="st-key-card-"] .stButton button{width:100%!important;height:100%!important;opacity:0}
[class*="st-key-bc-"]{background:var(--page);border-radius:var(--r-s);position:relative;gap:0!important}
@media (hover:hover){[class*="st-key-bc-"]:hover{background:var(--l50)}}
[class*="st-key-bc-"] [data-testid="stElementContainer"]:has(.stButton){position:absolute!important;inset:0;z-index:3;width:100%!important;height:100%}
[class*="st-key-bc-"] .stButton,[class*="st-key-bc-"] .stButton button{width:100%!important;height:100%!important;opacity:0}
[class*="st-key-col3-"]{background:#fff;border-radius:var(--r-m);box-shadow:var(--sh);padding:12px;gap:10px!important}
[class*="st-key-seg"]{background:#fff;border-radius:var(--r-s);padding:4px;box-shadow:var(--sh);gap:0!important;width:fit-content!important;flex-wrap:nowrap!important}
[class*="st-key-seg"] [data-testid="stElementContainer"]{width:auto!important}
.stApp [class*="st-key-seg"] .stButton button{border:0!important;border-radius:var(--r-xs)!important;min-height:40px!important;padding:0 16px!important;color:var(--mut)!important;background:none!important}
.stApp [class*="st-key-seg"] .stButton [data-testid="stBaseButton-primary"]{background:var(--v6)!important;color:#fff!important}
[class*="st-key-chips"]{gap:8px!important;flex-wrap:nowrap!important;overflow-x:auto;padding-bottom:4px}
[class*="st-key-chips"] [data-testid="stElementContainer"]{width:auto!important;flex:none}
.stApp [class*="st-key-chips"] .stButton button{border-radius:999px!important;min-height:40px!important;padding:0 14px!important;border:1.5px solid var(--line)!important;color:var(--body)!important;background:#fff!important}
.stApp [class*="st-key-chips"] .stButton [data-testid="stBaseButton-primary"]{background:var(--v6)!important;border-color:var(--v6)!important;color:#fff!important}
[class*="st-key-chips"] button p{font-size:15px!important}
.st-key-mapwrap{position:relative;border-radius:var(--r-m);overflow:hidden;background:#fff;box-shadow:var(--sh);gap:0!important}
.st-key-mapwrap [data-testid="stElementContainer"]:has(.maphint){position:absolute!important;top:10px;left:0;right:0;z-index:5;pointer-events:none;width:100%!important}
.maphint{margin-inline:auto;width:fit-content;max-width:calc(100% - 20px);background:var(--ink);color:#fff;font-weight:600;font-size:14px;padding:8px 16px;border-radius:999px;text-align:center}
/* ---- عناصر منقولة من نسخة HTML ---- */
.card-in .pic{aspect-ratio:4/3;background:var(--tint);display:grid;place-items:center;color:var(--v6);overflow:hidden}
.pic img,.bigpic img,.rqpic img{width:100%;height:100%;object-fit:cover}
.pic svg{width:42%;height:auto}.bigpic svg{width:38%}.rqpic svg{width:62%}
.ico{fill:none;stroke:currentColor;stroke-width:3;stroke-linecap:round;stroke-linejoin:round}
.cb{padding:12px 14px 16px;display:grid;gap:4px}
.cb h3{font-size:18px!important}
.meta{font-size:13px;color:var(--mut);font-weight:500}
.own{font-size:14px;color:var(--mut)}
.tags{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px}
.pill{font-size:13px;font-weight:600;border-radius:999px;padding:3px 10px;background:var(--tint);color:var(--body);white-space:nowrap;width:fit-content;display:inline-block}
.pill.ok{background:var(--t05);color:var(--t7)}.pill.busy{background:var(--l50);color:var(--v6)}.pill.bad{background:var(--r1);color:var(--r7)}.pill.out{background:var(--o1);color:var(--o7)}.pill.wo{background:#fde8f1;color:#8c1d4f}
.bigpic,.rqpic{background:var(--tint);display:grid;place-items:center;color:var(--v6);overflow:hidden}
.bigpic{aspect-ratio:4/3;border-radius:var(--r-l);box-shadow:var(--sh)}
.rqpic{width:72px;height:72px;border-radius:var(--r-s);flex:none}
.facts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:0}
.facts div{background:#fff;border-radius:var(--r-s);padding:10px 12px;box-shadow:var(--sh)}
.facts dt{font-size:13px;color:var(--mut)}.facts dd{margin:0;font-weight:700;color:var(--ink);white-space:nowrap}
.note{border-radius:var(--r-m);padding:14px 16px;border:2px solid;display:grid;gap:4px}
.note.fix{background:var(--t05);border-color:var(--t2);color:var(--t9)}.note.fix b{color:var(--t7)}
.note.bad{background:var(--r1);border-color:var(--r2);color:var(--r9)}.note.bad b{color:var(--r7)}
.callout{background:var(--tint);border-radius:var(--r-m);padding:16px 18px;display:grid;gap:6px}.callout b{color:var(--ink)}
.call{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center;justify-content:space-between;background:var(--t05);border:2px solid var(--t2);border-radius:var(--r-m);padding:16px 18px}
.call b{color:var(--t9);font-size:20px}.call .num{font:500 24px var(--mono);color:var(--ink);direction:ltr;unicode-bidi:isolate}
.hint{font-size:14px;color:var(--mut)}
.demo{font-size:13px;color:var(--mut);background:var(--tint);border-radius:var(--r-xs);padding:4px 10px;width:fit-content}
.err{color:var(--r7);font-weight:700;font-size:14px}
.rqh{display:grid;grid-template-columns:72px minmax(0,1fr);gap:14px;align-items:center}
.steps{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px}
.steps li{display:flex;align-items:center;gap:8px;font-size:14px;color:var(--faint);font-weight:600}
.steps li.done,.steps li.cur{color:var(--ink)}
.bdg{flex:none;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font:700 15px var(--sans);color:#fff;background:#ececf2;text-shadow:0 1px 1px rgba(0,0,0,.25)}
.steps li:not(.done):not(.cur) .bdg{color:var(--mut);text-shadow:none;background:#ececf2}
.steps li.cur .bdg{box-shadow:0 0 0 4px var(--l200)}
.s1{background:var(--s1)}.s2{background:var(--s2)}.s3{background:var(--s3)}.s4{background:var(--s4)}
.codebox{display:flex;flex-wrap:wrap;align-items:center;gap:16px;background:var(--v9);border-radius:var(--r-m);padding:16px 18px}
.codebox b{font:700 clamp(32px,6vw,44px)/1 var(--mono)!important;color:var(--t4);letter-spacing:.18em;direction:ltr}
.codebox span{display:block;font-size:13px;color:var(--t1);font-weight:600;margin-bottom:6px}
.codebox p{flex:1 1 220px;color:var(--l100)!important;font-size:15px!important}
.far{margin-top:8px!important;display:inline-block;background:var(--t05);color:var(--t9);border-radius:999px;padding:3px 12px;font-size:15px!important}.far b{color:var(--t9)}
.st-key-cookiejar{display:none!important}
.coll{display:flex;gap:12px;align-items:center;background:var(--page);border-radius:var(--r-s);padding:10px}
.coll img{width:56px;height:42px;object-fit:cover;border-radius:8px;flex:none}.coll b{display:block;color:var(--ink)}.coll span{font-size:14px;color:var(--mut)}
.ba{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:12px}.ba figure{margin:0}
.thumbs{display:grid;grid-template-columns:1fr 1fr;gap:6px}.thumbs img{aspect-ratio:4/3;object-fit:cover;border-radius:var(--r-xs);width:100%}
.ba figcaption{font-size:13px;color:var(--mut);margin-top:4px;font-weight:500}
.sirahead{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:end;gap:12px;border-bottom:1px solid var(--line);padding-bottom:12px}
.served{display:flex;align-items:baseline;gap:10px}.served b{font-size:30px;line-height:1;color:var(--v6)}.served span{color:var(--mut);font-size:15px}
.tlh{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center}.tlh span{color:var(--mut);font-size:14px}
.needh{display:flex;gap:12px;align-items:center}.needh .rqpic{width:52px;height:52px}
.board-h{display:flex;align-items:center;gap:8px;font-size:17px;font-weight:600;color:var(--ink);padding:4px 4px 8px;border-bottom:1px solid var(--line)}
.board-h .n{margin-inline-start:auto;color:var(--mut);font-size:15px}
.dot{width:12px;height:12px;border-radius:3px;flex:none;display:inline-block}
.bc{display:grid;grid-template-columns:52px minmax(0,1fr);gap:10px;align-items:center;padding:8px}
.bc .rqpic{width:52px;height:52px;border-radius:var(--r-xs)}.bc b{display:block;color:var(--ink);font-size:15px;line-height:1.3}.bc span{font-size:13px;color:var(--mut)}
.chath{display:flex;gap:12px;align-items:center}.chath .rqpic{width:52px;height:52px}.chath b{color:var(--ink);font-size:17px}
.msgs{display:flex;flex-direction:column;gap:8px}
.msg{max-width:78%;padding:10px 14px;border-radius:var(--r-m);background:#fff;box-shadow:var(--sh);align-self:flex-end;font-size:15px}
.msg.me{align-self:flex-start;background:var(--v6);color:#fff}
.msg time{display:block;font-size:12px;opacity:.75;margin-top:2px}
.msg .loc{display:grid;gap:4px;margin-top:6px;background:#fff;color:var(--ink);border-radius:var(--r-xs);padding:8px 10px}
.st-key-msgsbox{background:var(--page)!important;border-radius:0;padding:16px!important}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:14px}
.kpi{background:#fff;border-radius:var(--r-m);padding:16px;box-shadow:var(--sh)}
.kpi b{display:block;font-size:clamp(28px,4vw,38px);line-height:1.1;color:var(--ink);white-space:nowrap}.kpi>span{font-size:14px;color:var(--mut)}
.bar{display:grid;grid-template-columns:minmax(0,13em) minmax(0,1fr) 7.5em;gap:12px;align-items:center;margin:8px 0}
.bar .lab{font-weight:600;color:var(--ink);font-size:15px}.bar .lab small{display:block;font-weight:400;color:var(--mut);font-size:13px}
.track{height:28px;background:var(--page);border-radius:999px;overflow:hidden}.fill{height:100%;border-radius:999px;background:var(--s1)}
.bar .val{font-weight:700;color:var(--ink);white-space:nowrap;font-variant-numeric:tabular-nums}
.tbl{background:#fff;border-radius:var(--r-m);box-shadow:var(--sh);overflow:hidden;overflow-x:auto}
.tbl table{width:100%;border-collapse:collapse;background:#fff}.tbl th,.tbl td{padding:10px 12px;text-align:start;border-bottom:1px solid var(--line)}
.tbl th{font-size:14px;color:var(--mut);font-weight:600}.n{text-align:end;font-variant-numeric:tabular-nums;white-space:nowrap}
.gloss{display:grid;gap:12px;margin:0}.gloss dt{font-weight:700;color:var(--ink)}.gloss dd{margin:0;color:var(--body);font-size:15px}
.list{display:grid;gap:8px;padding-inline-start:22px;margin:0}
.how{list-style:none;padding:0;margin:24px 0 0;display:grid;gap:14px}.how li{display:flex;gap:12px;align-items:center;color:#fff;font-size:17px}
.maplegend{display:flex;flex-wrap:wrap;gap:14px;font-size:13px;color:var(--mut)}
.maplegend i{display:inline-block;width:12px;height:12px;border-radius:3px;margin-inline-end:6px;vertical-align:-1px}
.foot{padding:20px 0 0;color:var(--faint);font-size:13px;text-align:center}
.stApp [class*="st-key-rate-"] .stButton button{width:48px;height:48px;min-height:48px;border-radius:50%!important;padding:0!important;color:var(--ink)!important}
@media (hover:hover){.stApp [class*="st-key-rate-"] .stButton button:hover{background:var(--v6)!important;border-color:var(--v6)!important;color:#fff!important}}
[class*="st-key-codein"] input{font:700 24px var(--mono)!important;letter-spacing:.3em;text-align:center;direction:ltr}
.st-key-msgsbox{border-radius:var(--r-m)}
[data-testid="stForm"]{border:0!important;padding:0!important}
[data-testid="stExpander"] details{border-radius:var(--r-m);border-color:var(--line);background:#fff}
[data-testid="stToast"]{background:var(--ink)!important;color:#fff!important;border-radius:var(--r-s)!important}
[data-testid="stToast"] p{color:#fff!important;font-weight:600!important}
@media(max-width:640px){.bar{grid-template-columns:minmax(0,1fr) max-content}.bar .track{grid-column:1/-1;grid-row:2}.steps li{flex-direction:column;align-items:flex-start;gap:4px;font-size:13px}.ba{grid-template-columns:minmax(0,1fr)}.msg{max-width:88%}.facts{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
FXCSS</style>
""".replace("PADX", PADX)

# ---------- الحركة والألوان: دخول ناعم، رفعة عند المرور، لون لكل نوع، وعدّاد للأرقام ----------
_FX = """
@keyframes ist-soft{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@keyframes ist-grow{from{transform:scaleX(0)}to{transform:none}}
/* صورة الغرض: نفس اللون الهادي في كل مكان (البطاقة، «مقترح لك»، صفحة الغرض، الطلبات). ألوان الأنواع للأزرار بس */
.pic,.rqpic,.bigpic{background:linear-gradient(160deg,#f4f1ff,#ece7fb)!important;color:var(--v5)!important}
/* البطاقات والصفوف اللي تنضغط */
[class*="st-key-card-"]:has(button:focus-visible),[class*="st-key-bc-"]:has(button:focus-visible){outline:2.5px solid var(--v4);outline-offset:2px}
/* الصورة تكبر داخل إطارها: 600ms دخول و400ms خروج */
.card-in .pic>*{transition:transform var(--m-image-out) var(--ease-out)}
[class*="st-key-bc-"]{transition:background-color var(--m-in) var(--ease),box-shadow var(--m-in) var(--ease)}
.stButton button,.stFormSubmitButton button,.stLinkButton a,[data-testid="stPopover"] button{transition:transform var(--m-press) var(--ease),background-color var(--m-in) var(--ease),border-color var(--m-in) var(--ease),color var(--m-in) var(--ease)}
/* أزرار الأنواع: لون النوع الخفيف عند المرور والاختيار */
CHIPS
@media (prefers-reduced-motion:no-preference){
/* أشرطة الميزان تمتد مرة وحدة. (دفتر الأرقام نفسه ثابت من أول رسمة؛ أرقامه بس تستقر في لحظة الدخول تحت) */
.fill{transform-origin:right center;animation:ist-grow .6s var(--ease) .1s backwards}
/* المرور (ماوس بس): البطاقة نفسها ثابتة تحت المؤشر، والسطح اللي داخلها يرتفع 2px والصورة تكبر 1.03 داخل إطارها */
@media (hover:hover) and (pointer:fine){
[class*="st-key-card-"]:hover .card-in{transform:translateY(-2px);box-shadow:var(--sh-2)}
[class*="st-key-card-"]:hover .pic>*{transform:scale(1.03);transition-duration:var(--m-image)}
}
/* الضغط (scale .98) في core/fx.py: يغطي الماوس واللمس مرة وحدة بدون ما يتضاعف */
.stButton button:active,.stFormSubmitButton button:active,.stLinkButton a:active,[data-testid="stPopover"] button:active{transform:scale(.98)}
}
"""

# ---------- الطبقة الفخمة: عمق ناعم، زجاج خفيف، ضغطة محسوسة على الجوال، ومسافات أريح ----------
# كل التأثيرات بـ transform و opacity بس، والـ blur على عنصرين بس (الشريط والصندوق الزجاجي) عشان الجوال يبقى سريع.
# ما نحط letter-spacing على العربي لأنه يقطّع الحروف المتصلة؛ التضييق على الأرقام بس.
_LUX = """
:root{--page:#f6f5fa;--surf:#fff;--hair:rgba(42,19,97,.08);--hair2:rgba(42,19,97,.14);
/* مقاسات الزوايا: عائلة وحدة (أزرار وحقول s، بطاقات m، الصورة الكبيرة واللوحة l) */
--r-xs:10px;--r-s:14px;--r-m:18px;--r-l:24px;--rad:var(--r-m);--rad-s:var(--r-s);
/* المادة (فخامة تقنية): كل سطح = حد شعري + لمعة 1px من فوق (الضوء جاي من فوق) + ظل ناعم. sh-2 للبطاقات اللي تنضغط عند المرور بس */
--hi:inset 0 1px 0 rgba(255,255,255,.75);
--sh:0 0 0 1px var(--hair),var(--hi),0 1px 2px rgba(31,16,77,.04),0 8px 24px -14px rgba(42,19,97,.16);
--sh-2:0 0 0 1px var(--hair2),var(--hi),0 2px 4px rgba(31,16,77,.05),0 16px 32px -16px rgba(42,19,97,.24);
--sh-3:var(--sh-2);
/* الزجاج: للأشياء اللي تطفو فوق المحتوى بس (الشريط العلوي، القائمة الجانبية، دفتر الأرقام) */
--glass:rgba(255,255,255,.72);--blur:blur(18px) saturate(1.4);
/* الإيقاع: 20 بين العناصر، و64 بين الأقسام (32 في الجوال) */
--gap:20px;--sec:64px;
/* الحركة: مدد قصيرة ومنحنى واحد بدون ارتداد. ease-out للحظة الدخول الوحيدة */
--m-in:160ms;--m-out:120ms;--m-press:90ms;--m-panel:220ms;--m-page:240ms;--m-image:600ms;--m-image-out:400ms;
--ease:cubic-bezier(.2,.8,.2,1);--ease-out:cubic-bezier(.16,1,.3,1);
/* حبيبات ناعمة جداً (feTurbulence) فوق التدرج البنفسجي */
--grain:url("data:image/svg+xml;charset=utf-8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix values='1.2 1.2 1.2 0 -1.3 1.2 1.2 1.2 0 -1.3 1.2 1.2 1.2 0 -1.3 0 0 0 0 1'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
/* الواجهة: نفس التدرج البنفسجي، ومصدر ضوء واحد ناعم فوق يمين */
--hero:radial-gradient(55% 85% at 96% -8%,rgba(232,226,255,.30),rgba(232,226,255,.08) 45%,transparent 68%),radial-gradient(60% 90% at 0% 100%,rgba(122,86,232,.5),transparent 65%),linear-gradient(155deg,#5a34c4 0%,#4f29b7 38%,#3b1c8c 78%,#2a1361 100%)}
[data-testid="stLayoutWrapper"]:has(>.st-key-cookiejar),[data-testid="stElementContainer"]:has(>[data-testid="stHtml"]>style:only-child){display:none!important}
html,.stApp{-webkit-tap-highlight-color:transparent;-webkit-text-size-adjust:100%;text-size-adjust:100%}
.stApp{-webkit-font-smoothing:antialiased;-moz-osx-font-smoothing:grayscale;text-rendering:optimizeLegibility}
.stApp button,.stApp a,.stApp [role="button"],.stApp label,.stApp summary{-webkit-tap-highlight-color:transparent;touch-action:manipulation}
.stApp ::selection{background:rgba(87,227,216,.35)}
/* أسطح المتصفح من ألوان الموقع: المؤشر في الحقول، شريط التمرير، وخط الروابط */
.stApp input,.stApp textarea{caret-color:var(--v6)}
html,[data-testid="stMain"]{scrollbar-color:rgba(79,41,183,.28) transparent}
@media (pointer:fine){[data-testid="stMain"]{scrollbar-width:thin}}
.stApp a{text-underline-offset:3px;text-decoration-thickness:1px}
/* الخط بسلطة: درجات واضحة بدون أحجام متقاربة. واجهة الرئيسية 38–64، عنوان الغرض 34–52، عنوان الصفحة 30–40، القسم 24–28، البطاقة 18، النص 16، الثانوي 15، الصغير 13 */
.stApp p{line-height:1.75;text-wrap:pretty}
h1,h2,h3,h4{line-height:1.3!important}
h1{font-size:clamp(30px,3.6vw,40px)!important;line-height:1.2!important}
h2{font-size:clamp(24px,2.1vw,28px)!important;font-weight:600!important}
h3{font-size:18px!important;font-weight:600!important;line-height:1.4!important}
.hint{font-size:15px;line-height:1.7;color:var(--mut)}
.gstats b,.kpi b,.pstats b,.served b,.facts dd,.val,.n,.pill,.call .num,.board-h .n,.tbl td,.num{font-variant-numeric:tabular-nums lining-nums}
/* الأرقام بخط Plex Mono: الصفر في خط العربي ينرسم مثل حرف o */
.num{font-family:var(--mono)!important;font-weight:500;font-variant-numeric:tabular-nums;direction:ltr;unicode-bidi:isolate;letter-spacing:0}
.stApp :is(h1,h2,h3,h4,h5,h6),.stApp :is(h1,h2,h3,h4,h5,h6) *{letter-spacing:0!important}
/* الشريط العلوي: زجاج بنفسجي وحد شعري تحت. في الكمبيوتر يثبت فوق والمحتوى يمر تحته (عشان كذا زجاج)، وفي الجوال يمشي مع الصفحة */
.st-key-topbar{background:linear-gradient(180deg,rgba(30,2,108,.86),rgba(24,0,92,.84))!important;-webkit-backdrop-filter:var(--blur);backdrop-filter:var(--blur);
  box-shadow:inset 0 -1px 0 rgba(255,255,255,.1);padding-top:max(8px,env(safe-area-inset-top))!important;transition:box-shadow var(--m-panel) var(--ease)}
@media (min-width:901px){.stApp:not(:has(.st-key-navbar)) [data-testid="stLayoutWrapper"]:has(>.st-key-topbar){position:sticky;top:0;z-index:30}
  .stApp:not(:has(.st-key-navbar)) [data-testid="stMain"]{scroll-padding-top:84px}
  .rv-scrolled .st-key-topbar{box-shadow:inset 0 -1px 0 rgba(255,255,255,.1),0 10px 28px -18px rgba(16,6,48,.6)}}
@media (max-width:900px){.st-key-topbar{-webkit-backdrop-filter:none;backdrop-filter:none;background:linear-gradient(180deg,#341a7c,#2a1361)!important}}
.hood{color:var(--t2)}
/* التبويبات: زجاج خفيف ومؤشر ناعم تحت التبويب المختار */
.st-key-navbar{background:rgba(255,255,255,.86)!important;-webkit-backdrop-filter:saturate(180%) blur(14px);backdrop-filter:saturate(180%) blur(14px);border-bottom:1px solid var(--hair)!important;box-shadow:0 10px 24px -20px rgba(42,19,97,.45)}
.stApp .st-key-navbar .stButton button{position:relative;transition:color .2s ease,background-color .2s ease!important}
.stApp .st-key-navbar [class*="st-key-navon"] .stButton button{border-bottom-color:transparent!important}
.stApp .st-key-navbar .stButton button::after{content:"";position:absolute;inset-inline:10px;bottom:0;height:3px;border-radius:3px 3px 0 0;background:linear-gradient(90deg,var(--v4),var(--v6));transform:scaleX(0);transition:transform .35s var(--ease)}
.stApp .st-key-navbar [class*="st-key-navon"] .stButton button::after{transform:none}
.stApp .st-key-navbar .stButton button:active{background:var(--l50)!important;color:var(--v6)!important}
/* الواجهة البنفسجية («المحطة»): نفس التدرج، حبيبات ناعمة جداً، مصدر ضوء واحد فوق يمين، ولمعة 1px على حافتها السفلية */
.station,.st-key-hero{background:var(--hero);isolation:isolate;border-radius:0 0 clamp(22px,3vw,36px) clamp(22px,3vw,36px);
  box-shadow:inset 0 -1px 0 rgba(255,255,255,.18),0 18px 40px -28px rgba(42,19,97,.7)}
.station::before,.st-key-hero::before{content:"";position:absolute;inset:0;z-index:0;pointer-events:none;border-radius:inherit;background:var(--grain) 0 0/180px 180px;opacity:.07}
.station::after,.st-key-hero::after{content:none}
.st-key-hero{padding-block:clamp(40px,6vw,88px)!important}
.station h1{font-size:clamp(30px,3.6vw,40px)!important;line-height:1.2!important}
.st-key-hero h1{font-size:clamp(38px,5.2vw,64px)!important;line-height:1.12!important;font-weight:700!important}
.sub,.sub p{color:rgba(226,220,250,.92)!important;line-height:1.75!important;font-size:18px!important;max-width:52ch}
.st-key-hero .sub{margin-top:16px!important}
/* صفحة الدخول: نفس التدرج البنفسجي خلفية، وفوقه بطاقة زجاجية في النص عليها علامة استعارة. الملاحظتين تحت على الصفحة */
.st-key-authstage{background:var(--hero);position:relative;isolation:isolate;overflow:hidden;width:calc(100% + 2 * var(--padx))!important;max-width:none!important;flex:none!important;
  margin-inline:calc(-1 * var(--padx))!important;margin-top:-16px;padding:clamp(16px,2.4vw,28px) var(--padx) clamp(48px,7vw,96px)!important;align-items:center!important;gap:16px!important;
  border-radius:0 0 clamp(22px,3vw,36px) clamp(22px,3vw,36px);box-shadow:inset 0 -1px 0 rgba(255,255,255,.18),0 18px 40px -28px rgba(42,19,97,.7)}
.st-key-authstage::before{content:"";position:absolute;inset:0;z-index:0;pointer-events:none;background:var(--grain) 0 0/180px 180px;opacity:.07}
.st-key-authstage>*{position:relative;z-index:1}
.st-key-authstage>[data-testid="stElementContainer"]:has(.st-key-back-guest),.st-key-authstage .st-key-back-guest{align-self:flex-start;width:auto!important}
.stApp .st-key-authstage .st-key-back-guest .stButton button{color:#fff!important}
.stApp .st-key-authstage .st-key-back-guest .stButton button p{color:#fff!important}
.st-key-authstage [data-testid="stLayoutWrapper"]:has(>.st-key-box-auth){width:min(100%,480px)!important;flex:none!important}
.stApp .st-key-box-auth{width:100%!important;border-radius:var(--r-l)!important;padding:clamp(24px,3.4vw,36px)!important;gap:18px!important;
  background:rgba(255,255,255,.86)!important;-webkit-backdrop-filter:blur(18px) saturate(1.2);backdrop-filter:blur(18px) saturate(1.2);
  box-shadow:0 0 0 1px rgba(255,255,255,.55),inset 0 1px 0 #fff,0 32px 64px -32px rgba(16,6,48,.65)!important}
.authhead{display:grid;justify-items:center;text-align:center;gap:10px;margin-bottom:4px}
.authhead .mark{color:var(--ink);font-size:28px}.authhead .mark i{width:9px;height:9px;background:var(--t4)}
.authhead .hint{max-width:40ch}
.st-key-box-auth :is(.st-key-li-go,.st-key-su-go),.st-key-box-auth :is(.st-key-li-go,.st-key-su-go) button{width:100%!important}
.st-key-box-auth [class*="st-key-segauth"],.st-key-box-auth [data-testid="stElementContainer"]:has([class*="st-key-segauth"]){align-self:center}
.authnotes{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:var(--gap);max-width:980px;margin:calc(var(--sec) / 2) auto 0}
@media (max-width:760px){.authnotes{grid-template-columns:minmax(0,1fr)}}
/* دفتر الأرقام: زجاج يطفو فوق التدرج (حد شعري + لمعة فوق)، والأرقام بحجمها الهادئ (مو قالب «الرقم الكبير») */
.glass{background:linear-gradient(180deg,rgba(255,255,255,.11),rgba(255,255,255,.05));-webkit-backdrop-filter:blur(18px) saturate(1.1);backdrop-filter:blur(18px) saturate(1.1);
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.16),inset 0 1px 0 rgba(255,255,255,.24),0 24px 48px -28px rgba(16,6,48,.55);padding:24px 26px}
.gstats{gap:0;margin-top:16px}
.gstats>div{padding-inline:16px;border-inline-start:1px solid rgba(255,255,255,.14);min-width:0}
.gstats>div:first-child{border-inline-start:0;padding-inline-start:0}
.gstats b{white-space:nowrap}
.gstats span:not(.num){display:block;margin-top:6px;font-size:13px}
/* صفحة حسابي */
.avatar{border-radius:var(--r-m);background:var(--t4);box-shadow:inset 0 0 0 1px rgba(15,79,72,.12)}
.pstats{gap:10px;margin-top:14px}
.pstats>div{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);border-radius:var(--r-s);padding:10px 16px;min-width:88px}
.pstats span:not(.num){font-size:13px;color:#f1eeff}
/* الأزرار (فخامة تقنية): زر واحد معبّى لكل شاشة.
   الأساسي: تدرج خفيف من نفس اللون (v5 فوق ← v6 تحت) + لمعة 1px فوق + حد أغمق 1px. المرور: درجة أفتح. الضغط: scale(.98).
   الثانوي: سطح + حد شعري + لمعة فوق. اللون يتغير بـ background-color فالانتقال ناعم، والتدرج طبقة بيضاء شفافة ثابتة فوقه */
.stButton button,.stFormSubmitButton button,.stLinkButton a,[data-testid="stPopover"] button{border-radius:var(--r-s)!important;min-height:46px;transition:transform var(--m-press) var(--ease),background-color var(--m-in) var(--ease),border-color var(--m-in) var(--ease),color var(--m-in) var(--ease),box-shadow var(--m-in) var(--ease)!important}
.stApp .stButton [data-testid="stBaseButton-secondary"],.stApp .stLinkButton a,.stApp .stFormSubmitButton [data-testid="stBaseButton-secondaryFormSubmit"],.stApp [data-testid="stPopover"] [data-testid="stBaseButton-secondary"]{border:1px solid var(--hair2)!important;background:linear-gradient(180deg,rgba(255,255,255,.9),rgba(255,255,255,0)) #fbfaff!important;box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(31,16,77,.06)!important}
.stApp .stButton [data-testid="stBaseButton-primary"],.stApp [data-testid="stBaseButton-primaryFormSubmit"]{background:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,0)) var(--v6)!important;border:1px solid var(--v7)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.2),0 1px 2px rgba(31,16,77,.16),0 6px 14px -8px rgba(42,19,97,.45)!important}
.stApp [class*="st-key-teal"] .stButton button{background:linear-gradient(180deg,rgba(255,255,255,.22),rgba(255,255,255,0)) var(--t4)!important;border:1px solid #38c2b6!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.5),0 1px 2px rgba(16,6,48,.18),0 6px 14px -8px rgba(16,6,48,.5)!important}
.stApp [class*="st-key-ghost"] .stButton button:not([data-testid="stBaseButton-tertiary"]){background:linear-gradient(180deg,rgba(255,255,255,.06),rgba(255,255,255,0)) rgba(255,255,255,.06)!important;border:1px solid rgba(255,255,255,.3)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.14)!important}
.stApp [class*="st-key-danger"] .stButton button{border:1px solid var(--r2)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.6)!important}
.stApp [class*="st-key-back"] .stButton button{box-shadow:none!important;background:none!important}
@media (hover:hover){
.stApp .stButton [data-testid="stBaseButton-secondary"]:hover,.stApp .stLinkButton a:hover{border-color:var(--l200)!important;background-color:#f6f3ff!important}
.stApp .stButton [data-testid="stBaseButton-primary"]:hover,.stApp [data-testid="stBaseButton-primaryFormSubmit"]:hover{background-color:var(--v5)!important;border-color:var(--v6)!important}
.stApp [class*="st-key-teal"] .stButton button:hover{background-color:#6eebe1!important}
.stApp [class*="st-key-ghost"] .stButton button:not([data-testid="stBaseButton-tertiary"]):hover{background-color:rgba(255,255,255,.12)!important;border-color:rgba(255,255,255,.42)!important}
}
.stApp .stButton [data-testid="stBaseButton-secondary"]:active,.stApp .stLinkButton a:active{background-color:var(--l50)!important;border-color:var(--l200)!important}
.stApp .stButton [data-testid="stBaseButton-primary"]:active,.stApp [data-testid="stBaseButton-primaryFormSubmit"]:active{background-color:var(--v7)!important;border-color:var(--v9)!important;box-shadow:inset 0 1px 0 rgba(255,255,255,.12),0 1px 2px rgba(31,16,77,.16)!important}
.stApp [class*="st-key-teal"] .stButton button:active{background-color:#46d4c9!important}
.stApp [class*="st-key-ghost"] .stButton button:not([data-testid="stBaseButton-tertiary"]):active{background-color:rgba(255,255,255,.18)!important}
.stApp .stButton [data-testid="stBaseButton-tertiary"]:active{opacity:.6}
.stApp .stButton button:focus-visible,.stApp .stFormSubmitButton button:focus-visible,.stApp .stLinkButton a:focus-visible,.stApp [data-testid="stPopover"] button:focus-visible{outline:2.5px solid var(--v4)!important;outline-offset:2px!important}
.st-key-topbar .stButton button:focus-visible,.station .stButton button:focus-visible,.st-key-hero .stButton button:focus-visible{outline-color:var(--t4)!important}
.stApp a:focus-visible,.stApp summary:focus-visible{outline:2.5px solid var(--v4);outline-offset:2px;border-radius:8px}
/* الحقول */
[data-testid="stTextInputRootElement"],[data-testid="stTextAreaRootElement"],[data-testid="stNumberInputContainer"],[data-testid="stDateInputField"],[data-testid="stSelectbox"] [role="group"]{border:1px solid var(--hair2)!important;border-radius:var(--r-s)!important;min-height:48px;box-shadow:inset 0 1px 2px rgba(31,16,77,.04);transition:border-color var(--m-in) var(--ease),box-shadow var(--m-in) var(--ease)}
[data-testid="stTextInputRootElement"]:focus-within,[data-testid="stTextAreaRootElement"]:focus-within,[data-testid="stNumberInputContainer"]:focus-within,[data-testid="stSelectbox"] [role="group"]:focus-within,[data-testid="stDateInputField"]:focus-within{border-color:var(--v4)!important;outline:0!important;box-shadow:0 0 0 3px rgba(107,71,214,.32)}
.stApp [data-testid="stDateInputField"] :focus-visible{outline:2px solid var(--v4);outline-offset:1px}
.st-key-topbar [data-testid="stSelectbox"] [role="group"]{border:1px solid rgba(255,255,255,.3)!important;background:rgba(255,255,255,.08)!important}
/* الصناديق */
[class*="st-key-box"],[class*="st-key-rq-"],[class*="st-key-need-"],[class*="st-key-al-"],[class*="st-key-tl-"]{border-radius:var(--r-m);padding:clamp(20px,2.2vw,24px);box-shadow:var(--sh)}
[class*="st-key-col3-"]{border-radius:var(--r-m);padding:14px;background:#fff;box-shadow:var(--sh)}
[class*="st-key-confirm"]{border:1px solid var(--t2)!important}
[class*="st-key-act-"]{border-top:0;background:linear-gradient(90deg,transparent,var(--hair2) 15%,var(--hair2) 85%,transparent) top/100% 1px no-repeat}
/* البطاقات (غير بطاقة الغرض): الحاوية هي السطح */
[class*="st-key-card-"]{border-radius:var(--r-m);border:0!important;box-shadow:var(--sh);transition:box-shadow var(--m-panel) var(--ease)}
@media (hover:hover){[class*="st-key-card-"]:hover{box-shadow:var(--sh-2)}}
[class*="st-key-card-"]:active{box-shadow:var(--sh);transition-duration:var(--m-press)}
[data-testid="stColumn"]>[data-testid="stVerticalBlock"]:has(>[data-testid="stLayoutWrapper"]>[class*="st-key-card-g-"],>[data-testid="stLayoutWrapper"]>[class*="st-key-card-me-"]){height:100%}
[data-testid="stLayoutWrapper"]:has(>[class*="st-key-card-"]){flex-grow:1}
[class*="st-key-card-"]>[data-testid="stElementContainer"]:has(.card-in){flex:1 1 auto}
[class*="st-key-card-"] [data-testid="stElementContainer"]:has(.card-in) :is(.stMarkdown,.stMarkdown>div,[data-testid="stMarkdownContainer"]){height:100%}
/* بطاقة الغرض: الحاوية (وفيها الزر الشفاف اللي ينضغط) ثابتة وشفافة، والسطح هو .card-in اللي يتحرك.
   الصورة تملأ أعلى البطاقة وحولها إطار داخلي 1px */
.stApp [class*="st-key-card-"]:has(.card-in){background:transparent!important;box-shadow:none!important;overflow:visible;transition:none}
.card-in{position:relative;display:flex;flex-direction:column;height:100%;background:var(--surf,#fff);border-radius:var(--r-m);overflow:hidden;isolation:isolate;
  box-shadow:var(--sh);transition:transform var(--m-panel) var(--ease),box-shadow var(--m-panel) var(--ease)}
.card-in .pic{position:relative;margin:0;border-radius:0;isolation:isolate}
.card-in .pic::after,.bigpic::after{content:"";position:absolute;inset:0;pointer-events:none;border-radius:inherit;box-shadow:inset 0 0 0 1px rgba(42,19,97,.07);z-index:1}
.bigpic{position:relative;border-radius:var(--r-l);box-shadow:var(--sh)}
.cb{padding:16px 20px 20px;gap:6px;flex:1 1 auto;display:flex;flex-direction:column}
.cb h3{line-height:1.4!important;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;min-height:2.8em;font-weight:600!important}
.card-in .meta{font-size:13px}
.card-in .own{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.card-in .tags{margin-top:auto;padding-top:6px}
.card-in .tags>.pill:first-child{position:absolute;top:16px;inset-inline-start:16px;z-index:2;display:inline-flex;align-items:center;gap:6px;background:rgba(255,255,255,.94);box-shadow:0 0 0 1px var(--hair);padding:4px 10px}
.card-in .tags>.pill:first-child::before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor;flex:none}
.pill{line-height:1.5}
.pstats>div{flex:0 0 auto}
@media (max-width:640px){.pstats{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;width:100%}.pstats>div{min-width:0;padding:10px 12px}.pstats b{font-size:22px}.pstats span:not(.num){font-size:13px}}
.pill.ok{background:var(--t05);color:var(--t7)}
/* لوحة الحالة */
[class*="st-key-bc-"]{background:#fff;border-radius:var(--r-s);box-shadow:0 0 0 1px var(--hair),0 1px 2px rgba(31,16,77,.04)}
[class*="st-key-bc-"]:active{background:var(--l50);box-shadow:0 0 0 1px var(--l200);transition-duration:var(--m-press)}
.board-h{border-bottom:0;background:linear-gradient(90deg,transparent,var(--hair2) 12%,var(--hair2) 88%,transparent) bottom/100% 1px no-repeat;padding-bottom:12px}
.board-h .n{background:var(--l50);color:var(--v6);border-radius:999px;padding:1px 10px;font:500 14px/1.6 var(--mono)}
.dot{border-radius:50%}
/* الأرقام والجداول: بطاقة وحدة، والرقم بيانات مو ملصق */
.kpi{border-radius:var(--r-m);padding:20px 20px 16px;background:#fff;box-shadow:var(--sh)}
.kpi b{font:500 clamp(24px,2.6vw,30px)/1.15 var(--sans);color:var(--ink);margin-bottom:6px}
.kpi>span{font-size:14px;color:var(--mut)}
/* حقائق الغرض: بدون صناديق. صف واحد بحدود شعرية بين القيم، والأرقام بخط Plex Mono. لو المكان ضيق: عمودين */
.factsw{container-type:inline-size}
.stApp .facts{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);grid-template-columns:none;gap:0;margin:4px 0 0;padding-block:16px;border-block:1px solid var(--hair2)}
.stApp .facts div{background:none;box-shadow:none;border-radius:0;padding:2px 16px;display:grid;gap:6px;align-content:start;min-width:0}
.stApp .facts div:first-child{padding-inline-start:0}
.stApp .facts div+div{border-inline-start:1px solid var(--hair2)}
.stApp .facts dt{font-size:13px;font-weight:500;color:var(--mut);line-height:1.4}
.stApp .facts dd{font-size:17px;font-weight:600;color:var(--ink);line-height:1.3;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.stApp .facts dd .num{font-size:1.04em}
@container (max-width:440px){
.stApp .facts{grid-auto-flow:row;grid-template-columns:repeat(2,minmax(0,1fr))}
.stApp .facts div:nth-child(odd){border-inline-start:0;padding-inline-start:0}
.stApp .facts div:nth-child(n+3){border-top:1px solid var(--hair2);padding-top:14px;margin-top:14px}
}
/* عنوان صفحة الغرض: حجم عرض (أكبر من عنوان الصفحة العادي، أصغر من واجهة الرئيسية) */
.st-key-page-item h1{font-size:clamp(34px,4.4vw,52px)!important;line-height:1.15!important}
.tbl{border-radius:var(--r-m);box-shadow:var(--sh)}
.tbl th{background:#faf9fe;font-size:13px;font-weight:600}
.tbl th,.tbl td{border-bottom-color:var(--hair)!important;border-inline:0!important;border-top:0!important;padding:12px 14px}
.tbl table{border:0!important}
.tbl tbody tr:last-child td{border-bottom:0}
.tbl tbody tr{transition:background-color var(--m-in) var(--ease)}
.tbl tbody tr:active{background:var(--l50)}
.st-key-box-leaders .tbl tbody tr:first-child{background:rgba(87,227,216,.08)}
.st-key-box-leaders .tbl tbody tr:first-child td{background:none}
.track{border-radius:999px;background:#efedf6}
/* تنبيهات وملاحظات: لون خفيف وحد كامل، بدون خط على جنب واحد */
.note{border-width:1px;border-radius:var(--r-m);padding:16px 18px;box-shadow:none}
.note.fix{background:var(--t05);border-color:rgba(19,122,111,.22)}
.note.bad{background:var(--r1);border-color:var(--r2)}
.callout{border-radius:var(--r-m);background:#fff;box-shadow:var(--sh);padding:18px 20px}
.call{border-width:1px;border-radius:var(--r-m);background:var(--t05)}
.codebox{border-radius:var(--r-m);background:var(--v9);box-shadow:var(--sh)}
.demo{border-radius:999px}
.coll{border-radius:var(--r-s);box-shadow:0 0 0 1px var(--hair)}
.msg{border-radius:var(--r-m);box-shadow:0 0 0 1px var(--hair)}
.msg.me{background:var(--v6);box-shadow:none}
.sirahead{border-bottom:0;background:linear-gradient(90deg,transparent,var(--hair2) 12%,var(--hair2) 88%,transparent) bottom/100% 1px no-repeat}
.stApp hr{border:0!important;height:1px;background:linear-gradient(90deg,transparent,var(--hair2) 15%,var(--hair2) 85%,transparent);margin:8px 0}
.foot{margin-top:8px;padding:24px 0 calc(8px + env(safe-area-inset-bottom));background:linear-gradient(90deg,transparent,var(--hair2) 20%,var(--hair2) 80%,transparent) top/100% 1px no-repeat}
/* عناوين الأقسام (ui.section): العنوان وسطر الشرح بس */
.sech{display:flex;flex-wrap:wrap;align-items:end;justify-content:space-between;gap:6px 16px}.sech .hint{margin-top:4px}
.rowh{align-items:center;padding-top:6px}
/* الحالة الفاضية: مربع هادئ 56px، عنوان، وسطر */
.empty{display:grid;justify-items:center;text-align:center;gap:8px;padding:40px 24px;border-radius:var(--r-m);background:var(--surf,#fff);box-shadow:var(--sh)}
.empty .ei{width:56px;height:56px;border-radius:var(--r-s);display:grid;place-items:center;background:var(--l50);color:var(--v6);margin-bottom:4px}
.empty .ei svg{width:30px;height:30px}.empty .ei .msr{font:400 28px/1 "Material Symbols Rounded";font-feature-settings:"liga"}
.empty b{font-size:17px;font-weight:600;color:var(--ink)}.empty p{max-width:44ch;color:var(--mut)}
[class*="st-key-box-empty"]{align-items:center;text-align:center;padding:40px 24px!important;background:var(--surf,#fff)}
/* القطع الصغيرة: المختار لون خفيف، مو تعبئة */
[class*="st-key-seg"]{border-radius:var(--r-s);padding:4px;background:#eceaf5;box-shadow:none}
.stApp [class*="st-key-seg"] .stButton button p{font-weight:600!important}
.stApp [class*="st-key-seg"] .stButton [data-testid="stBaseButton-secondary"]{box-shadow:none!important;background:transparent!important}
.stApp [class*="st-key-seg"] .stButton [data-testid="stBaseButton-primary"]{background:#fff!important;color:var(--v6)!important;border:0!important;box-shadow:0 0 0 1px var(--hair),inset 0 1px 0 #fff,0 1px 2px rgba(31,16,77,.12),0 4px 10px -6px rgba(42,19,97,.2)!important}
.stApp [class*="st-key-seg"] .stButton button:active{background:rgba(255,255,255,.6)!important}
[class*="st-key-chips"]{scrollbar-width:none;-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 28px);mask-image:linear-gradient(90deg,transparent 0,#000 28px);padding:4px 2px 8px}
[class*="st-key-chips"]::-webkit-scrollbar,.st-key-navbar::-webkit-scrollbar{display:none}
.stApp [class*="st-key-chips"] .stButton button{border:1px solid var(--hair2)!important;min-height:42px!important;padding:0 16px!important;box-shadow:inset 0 1px 0 #fff,0 1px 2px rgba(31,16,77,.05)!important}
.stApp [class*="st-key-chips"] .stButton button p{font-weight:600!important}
.stApp [class*="st-key-chips"] .stButton [data-testid="stBaseButton-primary"]{background:var(--l50)!important;border-color:var(--l200)!important;color:var(--v6)!important;box-shadow:none!important}
.stApp [class*="st-key-chips"] .stButton [data-testid="stBaseButton-secondary"]:active{background:var(--l50)!important}
.st-key-mapwrap,[class*="st-key-mapwrap"]{border-radius:var(--r-m);box-shadow:var(--sh)}
[data-testid="stExpander"] details{border-radius:var(--r-m)!important;border-color:var(--hair2)!important;box-shadow:none}
[data-testid="stExpander"] summary:active{background:var(--l50)}
[data-testid="stToast"]{background:rgba(31,26,51,.96)!important;border-radius:var(--r-s)!important;box-shadow:0 16px 32px -16px rgba(16,6,48,.5)!important}
[data-testid="stToastContainer"]{bottom:calc(16px + env(safe-area-inset-bottom))!important}
[data-testid="stMainBlockContainer"]{padding-bottom:calc(56px + env(safe-area-inset-bottom))!important}
/* خطوات الطلب: المنتهية بنفسجي، الحالية حلقة، والباقي هادئ (بدون ألوان قوس قزح) */
.steps .bdg{text-shadow:none;box-shadow:none}
.steps li.done .bdg{background:var(--v6);color:#fff}
.steps li.cur .bdg{background:var(--surf,#fff);color:var(--acc,var(--v6));box-shadow:0 0 0 2px var(--acc,var(--v6))}
.steps li:not(.done):not(.cur) .bdg{background:var(--l50);color:var(--mut)}
.bdg{text-shadow:none;font-family:var(--mono)!important;font-weight:500}
/* ترتيب أفضل الجيران: الأول معبّى، والباقي لون خفيف */
.bdg.rk1{background:var(--v6)!important;color:#fff!important}
.bdg.rkn{background:var(--l50)!important;color:var(--acc,var(--v6))!important}
/* الجوال: كل نص أساسي 16px أو أكثر، والأغراض في عمودين مثل التطبيقات */
@media (max-width:640px){
.hint{font-size:15px}.own{font-size:14.5px}.meta{font-size:13px}
.station h1{font-size:30px!important}.sub,.sub p{font-size:17px!important}
.station .px,.st-key-hero .px{display:none}
[data-testid="stMainBlockContainer"]>div>[data-testid="stVerticalBlock"]{gap:18px}
[data-testid="stHorizontalBlock"]:not(.st-key-topbar):not([class*="st-key-"]){row-gap:18px!important}
.gstats>div{padding-inline:10px}
.glass{padding:18px 18px}
[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-g-"],>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-me-"]){flex-wrap:wrap!important;gap:12px!important}
[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-g-"],>[data-testid="stColumn"]>[data-testid="stVerticalBlock"]>[data-testid="stLayoutWrapper"]>[class*="st-key-card-me-"])>[data-testid="stColumn"]{flex:1 1 calc(50% - 6px)!important;min-width:calc(50% - 6px)!important;max-width:calc(50% - 6px)!important;width:calc(50% - 6px)!important}
[data-testid="stHorizontalBlock"]:has(>[data-testid="stColumn"] [class*="st-key-card-g-"],>[data-testid="stColumn"] [class*="st-key-card-me-"])>[data-testid="stColumn"]:not(:has([class*="st-key-card-"])){display:none!important}
:is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .cb{padding:12px 12px 14px}
:is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .cb h3{font-size:17px!important}
:is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .tags{gap:4px}
:is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .tags .pill{font-size:13px;padding:2px 8px}
:is([class*="st-key-card-g-"],[class*="st-key-card-me-"]) .tags>.pill:first-child{top:12px;inset-inline-start:12px}
.kpi{padding:16px 14px 14px}
.tbl th,.tbl td{padding:10px 10px}
}
/* اللمس: كل زر وحقل 44px على الأقل (الشكل نفسه، المساحة اللي تنضغط أكبر) */
@media (max-width:640px),(pointer:coarse){
.stApp [class*="st-key-seg"] .stButton button,.stApp [class*="st-key-chips"] .stButton button,.stApp [class*="st-key-back"] .stButton button,.stApp .stButton [data-testid="stBaseButton-tertiary"],.stApp [data-testid="stPopover"] [data-testid="stBaseButton-tertiary"]{min-height:44px!important}
.stApp :is([data-testid="stTextInputRootElement"],[data-testid="stNumberInputContainer"]) input{min-height:44px}
}
/* تقليل الحركة: لا شي يتحرك من مكانه؛ تغيّر الألوان يبقى ناعم عشان تبان حالة الزر */
@media (prefers-reduced-motion:reduce){
.stApp *,.stApp *::before,.stApp *::after{animation-duration:.01ms!important;animation-iteration-count:1!important;animation-delay:0s!important;scroll-behavior:auto!important;transition-property:color,background-color,border-color,outline-color,opacity,box-shadow!important;transition-duration:var(--m-out)!important;transition-delay:0s!important}
.stApp :is([class*="st-key-card-"],[class*="st-key-bc-"],.stButton button,.stFormSubmitButton button):is(:hover,:active),.stApp [class*="st-key-card-"]:is(:hover,:active) :is(.card-in,.pic>*){transform:none!important}
@media (hover:hover) and (pointer:fine){[class*="st-key-card-"]:hover .card-in{box-shadow:var(--sh-2)}}
}
"""


def _tone_css():
    """ألوان الأنواع على أزرار التصنيف بس: عند المرور والاختيار لون خفيف (خلفية النوع ونص بلونه)، مو تعبئة."""
    out = []
    for k, (bg, fg) in TONES.items():
        b = f'.stApp .st-key-chipcat-{k} .stButton button'
        out.append(f'@media (hover:hover){{{b}:hover{{background:{bg}!important;border-color:{fg}!important;color:{fg}!important}}}}'
                   f'{b}:active{{background:{bg}!important;border-color:{fg}!important;color:{fg}!important}}'
                   f'.stApp .st-key-chipcat-{k} .stButton button[data-testid="stBaseButton-primary"]{{background:{bg}!important;border-color:{fg}!important;color:{fg}!important}}')
    return "\n".join(out)


# الجوال: نوقف الحركات اللي تدور بلا نهاية والضبابية (blur)، لأنها تشغّل المعالج طول الوقت وتثقّل التمرير.
_PHONE_PERF = """
/* الجوال: بدون ضبابية (blur) لأنها أثقل شي على المعالج */
@media (max-width:640px){
.st-key-navbar{-webkit-backdrop-filter:none!important;backdrop-filter:none!important;background:#fff!important}
}
/* ---- الحركة: الصفحة تدخل بنعومة، وخط التبويب المختار يتمدد. ولا شي غيرها يتحرك من نفسه ---- */
@media (prefers-reduced-motion:no-preference){
[class*="st-key-page-"]{animation:mv-page var(--m-page) var(--ease) both}
.stApp .st-key-navbar [class*="st-key-navon"] .stButton button::after{animation:mv-line var(--m-panel) var(--ease) both}
}
@keyframes mv-page{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
/* ---- اللحظة الوحيدة «الحي يصحى»: أول مرة تنفتح الرئيسية في الزيارة، عنوان الواجهة يبان كلمة كلمة بمسح ناعم من اليمين
   (اتجاه القراءة)، ثم أرقام الدفتر تستقر (شفافية + 6px، بفرق 60ms). الكل أقل من 900ms.
   كلمات كاملة بس: ما نقسم العربي حروف لأنه يقطع اتصال الحروف. html.ist-seen (REVEAL_JS) يوقفها بعد أول مرة.
   الحالة الأساسية ظاهرة: لو ما اشتغلت الحركة (أو تقليل الحركة) يبان كل شي على طول ---- */
.st-key-hero h1 .w{display:inline-block;padding:.18em .1em;margin:-.18em -.1em}
@media (prefers-reduced-motion:no-preference){
html:not(.ist-seen) .st-key-hero h1 .w{-webkit-mask-image:linear-gradient(to left,#000 45%,transparent 55%);mask-image:linear-gradient(to left,#000 45%,transparent 55%);
  -webkit-mask-size:300% 100%;mask-size:300% 100%;-webkit-mask-repeat:no-repeat;mask-repeat:no-repeat;
  animation:ist-wipe 520ms var(--ease-out) calc(60ms + var(--i,0) * 60ms) both}
html:not(.ist-seen) .st-key-hero .gstats>div{animation:ist-settle 340ms var(--ease-out) 420ms both}
html:not(.ist-seen) .st-key-hero .gstats>div:nth-child(2){animation-delay:480ms}
html:not(.ist-seen) .st-key-hero .gstats>div:nth-child(3){animation-delay:540ms}
}
@keyframes ist-wipe{from{-webkit-mask-position:0 0;mask-position:0 0}to{-webkit-mask-position:100% 0;mask-position:100% 0}}
@keyframes ist-settle{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@keyframes mv-line{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.stApp .st-key-navbar .stButton button::after{background:var(--v6)!important}

/* ---- زر «إلى الأعلى»: يطلع بعد نزول طويل. مثبّت يسار الشاشة (نهاية السطر في العربي) لأن body اتجاهه LTR ---- */
#rv-top{position:fixed;left:18px;bottom:calc(20px + env(safe-area-inset-bottom));z-index:100000;width:44px;height:44px;border-radius:50%;border:0;display:grid;place-items:center;
  background:var(--surf,#fff);color:var(--acc,var(--v6));box-shadow:0 0 0 1px var(--hair2),0 8px 24px -14px rgba(42,19,97,.4);opacity:0;transform:translateY(8px);
  transition:opacity var(--m-panel) var(--ease),transform var(--m-panel) var(--ease);pointer-events:none;cursor:pointer}
#rv-top svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}
#rv-top.show{opacity:1;transform:none;pointer-events:auto}
#rv-top:focus-visible{outline:2.5px solid var(--v4);outline-offset:2px}
@media (prefers-reduced-motion:reduce){#rv-top{transition:opacity var(--m-out) linear;transform:none}}
@media (max-width:640px){#rv-top{left:14px;bottom:calc(16px + env(safe-area-inset-bottom))}}
.rv-scrolled .st-key-navbar{box-shadow:0 12px 28px -18px rgba(42,19,97,.55)!important}
/* ---- «كيف تعمل» و«لماذا استعارة»: نفس بطاقة الموقع، ثابتة بدون حركة ---- */
.story{margin-top:32px;display:grid;gap:16px}
.story-h{display:grid;gap:4px;margin-top:16px}
.steps4{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:var(--gap);counter-reset:st}
.step{position:relative;background:var(--surf,#fff);border-radius:var(--r-m);padding:24px;box-shadow:var(--sh)}
.step::before{counter-increment:st;content:counter(st);position:absolute;top:26px;inset-inline-end:24px;font:500 14px/1 var(--mono);color:var(--faint)}
.step .ic{width:44px;height:44px;border-radius:var(--r-s);display:grid;place-items:center;background:var(--l50);color:var(--acc,var(--v6));margin-bottom:12px}
.step .ic svg{width:22px;height:22px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
.step b{display:block;color:var(--ink);font-size:17px;font-weight:600;margin-bottom:4px}.step span{color:var(--mut);font-size:15px}
.why{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:var(--gap)}
.why .w{border-radius:var(--r-m);padding:24px;background:var(--surf,#fff);box-shadow:var(--sh);display:flex;flex-direction:column;gap:6px}
.why .w b{display:inline-flex;align-items:center;gap:8px;font-size:17px;font-weight:600;color:var(--ink)}
.why .w b::before{content:"";width:8px;height:8px;border-radius:50%;background:var(--s1);flex:none}
.why .w2 b::before{background:var(--s2)}.why .w3 b::before{background:var(--s3)}.why .w4 b::before{background:var(--s4)}
.why .w span{font-size:15px;color:var(--mut)}
@media (max-width:900px){.steps4,.why{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media (max-width:420px){.steps4,.why{grid-template-columns:minmax(0,1fr)}}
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
  var top = document.createElement('button'); top.id = 'rv-top'; top.type = 'button'; top.setAttribute('aria-label', 'إلى الأعلى');
  var ns = 'http://www.w3.org/2000/svg', sv = document.createElementNS(ns, 'svg'), pa = document.createElementNS(ns, 'path');
  sv.setAttribute('viewBox', '0 0 24 24'); sv.setAttribute('aria-hidden', 'true'); pa.setAttribute('d', 'M6 15l6-6 6 6');
  sv.appendChild(pa); top.appendChild(sv); document.body.appendChild(top);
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
      document.body.classList.toggle('rv-scrolled', y > 12);
      top.classList.toggle('show', y > 1200);
    });
  }
  /* لحظة الدخول مرة وحدة في الزيارة: بعد ما يخلص عنوان الواجهة نحفظ إنها انعرضت، فما تتكرر لما ترجع للرئيسية */
  var R = document.documentElement, seen = false;
  try { seen = sessionStorage.getItem('ist-intro') === '1'; } catch (e) {}
  if (seen) { R.classList.add('ist-seen'); }
  else {
    var mo = new MutationObserver(check);
    function check() {
      if (!document.querySelector('.st-key-hero h1 .w')) return;
      mo.disconnect();
      setTimeout(function () { try { sessionStorage.setItem('ist-intro', '1'); } catch (e) {} R.classList.add('ist-seen'); }, 1100);
    }
    mo.observe(document.body, { childList: true, subtree: true });
    check();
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
    # زر «إلى الأعلى» وظل الشريط بعد النزول: سكربت واحد للصفحة كلها، وما ياخذ مكان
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
    """الشريط البنفسجي أعلى الصفحة. مجموعة المربعات (PIXELS) صارت في واجهة الصفحة الرئيسية بس."""
    md(f'<section class="station{" slim" if slim else ""}"><div class="in">{inner}</div></section>')


def _ck(cat):
    return cat if cat in ICON else "other"


def ico(cat):
    """رسمة النوع. كلاس ct-النوع يلوّن الرسمة وخلفيتها بلون النوع (من CSS)."""
    return f'<svg class="ico ct-{_ck(cat)}" viewBox="0 0 64 64" aria-hidden="true">{ICON.get(cat, ICON["other"])}</svg>'


def count(n, suffix=""):
    """رقم بخط Plex Mono (الصفر في خط العربي ينرسم مثل حرف o)، ثابت على قيمته بدون عدّاد.
    مثال: ui.count(1900) يطلع 1,900، و ui.count(60, "%") يطلع 60%."""
    try:
        txt = f"{int(n):,}"
    except (TypeError, ValueError):
        txt = esc(n)
    return f'<span class="num">{txt}{esc(suffix)}</span>'


def words(text):
    """عنوان الواجهة كلمة كلمة (كل كلمة كاملة في span)، عشان لحظة الدخول تمسحها بالترتيب. الكلمات نفسها ما تتغير.
    ما نقسم الكلمة حروف أبداً: العربي حروفه متصلة."""
    return " ".join(f'<span class="w" style="--i:{k}">{esc(w)}</span>' for k, w in enumerate(str(text).split()))


def nums(text):
    """نص فيه أرقام (مثل «190 متر» أو «1.2 كم»): الكلام يبقى بخط العربي، والأرقام بس بخط Plex Mono. يرجّع HTML.
    مثال: ui.nums("4 أيام") يطلع <span class="num">4</span> أيام"""
    return re.sub(r"\d[\d.,]*", lambda m: f'<span class="num">{m.group(0)}</span>', esc(text))


# ---------- الصور ----------
def ph_svg(cat, tag, tone="out"):
    fg = "#5a34c4"
    bg = "#e4f9f6" if tone == "in" else "#efebfc"
    # نفس اللون الهادي لكل الصور (بدون مربعات الزينة)؛ صورة «وقت الإرجاع» (in) تبقى فيروزية عشان تتميز
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 120"><rect width="160" height="120" fill="{bg}"/>'
           f'<g transform="translate(52 16) scale(.875)" fill="none" stroke="{fg}" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round">{ICON.get(cat, ICON["other"])}</g>'
           f'<text x="80" y="108" font-size="11" text-anchor="middle" fill="#5e5975" font-family="sans-serif">{esc(tag)}</text></svg>')
    return "data:image/svg+xml;charset=utf-8," + urllib.parse.quote(svg)


@lru_cache(maxsize=256)
def _file_uri(name):
    data = store.get_photo(name)
    return "data:image/jpeg;base64," + base64.b64encode(data).decode() if data else None


@lru_cache(maxsize=64)
def _demo_uri(name):
    """صور أغراض العرض التجريبية (assets/demo)."""
    p = Path(__file__).resolve().parent.parent / "assets" / "demo" / Path(name).name
    return "data:image/webp;base64," + base64.b64encode(p.read_bytes()).decode() if p.exists() else None


def img_src(photo):
    """الصورة ملف مرفوع، أو رسمة بسيطة للنوع مكتوبة كذا: ph:النوع:الكلام:out/in، أو صورة عرض: demo:الملف"""
    if not photo:
        return None
    if photo.startswith("demo:"):
        return _demo_uri(photo[5:])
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
    """عنوان قسم وسطر شرح. يرجّع HTML. (eyebrow باقي في التوقيع عشان الصفحات القديمة، بس ما ينعرض:
    الكلمة الصغيرة فوق العنوان تكرر العنوان نفسه.)
    مثال: ui.md(ui.section("الجمعيات الخيرية والمؤسسات", hint="منشآت حولك تسلّف أغراضها للحي."))"""
    hn = f'<p class="hint">{esc(hint)}</p>' if hint else ""
    return f'<div class="sech"><div><{tag}>{esc(title)}</{tag}>{hn}</div></div>'


def empty(title, text="", cat="other", icon=None):
    """حالة فاضية: مربع هادئ فيه رسمة النوع (أو أيقونة Material لو أعطيتها icon)، وعنوان، وسطر شرح. يرجّع HTML.
    مثال: ui.md(ui.empty("لا توجد محادثات", "ابدأ من صفحة أي غرض.", icon="forum"))"""
    p = f"<p>{esc(text)}</p>" if text else ""
    mark = f'<span class="msr" aria-hidden="true">{esc(icon)}</span>' if icon else ico(cat)
    return f'<div class="empty"><div class="ei">{mark}</div><b>{esc(title)}</b>{p}</div>'


_STEP_IC = {
    "find": '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>',
    "ask": '<svg viewBox="0 0 24 24"><path d="M4 5h16v11H8l-4 4z"/></svg>',
    "take": '<svg viewBox="0 0 24 24"><path d="M3 12l4-4 4 4M7 8v12M21 12l-4 4-4-4M17 16V4"/></svg>',
    "back": '<svg viewBox="0 0 24 24"><path d="M12 3l2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6 6.6 19.5l1.2-6L3.3 9.3l6.1-.7z"/></svg>',
}


def story_html():
    """«كيف تشتغل استعارة» و«ليش استعارة»: تحت الأغراض، بطاقات ثابتة."""
    steps = [("find", "ابحث قريباً منك", "تصفّح أغراض جيرانك وكم تبعد عنك."),
             ("ask", "اطلب الغرض", "حدد عدد الأيام التي تحتاجه فيها، وتواصل مع صاحبه في المحادثة."),
             ("take", "استلم", "اتفقا على مكان التسليم، وأكّد الاستلام برمز التسليم."),
             ("back", "أرجعه وقيّم", "أرجعه في موعده لتحصل على نقاط، ولا تدفع قيمة الضمان ما دام سليماً.")]
    whys = [("w1", "وفّر مالك", "لماذا تشتري شيئاً تستخدمه مرة في السنة؟"),
            ("w2", "هدر أقل", "كل استعارة تعني غرضاً لم يُشترَ ولم يُرمَ."),
            ("w3", "قرّب جيرانك", "الحي الذي يُعير بعضه بعضاً، يعرف بعضه بعضاً."),
            ("w4", "بأمان", "قيمة ضمان، وتقييمات، وسجل لكل غرض.")]
    st_html = "".join(f'<div class="step"><div class="ic">{_STEP_IC[k]}</div><b>{t}</b><span>{x}</span></div>' for k, t, x in steps)
    w_html = "".join(f'<div class="w {c}"><b>{t}</b><span>{x}</span></div>' for c, t, x in whys)
    return (f'<section class="story"><div class="story-h"><h2>كيف تعمل استعارة؟</h2></div>'
            f'<div class="steps4">{st_html}</div>'
            f'<div class="story-h"><h2>لماذا استعارة؟</h2></div><div class="why">{w_html}</div></section>')
