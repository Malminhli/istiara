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

TERMS = {
    "rahn": ("مبلغ الضمان", "مبلغ يدفعه المستعير لصاحب الغرض الغالي وقت الاستلام. يرجع له كامل أول ما يرجّع الغرض سليم، وإذا ما رجع الغرض أو انكسر ياخذ صاحب الغرض المبلغ بدله."),
    "code": ("رمز التسليم", "أربعة أرقام يعطيها المعير للمستعير وقت ما يسلّمه الغرض. لما يكتبها المستعير في الموقع، يتأكد إن التسليم صار فعلاً."),
    "retcode": ("رمز الإرجاع", "نفس فكرة رمز التسليم بالعكس: المستعير يعطيه للمعير وقت ما يرجّع الغرض."),
    "sira": ("سيرة الغرض", "سجل كل مرة انستعار فيها الغرض: مين استعاره، ومتى، وصوره وقت الاستلام ووقت الإرجاع."),
    "mizan": ("عدّاد التوفير", "حساب الفلوس اللي وفّرها الحي. ما نحسب الاستعارة إلا لو المستعير قال إنه كان بيشتري الغرض."),
    "anon": ("اطلب بدون حرج", "تنشر حاجتك للحي بدون اسمك. اللي عنده الغرض يعرض عليك، واسمك ما يطلع إلا للي تقبل عرضه."),
    "place": ("نقطة التسليم", "المكان اللي تسلّم وتستلم فيه: عند البيت، أو مكان عام مثل المسجد والبقالة، أو نقطة تحددها بالضبط على الخريطة."),
    "aud": ("مين يشوف الغرض", "صاحب الغرض يختار: يشوفه الكل، أو النساء بس، أو الرجال بس. اللي ما يشوفونه ما يقدرون يطلبونه."),
    "women": ("نساء فقط", "إذا فعّلتيه، تشوفين أغراض النساء وطلباتهن بس، وأغراضك الجديدة تنعرض للنساء بشكل تلقائي."),
    "clean": ("نظيف", "آخر مرة رجع فيها الغرض، المعير تأكد إنه نظيف قبل ما يعرضه مرة ثانية."),
    "verified": ("الحي المؤكَّد", "اخترت حيّك من الخريطة وأكّدته. توثيق السكن بنفاذ أو العنوان الوطني خطة مستقبلية."),
    "simple": ("الوضع المبسط", "خط أكبر وصفحات أقل، ورقم تتصل عليه إذا تبي أحد يطلب عنك. مناسب لكبار السن."),
    "board": ("لوحة الحالة", "كل أغراض الحي في ثلاث خانات: متاح، ومحجوز ينتظر التسليم، وتم التسليم وهو عند المستعير."),
}

# عرض الصفحة: نفس .wrap في نسخة HTML (1180px والهامش 4vw)
PADX = "max(calc(50vw - 590px + 4vw), max(4vw, 16px))"

