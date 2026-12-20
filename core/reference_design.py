"""طبقة العرض المطابقة لمرجع استعارة المعتمد (فاتح/داكن).

تُحمّل بعد الثيم والمكونات العامة لتتقدّم عليها بصرياً، من دون تغيير منطق التطبيق.
"""
from urllib.parse import quote

import streamlit as st


_LIGHT_ART = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 240" preserveAspectRatio="none">
<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2=".25"><stop stop-color="#e5dcf1"/><stop offset=".48" stop-color="#e8e0f3"/><stop offset="1" stop-color="#f5f2fa"/></linearGradient>
<linearGradient id="r1" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#bda8dd" stop-opacity=".62"/><stop offset="1" stop-color="#d8c9eb" stop-opacity=".2"/></linearGradient>
<linearGradient id="r2" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff" stop-opacity=".76"/><stop offset="1" stop-color="#c9b6e3" stop-opacity=".12"/></linearGradient></defs>
<rect width="1200" height="240" fill="url(#bg)"/>
<path d="M0 0h300l385 240H0z" fill="url(#r1)"/>
<path d="M165 0h160l386 240H548z" fill="url(#r2)"/>
<path d="M445 0h170l246 240H704z" fill="#b9a4d9" opacity=".28"/>
<path d="M515-25c128 8 183 72 178 151-4 49-35 91-87 114h169c78-52 99-127 59-190C790-6 673-33 515-25z" fill="#fff" opacity=".42"/>
<path d="M0 205c112-58 209-67 313-20 75 34 151 56 232 55H0z" fill="#fff" opacity=".28"/>
<path d="M296 0c107 57 176 116 219 185" fill="none" stroke="#fff" stroke-opacity=".56" stroke-width="2"/>
<path d="M610 0c99 50 143 111 136 179" fill="none" stroke="#b29bcc" stroke-opacity=".3" stroke-width="2"/>
</svg>'''

_DARK_ART = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 240" preserveAspectRatio="none">
<defs><linearGradient id="bg" x1="0" y1=".5" x2="1" y2=".5"><stop stop-color="#38166f"/><stop offset=".5" stop-color="#58219f"/><stop offset="1" stop-color="#35136e"/></linearGradient>
<linearGradient id="r1" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#210b4a" stop-opacity=".76"/><stop offset="1" stop-color="#6e3db0" stop-opacity=".12"/></linearGradient>
<linearGradient id="r2" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#9a70d5" stop-opacity=".4"/><stop offset="1" stop-color="#27104f" stop-opacity=".22"/></linearGradient></defs>
<rect width="1200" height="240" fill="url(#bg)"/>
<path d="M0 0h295l390 240H0z" fill="url(#r1)"/>
<path d="M165 0h162l390 240H550z" fill="#35115f" opacity=".66"/>
<path d="M440 0h180l250 240H700z" fill="url(#r2)"/>
<path d="M508-25c134 10 188 75 180 154-5 50-38 91-91 111h168c78-53 101-128 58-191C787-6 666-33 508-25z" fill="#9a70cf" opacity=".28"/>
<path d="M0 205c114-58 211-67 315-20 75 34 151 56 233 55H0z" fill="#733ab2" opacity=".3"/>
<path d="M296 0c107 57 176 116 219 185" fill="none" stroke="#c4a0ff" stroke-opacity=".62" stroke-width="2"/>
<path d="M610 0c99 50 143 111 136 179" fill="none" stroke="#d1b5ff" stroke-opacity=".34" stroke-width="2"/>
</svg>'''


def _svg_uri(svg: str) -> str:
    return 'url("data:image/svg+xml;charset=utf-8,' + quote(svg, safe="") + '")'