STAR = 'data:image/svg+xml;charset=utf-8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2060%2060%22%3E%3Cg%20fill%3D%22none%22%20stroke%3D%22%23c9a44c%22%20stroke-opacity%3D%22.2%22%20stroke-width%3D%221.2%22%3E%3Crect%20x%3D%2219%22%20y%3D%2219%22%20width%3D%2222%22%20height%3D%2222%22/%3E%3Crect%20x%3D%2219%22%20y%3D%2219%22%20width%3D%2222%22%20height%3D%2222%22%20transform%3D%22rotate%2845%2030%2030%29%22/%3E%3Cpath%20d%3D%22M30%200V14.4M30%2045.6V60M0%2030H14.4M45.6%2030H60M0%200L19%2019M41%2041L60%2060M60%200L41%2019M19%2041L0%2060%22/%3E%3Ccircle%20cx%3D%2230%22%20cy%3D%2230%22%20r%3D%224%22/%3E%3C/g%3E%3C/svg%3E'
RAWSHAN = 'data:image/svg+xml;charset=utf-8,%3Csvg%20xmlns%3D%22http%3A//www.w3.org/2000/svg%22%20viewBox%3D%220%200%2016%2016%22%3E%3Cg%20fill%3D%22none%22%20stroke%3D%22%23c9a44c%22%20stroke-opacity%3D%22.75%22%20stroke-width%3D%221%22%3E%3Cpath%20d%3D%22M0%208L8%200L16%208L8%2016Z%22/%3E%3Crect%20x%3D%226%22%20y%3D%226%22%20width%3D%224%22%20height%3D%224%22%20fill%3D%22%23c9a44c%22%20fill-opacity%3D%22.55%22%20stroke%3D%22none%22/%3E%3C/g%3E%3C/svg%3E'

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;700&family=IBM+Plex+Sans+Arabic:wght@400;700&family=Reem+Kufi:wght@400;700&display=swap');
:root{--v6:#1f5e45;--v5:#2a6f54;--v4:#3b7f63;--v7:#174a36;--v9:#10362a;--l50:#eef4f0;--l100:#eadfc8;--l200:#d3e2d9;--tint:#f3ecdd;--t4:#c9a44c;--t2:#e3cc8e;--t1:#f3e6c2;--t05:#faf3e1;--t7:#7a5a12;--t9:#5e4710;--r1:#fdebeb;--r2:#f2b8b5;--r7:#b3261e;--r9:#5a1f1b;--o1:#f6e6d6;--o7:#7a4b2a;--ink:#2b2118;--body:#3a2f25;--mut:#6b5d4e;--faint:#7d6f60;--page:#f8f4eb;--line:#e2d8c3;--s1:#1f5e45;--s2:#c9a44c;--s3:#7a4b2a;--s4:#8fae9c;--wood:#7a4b2a;--wood9:#4a2e1a;--wood1:#efe2d3;--woodl:#d8c4ad;--sand:#eadfc8;--gold:#c9a44c;--sh:0 2px 11px rgba(60,40,20,.08);--sans:"IBM Plex Sans Arabic","IBM Plex Sans",system-ui,sans-serif;--kufi:"Reem Kufi","IBM Plex Sans Arabic",system-ui,sans-serif;--mono:"IBM Plex Mono",ui-monospace,monospace;--padx:PADX;--star:url("STAR");--rawshan:url("RAWSHAN")}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:var(--page)!important}
.stApp{direction:rtl;color:var(--body);font-family:var(--sans)}
.stApp p,.stApp label,.stApp input,.stApp textarea,.stApp button,.stApp li,.stApp td,.stApp th,.stApp dt,.stApp dd,.stApp b{font-family:var(--sans)!important}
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
.stApp h1,.stApp h2{font-family:var(--kufi)!important}.stApp h3,.stApp h4{font-family:var(--sans)!important}
h1{font-size:clamp(28px,4.4vw,40px)!important}h2{font-size:22px!important}h3{font-size:18px!important}
[data-testid="stHeaderActionElements"],[data-testid="stHeadingWithActionElements"] a{display:none!important}
a{color:var(--v6)}
/* ---- الشريط العلوي والتبويبات ---- */
.st-key-topbar{background:var(--v7);width:calc(100% + 2 * var(--padx))!important;max-width:none!important;flex:none!important;margin-inline:calc(-1 * var(--padx))!important;padding:8px var(--padx);min-height:60px;align-items:center!important;gap:8px 14px!important;flex-wrap:wrap}
.topin{display:flex;align-items:center;gap:8px 14px;flex-wrap:wrap}
.mark{font:700 28px/1 var(--kufi);color:#fff;display:inline-flex;align-items:baseline;gap:3px}
.mark i{width:8px;height:8px;border-radius:2px;background:var(--t4);display:inline-block}
.mark.big{font-size:48px}.mark.big i{width:14px;height:14px;border-radius:3px}
.hood{font-size:14px;color:var(--t1);font-weight:700;display:inline-flex;gap:6px;align-items:center}
.vbadge{font-size:12px;background:rgba(201,164,76,.22);color:var(--t1);border-radius:999px;padding:1px 8px}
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
.glass{position:relative;z-index:1;border-radius:24px;padding:24px;background:linear-gradient(180deg,rgba(255,255,255,.08),rgba(255,255,255,0) 45%),rgba(16,54,42,.45);-webkit-backdrop-filter:blur(24px) saturate(140%);backdrop-filter:blur(24px) saturate(140%);box-shadow:0 24px 64px rgba(10,30,22,.45),inset 0 1px 0 rgba(255,255,255,.45);color:var(--l100)}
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
.stButton button:hover,.stFormSubmitButton button:hover{border-color:var(--v6)!important}
.stApp .stButton [data-testid="stBaseButton-primary"],.stApp [data-testid="stBaseButton-primaryFormSubmit"]{background:var(--v6)!important;border-color:var(--v6)!important;color:#fff!important}
.stApp .stButton [data-testid="stBaseButton-primary"]:hover,.stApp [data-testid="stBaseButton-primaryFormSubmit"]:hover{background:var(--v7)!important;border-color:var(--v7)!important}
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
[class*="st-key-card-"]:hover{border-color:var(--l200)}
[class*="st-key-card-"] [data-testid="stElementContainer"]:has(.stButton){position:absolute!important;inset:0;z-index:3;width:100%!important;height:100%}
[class*="st-key-card-"] .stButton,[class*="st-key-card-"] .stButton button{width:100%!important;height:100%!important;opacity:0}
[class*="st-key-bc-"]{background:var(--page);border-radius:10px;position:relative;gap:0!important}
[class*="st-key-bc-"]:hover{background:var(--l50)}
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
.bdg{flex:none;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font:700 15px var(--sans);color:#fff;background:#eee7d8;text-shadow:0 1px 1px rgba(0,0,0,.25)}
.steps li:not(.done):not(.cur) .bdg{color:var(--mut);text-shadow:none;background:#eee7d8}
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
.stApp [class*="st-key-rate-"] .stButton button:hover{background:var(--v6)!important;border-color:var(--v6)!important;color:#fff!important}
[class*="st-key-codein"] input{font:700 24px var(--mono)!important;letter-spacing:.3em;text-align:center;direction:ltr}
.st-key-msgsbox{border-radius:12px}
[data-testid="stForm"]{border:0!important;padding:0!important}
[data-testid="stExpander"] details{border-radius:12px;border-color:var(--line);background:#fff}
[data-testid="stToast"]{background:var(--ink)!important;color:#fff!important;border-radius:12px!important}
[data-testid="stToast"] p{color:#fff!important;font-weight:700!important}
/* ---- هوية المدينة: النجمة الثمانية والرواشين ---- */
.st-key-topbar{background:var(--wood9) var(--star) 0 0/72px 72px!important}
.station,.st-key-hero{background-color:var(--v6)!important;background-image:var(--star)!important;background-size:96px 96px!important;padding-bottom:calc(clamp(28px,5vw,56px) + 16px)!important}
.station::after,.st-key-hero::after{content:"";position:absolute;inset:auto 0 0 0;height:20px;background:var(--wood) var(--rawshan) 0 0/20px 20px;border-top:2px solid var(--gold);z-index:2}
.tq{background:var(--gold);clip-path:polygon(50% 0,64% 21%,85% 15%,79% 36%,100% 50%,79% 64%,85% 85%,64% 79%,50% 100%,36% 79%,15% 85%,21% 64%,0 50%,21% 36%,15% 15%,36% 21%);border-radius:0;width:64px;height:64px;top:-22px;left:-18px}
.px{display:none}
.glass .lbl{color:var(--gold)}
.gstats b,.kpi b,.served b,.pstats b{font-family:var(--kufi)}
.st-key-navbar{border-bottom:2px solid var(--sand)}
.stApp .st-key-navbar [class*="st-key-navon"] .stButton button{border-bottom-color:var(--gold)!important}
.foot{border-top:1px solid var(--line);margin-top:8px}
/* ---- لمسات البني الخشبي ---- */
.stApp h2{color:var(--wood9)!important}
.meta{color:var(--wood)}
.pill{background:var(--wood1);color:var(--wood9)}
.stButton button,.stFormSubmitButton button,.stLinkButton a,[data-testid="stPopover"] button{border-color:var(--woodl)!important;color:var(--wood)!important}
.stButton button:hover,.stFormSubmitButton button:hover{border-color:var(--wood)!important}
.stApp [class*="st-key-chips"] .stButton button{border-color:var(--woodl)!important;color:var(--wood9)!important}
.stApp [class*="st-key-seg"] .stButton button{color:var(--wood)!important}
.stApp .st-key-navbar .stButton button{color:var(--wood)!important}
[class*="st-key-card-"]{border-color:var(--wood1)}
[class*="st-key-card-"]:hover{border-color:var(--woodl)}
.callout{background:var(--wood1)}
.foot{color:var(--wood)}
@media(max-width:640px){.bar{grid-template-columns:minmax(0,1fr) max-content}.bar .track{grid-column:1/-1;grid-row:2}.steps li{flex-direction:column;align-items:flex-start;gap:4px;font-size:13px}.ba{grid-template-columns:minmax(0,1fr)}.msg{max-width:88%}.facts{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
</style>
""".replace("PADX", PADX).replace("STAR", STAR).replace("RAWSHAN", RAWSHAN)

SIMPLE_CSS = """<style>.stApp p,.stApp li{font-size:19px!important}.stButton button{font-size:19px!important;min-height:54px}.cb h3{font-size:21px!important}.meta{font-size:15px}.hint{font-size:16px}</style>"""


def inject(simple=False):
    st.markdown(CSS, unsafe_allow_html=True)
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


def ico(cat):
    return f'<svg class="ico" viewBox="0 0 64 64" aria-hidden="true">{ICON.get(cat, ICON["other"])}</svg>'


# ---------- الصور ----------
def ph_svg(cat, tag, tone="out"):
    bg = "#faf3e1" if tone == "in" else "#f3ecdd"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 120"><rect width="160" height="120" fill="{bg}"/>'
           f'<rect x="134" y="8" width="10" height="10" rx="1.5" fill="#e3cc8e"/><rect x="146" y="20" width="7" height="7" rx="1" fill="#1f5e45"/>'
           f'<g transform="translate(52 16) scale(.875)" fill="none" stroke="#1f5e45" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round">{ICON.get(cat, ICON["other"])}</g>'
           f'<text x="80" y="108" font-size="11" text-anchor="middle" fill="#6b5d4e" font-family="sans-serif">{esc(tag)}</text></svg>')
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
    return f'<img src="{src}" alt="">' if src else ico(it["cat"])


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
        s = '<span class="pill busy">محجوز</span>' if b["status"] == "approved" else f'<span class="pill out">عند مستعير لين {store.fmt_short(b["due"])}</span>'
    else:
        s = '<span class="pill ok">متاح</span>'
    if it.get("coll"):
        s += f'<span class="pill">ضمان {it.get("dep", 0):,} ريال</span>'
    if it.get("cleanedOn"):
        s += '<span class="pill ok">نظيف</span>'
    if it.get("aud", "all") != "all":
        s += f'<span class="pill wo">{store.AUD[it["aud"]]}</span>'
    return f'<div class="tags">{s}</div>'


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
    return f'<div class="coll">{pic}<div><b>الضمان: {esc(c["desc"])}</b><span>{store.COLL[c["status"]]}</span></div></div>'


def explain(key, label=None):
    """زر «؟» يشرح الكلمة، بدل الكلمات اللي عليها علامة استفهام في نسخة HTML."""
    t, d = TERMS[key]
    with st.popover(label or f"وش يعني {t}؟", type="tertiary"):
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
    with st.container(key=f"seg{key}", horizontal=True):
        for val, label in options:
            if st.button(label, key=f"seg{key}-{val}", type="primary" if val == current else "secondary"):
                return val
    return None


def chips(options, current, key):
    with st.container(key=f"chips{key}", horizontal=True):
        for val, label in options:
            if st.button(label, key=f"chip{key}-{val}", type="primary" if val == current else "secondary"):
                return val
    return None