CSS = r"""
<style>
:root {
  --ref-purple:#6324a4; --ref-purple-2:#7428c1; --ref-tint:#f2eafd;
  --ref-page:#fff; --ref-surface:#fff; --ref-line:#e8e5ed;
  --ref-text:#251f2d; --ref-muted:#756d7c; --ref-soft:#fbfafc;
  --ref-hero-art:__LIGHT_ART__;
}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:var(--ref-page)!important;color:var(--ref-text)!important}
.stApp{color:var(--ref-text)}
[data-testid="stMainBlockContainer"]{padding:0 10px 40px!important;max-width:none!important}
[data-testid="stMainBlockContainer"]>div>[data-testid="stVerticalBlock"]{gap:12px!important}
body:has(.st-key-page-items) :is(#ist-bgl,#ist-bgopt,#lg-dk){display:none!important}
body:has(.st-key-page-items) :is(html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]){background:var(--ref-page)!important}

/* ترويسة RTL: الشعار والحي يميناً، والقائمة واللغة أقصى اليسار. */
.st-key-topbar{direction:rtl!important;display:flex!important;flex-wrap:nowrap!important;align-items:center!important;justify-content:space-between!important;gap:8px!important;width:calc(100% + 20px)!important;margin:0 -10px!important;padding:7px 16px!important;min-height:48px!important;box-sizing:border-box!important;background:var(--ref-soft)!important;border-bottom:1px solid var(--ref-line)!important;box-shadow:none!important;z-index:20}
.st-key-topbar .topin{direction:rtl!important;display:flex!important;align-items:center!important;gap:10px!important;white-space:nowrap!important}
.st-key-topbar .mark{font-size:21px!important;font-weight:700!important;color:var(--ref-purple)!important}
.st-key-topbar .mark i{display:none!important}
.st-key-topbar .hood{font-size:11px!important;color:#574e61!important;background:#f5f2f8!important;border:1px solid #ece7f1!important;border-radius:999px!important;padding:5px 9px!important;gap:4px!important}
.st-key-topbar .location-icon{width:13px;height:13px;fill:none;stroke:var(--ref-purple);stroke-width:2}
.st-key-top-actions{direction:ltr!important;display:flex!important;flex-direction:row!important;align-items:center!important;gap:7px!important;width:auto!important;flex:none!important}
.st-key-top-actions>[data-testid="stElementContainer"],.st-key-top-actions>[data-testid="stLayoutWrapper"]{width:auto!important;flex:none!important}
.st-key-topbar .st-key-sb-ham{display:block!important}
.stApp .st-key-topbar .st-key-sb-ham>.stButton>button{width:34px!important;height:34px!important;min-height:34px!important;padding:0!important;border:0!important;border-radius:7px!important;background:transparent!important;color:#554c60!important;box-shadow:none!important}
.stApp .st-key-topbar .st-key-sb-ham>.stButton>button [data-testid="stIconMaterial"]{color:inherit!important;font-size:20px!important}
.stApp .st-key-topbar .st-key-lang-toggle .stButton>button{direction:ltr!important;display:flex!important;gap:4px!important;align-items:center!important;justify-content:center!important;min-height:32px!important;padding:0 9px!important;border:1px solid #8f58c8!important;border-radius:7px!important;background:transparent!important;color:#6124a3!important;font-size:12px!important;box-shadow:none!important}
.stApp .st-key-topbar .st-key-lang-toggle .stButton>button [data-testid="stIconMaterial"]{font-size:14px!important}
.stApp .st-key-topbar .st-key-lang-toggle .stButton>button p{font-size:12px!important}

/* القائمة اليمنى ثابتة من أول الشاشة إلى آخرها، والخيارات السفلية تبقى في القاع. */
.stApp .st-key-sbnav{position:fixed!important;z-index:9995!important;inset:0 0 0 auto!important;width:146px!important;max-width:146px!important;height:100vh!important;height:100dvh!important;min-height:100vh!important;box-sizing:border-box!important;margin:0!important;padding:12px 9px 8px!important;border-radius:0!important;background:#fff!important;border-left:1px solid #e9e5ee!important;box-shadow:none!important;display:flex!important;flex-direction:column!important;gap:5px!important;overflow-y:auto!important;overflow-x:hidden!important}
.stApp .st-key-sbnav .st-key-sb-ctl{display:flex!important;flex-direction:row!important;justify-content:flex-start!important;align-items:center!important;padding:0 0 8px!important;border:0!important}
.stApp .st-key-sbnav .st-key-sb-x,.stApp .st-key-sbnav .st-key-sb-open{display:none!important}
.stApp .st-key-sbnav .st-key-sb-fold{display:block!important}
.stApp .st-key-sbnav .st-key-sb-ctl .stButton>button{width:24px!important;height:24px!important;min-height:24px!important;padding:0!important;border:1px solid #e6e0ec!important;border-radius:6px!important;background:#fff!important;color:#665a70!important;box-shadow:none!important}
.stApp .st-key-sbnav .st-key-sb-ctl .stButton>button [data-testid="stIconMaterial"]{font-size:15px!important}
.stApp .st-key-sbnav .st-key-sb-fold [data-testid="stMarkdownContainer"]{display:none!important}
.stApp .st-key-sbnav [data-testid="stElementContainer"]:has(.sb-who){display:block!important}
.stApp .st-key-sbnav .sb-who{display:flex!important;gap:8px!important;align-items:center!important;padding:5px 2px 11px!important;border-bottom:1px solid #eeeaf2!important}
.stApp .st-key-sbnav .sb-who img,.stApp .st-key-sbnav .sb-who .avatar{width:29px!important;height:29px!important;min-width:29px!important;font-size:15px!important}
.stApp .st-key-sbnav .sb-who b{font-size:11px!important;color:#292130!important;line-height:1.4!important}
.stApp .st-key-sbnav .sb-who span{font-size:9px!important;color:#817889!important;line-height:1.3!important}
.stApp .st-key-sbnav .st-key-sb-list{display:flex!important;flex-direction:column!important;gap:3px!important;overflow:visible!important}
.stApp .st-key-sbnav .st-key-sb-list [data-testid="stElementContainer"]{width:100%!important}
.stApp .st-key-sbnav .st-key-sb-list .stButton>button{width:100%!important;min-height:29px!important;height:29px!important;padding:0 6px!important;display:flex!important;flex-direction:row!important;justify-content:flex-start!important;gap:6px!important;border:0!important;border-radius:5px!important;background:transparent!important;color:#342c3a!important;box-shadow:none!important}
.stApp .st-key-sbnav .st-key-sb-list .stButton>button [data-testid="stIconMaterial"]{font-size:14px!important;color:inherit!important}
.stApp .st-key-sbnav .st-key-sb-list .stButton>button [data-testid="stMarkdownContainer"]{display:block!important;opacity:1!important;clip-path:none!important;width:auto!important;height:auto!important;position:static!important;flex:1!important;text-align:right!important}
.stApp .st-key-sbnav .st-key-sb-list .stButton>button p{font-size:11px!important;font-weight:500!important;color:inherit!important;white-space:nowrap!important;text-decoration:none!important}
.stApp .st-key-sbnav .st-key-sb-list .stButton [data-testid="stBaseButton-primary"]{background:#f2eafd!important;color:#59209d!important}
.stApp .st-key-sbnav .st-key-sb-list .stButton [data-testid="stBaseButton-primary"] p{font-weight:700!important}
.stApp .st-key-sbnav .st-key-sb-list .stButton>button::after{min-width:13px!important;width:13px!important;height:13px!important;font:600 8px/13px var(--sans)!important;box-shadow:0 0 0 1px #fff!important;inset-inline-end:2px!important;top:-1px!important}
.stApp .st-key-sbnav .st-key-sb-foot{display:flex!important;flex-direction:column!important;margin-top:auto!important;border-top:1px solid #eeeaf2!important;padding-top:6px!important;gap:2px!important}
.stApp .st-key-sbnav .st-key-sb-foot .stButton>button{min-height:26px!important;height:26px!important;padding:0 6px!important;border:0!important;background:transparent!important;color:#584e60!important;box-shadow:none!important;justify-content:flex-start!important}
.stApp .st-key-sbnav .st-key-sb-foot .stButton>button [data-testid="stIconMaterial"]{font-size:14px!important}
.stApp .st-key-sbnav .st-key-sb-foot .stButton>button p{font-size:11px!important;color:inherit!important}
.stApp .st-key-sbnav .st-key-sb-mode{padding:0 4px!important;min-height:28px!important;gap:5px!important}
.stApp .st-key-sbnav .sb-ml{gap:5px!important;color:#554c5e!important}
.stApp .st-key-sbnav .sb-ml .material-symbols-rounded{font-size:14px!important;width:14px!important}
.stApp .st-key-sbnav .sb-ml b{font-size:10px!important}
.stApp .st-key-sbnav [class*="st-key-thm-"] .stButton button{width:30px!important;min-width:30px!important;height:18px!important;min-height:18px!important;padding:1px!important}
.stApp .st-key-sbnav [class*="st-key-thm-"] .stButton button [data-testid="stIconMaterial"]{width:14px!important;height:14px!important;min-width:14px!important;min-height:14px!important;transform:translateX(0)!important;background-size:12px!important}
.stApp .st-key-sbnav .st-key-sb-foot .stButton button [data-testid="stMarkdownContainer"]{position:static!important;width:auto!important;height:auto!important;clip-path:none!important;overflow:visible!important}
.stApp .st-key-sbnav:has(.sb-s-hidden){transform:translateX(calc(100% + 20px))!important;opacity:0!important;visibility:hidden!important;pointer-events:none!important}
.stApp .st-key-sbscrim{display:none!important}

/* البانر: العنوان والأزرار إلى اليمين، إحصاءات مصوّرة إلى اليسار. */
.stApp .st-key-hero{position:relative!important;isolation:isolate!important;width:calc(100% + 20px)!important;margin:0 -10px!important;padding:12px 10px!important;min-height:124px!important;box-sizing:border-box!important;display:flex!important;flex-direction:column!important;gap:0!important;overflow:hidden!important;border-radius:10px!important;background-color:#eee8f7!important;background-image:var(--ref-hero-art)!important;background-size:100% 100%!important;background-position:center!important;box-shadow:none!important;color:#251d30!important}
.stApp .st-key-hero::before,.stApp .st-key-hero::after{content:none!important;display:none!important}
.stApp .st-key-hero>[data-testid="stHorizontalBlock"]{position:relative!important;z-index:1!important;display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;gap:12px!important;align-items:center!important;width:100%!important}
.stApp .st-key-hero [data-testid="stColumn"]{min-width:0!important}
.stApp .st-key-hero h1{font-size:clamp(20px,2.3vw,26px)!important;color:#251d30!important;line-height:1.35!important}
.stApp .st-key-hero .sub,.stApp .st-key-hero .sub p{display:none!important}
.stApp .st-key-hero .gwrap{position:relative!important;margin-inline:auto!important;width:100%!important;max-width:330px!important}
.stApp .st-key-hero .gwrap::before,.stApp .st-key-hero .gwrap::after{content:none!important;display:none!important}
.stApp .st-key-hero .glass{position:relative!important;z-index:1!important;padding:10px 12px!important;border-radius:8px!important;background:rgba(255,255,255,.68)!important;border:1px solid rgba(255,255,255,.84)!important;box-shadow:none!important;color:#3b2b4e!important;overflow:hidden!important}
.stApp .st-key-hero .glass::after{content:none!important;display:none!important}
.stApp .st-key-hero .gstats{display:grid!important;grid-template-columns:repeat(3,minmax(0,1fr))!important;gap:0!important;margin:0!important;direction:rtl!important}
.stApp .st-key-hero .gstats>div{padding:0 8px!important;border-inline-start:1px solid rgba(90,63,118,.18)!important;text-align:center!important;min-width:0!important}
.stApp .st-key-hero .gstats>div:first-child{border-inline-start:0!important}
.stApp .st-key-hero .gstats .stat-count{direction:ltr!important;display:flex!important;align-items:center!important;justify-content:center!important;gap:4px!important;min-height:21px!important}
.stApp .st-key-hero .gstats b{font-size:17px!important;line-height:1.1!important;color:#4c247c!important;white-space:nowrap!important}
.stApp .st-key-hero .gstats .stat-icon{width:14px!important;height:14px!important;flex:none!important;fill:none!important;stroke:currentColor!important;stroke-width:1.6!important;stroke-linecap:round!important;stroke-linejoin:round!important;color:#76608a!important}
.stApp .st-key-hero .gstats span:not(.num){display:block!important;margin-top:3px!important;font-size:9px!important;line-height:1.25!important;color:#61556c!important;white-space:nowrap!important}
.stApp .st-key-hero .gnote,.stApp .st-key-hero .px{display:none!important}
.stApp .st-key-hero [class*="st-key-teal-add"] button{min-height:29px!important;height:29px!important;padding:0 11px!important;border:1px solid #7727c7!important;border-radius:7px!important;background:linear-gradient(135deg,#7626c5,#571aa5)!important;color:#fff!important;box-shadow:none!important}
.stApp .st-key-hero [class*="st-key-teal-add"] button p{font-size:11px!important;color:#fff!important}
.stApp .st-key-hero [class*="st-key-ghost-needs"] button{min-height:29px!important;height:29px!important;padding:0 11px!important;border:1px solid #c7b7d8!important;border-radius:7px!important;background:rgba(255,255,255,.44)!important;color:#5c3878!important;box-shadow:none!important}
.stApp .st-key-hero [class*="st-key-ghost-needs"] button p{font-size:11px!important;color:inherit!important}

/* صف البحث وألسنة التصفح ثم شريط التصنيفات. */
.stApp .st-key-filterbox{gap:8px!important}
.stApp .st-key-filters{direction:rtl!important;flex-wrap:nowrap!important;gap:7px!important;align-items:center!important}
.stApp .st-key-filters>[data-testid="stLayoutWrapper"]:has([data-testid="stTextInput"]){flex:1 1 auto!important;min-width:120px!important;width:auto!important}
.stApp .st-key-filters [data-testid="stTextInputRootElement"]{min-height:34px!important;height:34px!important;border-radius:8px!important;background:#fff!important;border:1px solid #e5e0eb!important;box-shadow:none!important}
.stApp .st-key-filters [data-testid="stTextInputRootElement"] svg{color:#847b8d!important;fill:currentColor!important}
.stApp .st-key-filters input{font-size:12px!important;color:#514958!important}
.stApp .st-key-filters [data-testid="stInputInstructions"]{display:none!important}
.stApp .st-key-browse-tabs{direction:rtl!important;flex-wrap:nowrap!important;gap:5px!important;width:auto!important;flex:none!important}
.stApp .st-key-browse-tabs>[data-testid="stElementContainer"]{width:auto!important;flex:none!important}
.stApp .st-key-browse-tabs .stButton button{min-height:30px!important;height:30px!important;padding:0 11px!important;border:1px solid #ded9e7!important;border-radius:7px!important;background:#fff!important;color:#4f4659!important;box-shadow:none!important;white-space:nowrap!important}
.stApp .st-key-browse-tabs .stButton button p{font-size:11px!important;color:inherit!important;white-space:nowrap!important}
.stApp .st-key-browse-tabs .stButton [data-testid="stBaseButton-primary"]{background:#f2eafd!important;border-color:#9a67ca!important;color:#6423a8!important}
.stApp [class*="st-key-chipscat"]{position:relative!important;direction:rtl!important;flex-wrap:nowrap!important;overflow-x:auto!important;overflow-y:hidden!important;scrollbar-width:none!important;mask-image:none!important;-webkit-mask-image:none!important;gap:0!important;padding:0 0 2px!important;border:1px solid #e9e5ee!important;border-radius:9px!important;background:#fff!important}
.stApp [class*="st-key-chipscat"]::-webkit-scrollbar{display:none!important}
.stApp [class*="st-key-chipscat"]>[data-testid="stElementContainer"]{width:auto!important;flex:none!important;border-inline-start:1px solid #f0edf3!important}
.stApp [class*="st-key-chipscat"]::after{content:"‹";position:sticky;left:0;z-index:4;display:grid;place-items:center;flex:0 0 28px;width:28px;height:38px;margin-inline-start:0;border-inline-end:1px solid #f0edf3;background:#fff;color:#756c80;font:400 20px/1 var(--sans);pointer-events:none}
.stApp [class*="st-key-chipscat"] .stButton button{min-height:38px!important;height:38px!important;padding:0 10px!important;border:0!important;border-radius:0!important;background:transparent!important;color:#554b5f!important;box-shadow:none!important;white-space:nowrap!important}
.stApp [class*="st-key-chipscat"] .stButton button p{font-size:10px!important;color:inherit!important;white-space:nowrap!important}
.stApp [class*="st-key-chipscat"] .stButton button [data-testid="stIconMaterial"]{font-size:15px!important;color:#726781!important}
.stApp [class*="st-key-chipscat"] .stButton [data-testid="stBaseButton-primary"]{background:#f4effa!important;color:#6125a0!important}
.stApp [class*="st-key-chipscat"] .stButton [data-testid="stBaseButton-primary"] [data-testid="stIconMaterial"]{color:#6125a0!important}
.stApp [class*="st-key-chipscat"] .stButton [data-testid="stBaseButton-primary"] p{font-weight:700!important}

/* بطاقات الأغراض: صورة عريضة، عنوان، وقت نشر مسجل، وزر تفاصيل. */
.stApp [class*="st-key-card-g-"]{position:relative!important;display:flex!important;flex-direction:column!important;gap:0!important;overflow:hidden!important;background:var(--ref-surface)!important;border:1px solid var(--ref-line)!important;border-radius:9px!important;box-shadow:none!important;transition:border-color .18s ease!important}
.stApp [class*="st-key-card-g-"]::after{content:none!important;display:none!important}
.stApp [class*="st-key-card-g-"] .card-in{display:block!important}
.stApp [class*="st-key-card-g-"] .card-in .pic{position:relative!important;aspect-ratio:1.9!important;margin:7px 7px 0!important;border-radius:7px!important;background:#f0edf4!important;display:block!important;overflow:hidden!important}
.stApp [class*="st-key-card-g-"] .card-in .pic>img{width:100%!important;height:100%!important;object-fit:cover!important;display:block!important}
.stApp [class*="st-key-card-g-"] .card-in .pic>svg:not(.clock-icon){width:40%!important;height:auto!important;position:absolute!important;inset:30% 30%!important}
.stApp [class*="st-key-card-g-"] .card-heart{position:absolute!important;top:6px!important;left:6px!important;z-index:2!important;width:20px!important;height:20px!important;border-radius:50%!important;display:grid!important;place-items:center!important;background:rgba(255,255,255,.92)!important;color:#6e6576!important;box-shadow:0 1px 3px rgba(0,0,0,.1)!important}
.stApp [class*="st-key-card-g-"] .card-heart svg{width:13px!important;height:13px!important;fill:none!important;stroke:currentColor!important;stroke-width:1.7!important}
.stApp [class*="st-key-card-g-"] .cstat{position:absolute!important;top:6px!important;right:6px!important;z-index:3!important;font-size:8px!important}
.stApp [class*="st-key-card-g-"] .cb{padding:7px 9px 4px!important;display:grid!important;gap:2px!important}
.stApp [class*="st-key-card-g-"] .cb h3{font-size:12px!important;line-height:1.4!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;color:#241d2b!important}
.stApp [class*="st-key-card-g-"] .posted{display:flex!important;align-items:center!important;gap:4px!important;color:#7b7181!important;font-size:10px!important;line-height:1.3!important;margin:0!important}
.stApp [class*="st-key-card-g-"] .clock-icon{width:12px!important;height:12px!important;fill:none!important;stroke:currentColor!important;stroke-width:1.5!important;flex:none!important}
.stApp [class*="st-key-card-g-"] [data-testid="stElementContainer"]:has(.stButton){position:static!important;inset:auto!important;z-index:auto!important;width:auto!important;height:auto!important;padding:0 7px 7px!important;margin-top:auto!important}
.stApp [class*="st-key-card-g-"] .stButton,.stApp [class*="st-key-card-g-"] .stButton button{position:static!important;width:100%!important;height:auto!important;min-height:24px!important;opacity:1!important}
.stApp [class*="st-key-card-g-"] .stButton button{padding:0 6px!important;border:1px solid #c9b2df!important;border-radius:6px!important;background:#f6effd!important;color:#542383!important;box-shadow:none!important}
.stApp [class*="st-key-card-g-"] .stButton button p{font-size:10px!important;color:inherit!important;line-height:1.2!important}
.stApp [class*="st-key-page-items"] .note.fix{padding:7px 11px!important;gap:3px!important;border:1px solid #e3d7ef!important;border-radius:8px!important;background:#f8f4fc!important;color:#6f6479!important}
.stApp [class*="st-key-page-items"] .note.fix b{font-size:12px!important;color:#5d2b93!important}
.stApp [class*="st-key-page-items"] .note.fix p{font-size:11px!important;line-height:1.45!important}

/* الوضع الداكن: أسطح سوداء/بنفسجية، حدود هادئة وبانر بنفسجي مزخرف. */
html[data-theme="dark"]{--ref-page:#0f0b1e;--ref-surface:#171320;--ref-line:#332c3e;--ref-text:#f5f1fa;--ref-muted:#b8afc3;--ref-soft:#100c1c;--ref-hero-art:__DARK_ART__}
html[data-theme="dark"] body,html[data-theme="dark"] .stApp,html[data-theme="dark"] [data-testid="stAppViewContainer"],html[data-theme="dark"] [data-testid="stMain"]{background:var(--ref-page)!important;color:var(--ref-text)!important}
html[data-theme="dark"] .st-key-topbar{background:#110d1e!important;border-color:#292331!important}
html[data-theme="dark"] .st-key-topbar .mark{color:#a885ff!important}
html[data-theme="dark"] .st-key-topbar .hood{background:#21182e!important;border-color:#392b4a!important;color:#e4d9f2!important}
html[data-theme="dark"] .st-key-topbar .location-icon{stroke:#b296ff}
html[data-theme="dark"] .stApp .st-key-topbar .st-key-lang-toggle .stButton>button{border-color:#8e64dc!important;color:#d6c4ff!important}
html[data-theme="dark"] .stApp .st-key-sbnav{background:#171320!important;border-color:#292331!important}
html[data-theme="dark"] .stApp .st-key-sbnav .sb-who b{color:#f4effb!important}
html[data-theme="dark"] .stApp .st-key-sbnav .sb-who span,html[data-theme="dark"] .stApp .st-key-sbnav .sb-ml{color:#b6acc2!important}
html[data-theme="dark"] .stApp .st-key-sbnav .st-key-sb-list .stButton>button{color:#eee8f4!important}
html[data-theme="dark"] .stApp .st-key-sbnav .st-key-sb-list .stButton [data-testid="stBaseButton-primary"]{background:#39284f!important;color:#dfc5ff!important}
html[data-theme="dark"] .stApp .st-key-sbnav .st-key-sb-foot{border-color:#30283a!important}
html[data-theme="dark"] .stApp .st-key-sbnav .st-key-sb-foot .stButton>button{color:#c9bfd3!important}
html[data-theme="dark"] .stApp .st-key-sbnav .st-key-sb-ctl .stButton>button{background:#1b1528!important;border-color:#3a3146!important;color:#d5c9e1!important}
html[data-theme="dark"] .stApp .st-key-hero{background-color:#431a82!important}
html[data-theme="dark"] .stApp .st-key-hero h1{color:#fff!important}
html[data-theme="dark"] .stApp .st-key-hero .glass{background:rgba(255,255,255,.12)!important;border-color:rgba(255,255,255,.2)!important;color:#f6efff!important}
html[data-theme="dark"] .stApp .st-key-hero .gstats>div{border-color:rgba(255,255,255,.2)!important}
html[data-theme="dark"] .stApp .st-key-hero .gstats>div:first-child{border-inline-start:0!important}
html[data-theme="dark"] .stApp .st-key-hero .gstats b{color:#fff!important}
html[data-theme="dark"] .stApp .st-key-hero .gstats .stat-icon{color:#e5d3ff!important}
html[data-theme="dark"] .stApp .st-key-hero .gstats span:not(.num){color:#eee2fa!important}
html[data-theme="dark"] .stApp .st-key-hero [class*="st-key-teal-add"] button{background:linear-gradient(135deg,#a46aff,#8245e6)!important;border-color:#b288f8!important}
html[data-theme="dark"] .stApp .st-key-hero [class*="st-key-ghost-needs"] button{background:rgba(255,255,255,.08)!important;border-color:#8b6ca8!important;color:#f1e8ff!important}
html[data-theme="dark"] .stApp .st-key-filters [data-testid="stTextInputRootElement"]{background:#191521!important;border-color:#393244!important}
html[data-theme="dark"] .stApp .st-key-filters input{color:#f2edf7!important;-webkit-text-fill-color:#f2edf7!important}
html[data-theme="dark"] .stApp .st-key-filters input::placeholder{color:#aaa0b5!important;-webkit-text-fill-color:#aaa0b5!important}
html[data-theme="dark"] .stApp .st-key-filters [data-testid="stTextInputRootElement"] svg{color:#b3a8c0!important}
html[data-theme="dark"] .stApp .st-key-browse-tabs .stButton button{background:#191521!important;border-color:#40364b!important;color:#e6ddea!important}
html[data-theme="dark"] .stApp .st-key-browse-tabs .stButton [data-testid="stBaseButton-primary"]{background:#39284f!important;border-color:#8c66be!important;color:#e4c8ff!important}
html[data-theme="dark"] .stApp [class*="st-key-chipscat"]{background:#171320!important;border-color:#342d3e!important}
html[data-theme="dark"] .stApp [class*="st-key-chipscat"]>[data-testid="stElementContainer"],html[data-theme="dark"] .stApp [class*="st-key-chipscat"]::after{border-color:#30283a!important}
html[data-theme="dark"] .stApp [class*="st-key-chipscat"]::after{background:#171320!important;color:#c6b7d5!important}
html[data-theme="dark"] .stApp [class*="st-key-chipscat"] .stButton button{color:#ddd5e5!important}
html[data-theme="dark"] .stApp [class*="st-key-chipscat"] .stButton button [data-testid="stIconMaterial"]{color:#b6a9c5!important}
html[data-theme="dark"] .stApp [class*="st-key-chipscat"] .stButton [data-testid="stBaseButton-primary"]{background:#392651!important;color:#e0c5ff!important}
html[data-theme="dark"] .stApp [class*="st-key-chipscat"] .stButton [data-testid="stBaseButton-primary"] [data-testid="stIconMaterial"]{color:#e0c5ff!important}
html[data-theme="dark"] .stApp [class*="st-key-card-g-"]{background:#171320!important;border-color:#332c3e!important}
html[data-theme="dark"] .stApp [class*="st-key-card-g-"] .card-in .pic{background:#211b2a!important}
html[data-theme="dark"] .stApp [class*="st-key-card-g-"] .cb h3{color:#f2edf7!important}
html[data-theme="dark"] .stApp [class*="st-key-card-g-"] .posted{color:#b8aec4!important}
html[data-theme="dark"] .stApp [class*="st-key-card-g-"] .card-heart{background:#5a5363!important;color:#fff!important}
html[data-theme="dark"] .stApp [class*="st-key-card-g-"] .stButton button{background:#30243d!important;border-color:#58436e!important;color:#e5d6f5!important}
html[data-theme="dark"] .stApp [class*="st-key-page-items"] .note.fix{background:#211834!important;border-color:#4b3764!important;color:#d5c9e0!important}
html[data-theme="dark"] .stApp [class*="st-key-page-items"] .note.fix b{color:#d9b4ff!important}
html[data-theme="dark"] .stApp .st-key-browse-tabs [data-testid="stBaseButton-secondary"]:hover{background:#30243d!important}

@media(max-width:900px){
 .stApp:has(.st-key-sbnav :is(.sb-s-auto,.sb-s-wide,.sb-s-rail,.sb-s-hidden)) [data-testid="stMain"]{margin-inline-start:146px!important;width:calc(100vw - 146px)!important;max-width:none!important;flex:0 0 calc(100vw - 146px)!important}
 .stApp .st-key-hero>[data-testid="stHorizontalBlock"]{gap:7px!important}
 .stApp .st-key-hero h1{font-size:19px!important}
 .stApp .st-key-hero .gstats>div{padding-inline:5px!important}
 .stApp .st-key-hero .gstats b{font-size:14px!important}
}
@media(max-width:760px){
 .stApp .st-key-filters{flex-wrap:wrap!important}
 .stApp .st-key-filters>[data-testid="stLayoutWrapper"]:has([data-testid="stTextInput"]){flex:1 1 100%!important}
 .stApp .st-key-browse-tabs{width:100%!important;justify-content:flex-start!important}
}
@media(max-width:640px){
 .stApp .st-key-sbnav{width:58px!important;max-width:58px!important;padding:8px 5px!important}
 .stApp:has(.st-key-sbnav :is(.sb-s-auto,.sb-s-wide,.sb-s-rail,.sb-s-hidden)) [data-testid="stMain"]{margin-inline-start:58px!important;width:calc(100vw - 58px)!important;max-width:none!important;flex:0 0 calc(100vw - 58px)!important}
 .stApp .st-key-sbnav .sb-who{display:none!important}
 .stApp .st-key-sbnav .st-key-sb-foot{display:flex!important;margin-top:auto!important}
 .stApp .st-key-sbnav .st-key-sb-mode{justify-content:center!important;padding:2px 0!important}
 .stApp .st-key-sbnav .sb-ml{display:none!important}
 .stApp .st-key-sbnav .st-key-sb-foot .stButton>button{width:42px!important;min-width:42px!important;justify-content:center!important;padding:0!important}
 .stApp .st-key-sbnav .st-key-sb-foot .stButton>button [data-testid="stMarkdownContainer"]{display:none!important}
 .stApp .st-key-sbnav [class*="st-key-thm-"] .stButton button{width:42px!important;min-width:42px!important;height:24px!important;min-height:24px!important}
 .stApp .st-key-sbnav [class*="st-key-thm-"] .stButton button [data-testid="stIconMaterial"]{transform:translateX(0)!important}
 .stApp .st-key-sbnav .st-key-sb-list .stButton>button{width:42px!important;justify-content:center!important;padding:0!important}
 .stApp .st-key-sbnav .st-key-sb-list .stButton>button [data-testid="stMarkdownContainer"]{display:none!important}
 .stApp .st-key-sbnav .st-key-sb-ctl{justify-content:center!important}
 .stApp .st-key-sbnav .st-key-sb-fold{display:none!important}
 .stApp .st-key-sbnav .st-key-sb-list .stButton>button [data-testid="stIconMaterial"]{font-size:19px!important}
 .stApp .st-key-topbar{padding-inline:8px!important;min-height:46px!important}
 .stApp .st-key-topbar .mark{font-size:18px!important}
 .stApp .st-key-topbar .hood{font-size:9px!important;max-width:130px!important;overflow:hidden!important}
 .stApp .st-key-topbar .st-key-sb-ham>.stButton>button{width:30px!important;height:30px!important;min-height:30px!important}
 .stApp .st-key-topbar .st-key-lang-toggle .stButton>button{min-height:30px!important;padding-inline:6px!important}
 .stApp .st-key-hero{padding:9px 8px!important;min-height:108px!important}
 .stApp .st-key-hero>[data-testid="stHorizontalBlock"]{gap:4px!important}
 .stApp .st-key-hero h1{font-size:15px!important}
 .stApp .st-key-hero .glass{padding:7px 5px!important}
 .stApp .st-key-hero .gstats b{font-size:12px!important}
 .stApp .st-key-hero .gstats .stat-icon{width:11px!important;height:11px!important}
 .stApp .st-key-hero .gstats span:not(.num){font-size:7px!important}
 .stApp .st-key-browse-tabs{gap:3px!important}
 .stApp .st-key-browse-tabs .stButton button{padding-inline:6px!important}
 .stApp .st-key-browse-tabs .stButton button p{font-size:9px!important}
 .stApp [class*="st-key-chipscat"] .stButton button{padding-inline:7px!important}
 .stApp [class*="st-key-chipscat"] .stButton button p{font-size:9px!important}
 .stApp [class*="st-key-card-g-"] .cb h3{font-size:11px!important}
}
</style>
"""


def inject():
    """حقن CSS المطابق بعد الثيم والمكونات العامة، دون تغيير منطق التطبيق."""
    css = CSS.replace("__LIGHT_ART__", _svg_uri(_LIGHT_ART)).replace("__DARK_ART__", _svg_uri(_DARK_ART))
    st.markdown(css, unsafe_allow_html=True)
