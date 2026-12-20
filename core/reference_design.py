"""طبقة العرض المطابقة لمرجع استعارة المعتمد (فاتح/داكن).

تُحمّل بعد CSS المكونات العامة حتى تبقى منطقية التطبيق الحالية كما هي.
"""
import streamlit as st

CSS = r"""
<style>
:root{--ref-purple:#6420b7;--ref-deep:#37146e;--ref-tint:#f2eafd;--ref-page:#fff;--ref-surface:#fff;--ref-line:#e8e5ed;--ref-text:#241c2e;--ref-muted:#756d7f;--ref-hero:#f1e9ff}
html,body,.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:var(--ref-page)!important}
.stApp{color:var(--ref-text)}
[data-testid="stMainBlockContainer"]{padding:0 10px 40px!important;max-width:none!important}
[data-testid="stMainBlockContainer"]>div>[data-testid="stVerticalBlock"]{gap:12px!important}
.stApp:has(.st-key-sbnav :is(.sb-s-auto,.sb-s-wide,.sb-s-rail,.sb-s-hidden)) [data-testid="stMain"]{margin-inline-start:146px!important;width:calc(100vw - 146px)!important;max-width:none!important;min-width:0!important;flex:0 0 calc(100vw - 146px)!important}
.st-key-topbar{direction:rtl!important;display:flex!important;flex-wrap:nowrap!important;align-items:center!important;justify-content:space-between!important;gap:8px!important;width:calc(100% + 20px)!important;margin:0 -10px!important;padding:8px 16px!important;min-height:56px!important;background:#fbfafc!important;border-bottom:1px solid #eeeaf2!important;box-shadow:none!important}
.st-key-topbar .topin{direction:rtl!important;display:flex;align-items:center;gap:10px;white-space:nowrap}
.st-key-topbar .mark{font-size:22px!important;color:#6420b7!important}
.st-key-topbar .mark i{display:none!important}
.st-key-topbar .hood{font-size:11px!important;color:#584d67!important;background:#f5f2f8;border:1px solid #ece7f1;border-radius:999px;padding:5px 9px;gap:4px}
.st-key-topbar .location-icon{width:13px;height:13px;fill:none;stroke:#6420b7;stroke-width:2}
.st-key-top-actions{direction:ltr!important;display:flex!important;flex-direction:row!important;align-items:center!important;gap:7px!important;width:auto!important;flex:none!important}
.st-key-top-actions>[data-testid="stElementContainer"],.st-key-top-actions>[data-testid="stLayoutWrapper"]{width:auto!important;flex:none!important}
.st-key-topbar .st-key-sb-ham{display:block!important}
.stApp .st-key-topbar .st-key-sb-ham>.stButton>button{width:34px!important;height:34px!important;min-height:34px!important;border:0!important;border-radius:7px!important;background:transparent!important;color:#544a61!important;box-shadow:none!important}
.stApp .st-key-topbar .st-key-sb-ham>.stButton>button [data-testid="stIconMaterial"]{color:inherit!important;font-size:20px!important}
.stApp .st-key-topbar .st-key-lang-toggle .stButton>button{direction:ltr;display:flex;gap:4px;align-items:center;justify-content:center;min-height:34px!important;padding:0 9px!important;border:1px solid #8f58c8!important;border-radius:7px!important;background:transparent!important;color:#6124a3!important;font-size:12px!important}
.stApp .st-key-topbar .st-key-lang-toggle .stButton>button [data-testid="stIconMaterial"]{font-size:14px!important}
.stApp .st-key-topbar .st-key-lang-toggle .stButton>button p{font-size:12px!important}
/* Right navigation: fixed flush to all viewport edges; independent from document scrolling. */
.stApp .st-key-sbnav{position:fixed!important;z-index:9995!important;top:0!important;right:0!important;bottom:0!important;left:auto!important;width:146px!important;max-width:146px!important;height:100dvh!important;min-height:100vh!important;margin:0!important;padding:14px 9px 8px!important;border-radius:0!important;background:#fff!important;border-left:1px solid #e9e5ee!important;box-shadow:none!important;display:flex!important;flex-direction:column!important;gap:5px!important;overflow-y:auto!important;overflow-x:hidden!important}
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
.stApp .st-key-topbar .st-key-sb-ham{display:block!important}
/* Compact hero, matching the image reference's text-right / stats-left arrangement. */
.stApp .st-key-hero{position:relative!important;width:calc(100% + 20px)!important;margin:0 -10px!important;padding:12px 10px!important;min-height:124px!important;display:flex!important;flex-direction:column!important;gap:0!important;overflow:hidden!important;border-radius:10px!important;background:linear-gradient(120deg,#eee8fa 0%,#e7dff5 50%,#f6f2fc 100%)!important;box-shadow:none!important;color:#251d30!important}
.stApp .st-key-hero::before{opacity:.35!important;background:radial-gradient(ellipse at 25% 15%,rgba(255,255,255,.85),transparent 30%),radial-gradient(ellipse at 42% 100%,rgba(155,120,210,.25),transparent 36%)!important}
.stApp .st-key-hero::after{display:none!important}
.stApp .st-key-hero>[data-testid="stHorizontalBlock"]{display:flex!important;flex-direction:row!important;flex-wrap:nowrap!important;gap:12px!important;align-items:center!important}
.stApp .st-key-hero [data-testid="stColumn"]{min-width:0!important}
.stApp .st-key-hero h1{font-size:clamp(20px,2.3vw,26px)!important;color:#261c31!important;line-height:1.35!important}
.stApp .st-key-hero .sub,.stApp .st-key-hero .sub p{max-width:none!important;margin-top:3px!important;font-size:10px!important;line-height:1.4!important;color:#63566e!important}
.stApp .st-key-hero .gwrap{margin-inline:auto;max-width:330px!important}
.stApp .st-key-hero .glass{padding:9px 12px!important;border-radius:7px!important;background:rgba(255,255,255,.52)!important;border:1px solid rgba(255,255,255,.66)!important;box-shadow:none!important;color:#3b2b4e!important}
.stApp .st-key-hero .glass .lbl{font-size:9px!important;color:#5d5069!important}
.stApp .st-key-hero .glass .lbl::before{display:none!important}
.stApp .st-key-hero .gstats{gap:0!important;margin-top:3px!important}
.stApp .st-key-hero .gstats>div{padding:0 8px!important;border-inline-start:1px solid rgba(90,63,118,.17)!important;text-align:center!important}
.stApp .st-key-hero .gstats>div:first-child{border:0!important}
.stApp .st-key-hero .gstats b{font-size:17px!important;color:#4c247c!important}
.stApp .st-key-hero .gstats span:not(.num){font-size:8px!important;color:#61556c!important;margin-top:2px!important}
.stApp .st-key-hero .gnote,.stApp .st-key-hero .px{display:none!important}
.stApp .st-key-hero [class*="st-key-teal-add"] button{min-height:28px!important;height:28px!important;padding:0 10px!important;border:1px solid #7727c7!important;border-radius:6px!important;background:linear-gradient(135deg,#7626c5,#571aa5)!important;color:#fff!important;box-shadow:none!important}
.stApp .st-key-hero [class*="st-key-teal-add"] button p{font-size:10px!important;color:#fff!important}
.stApp .st-key-hero [class*="st-key-ghost-needs"] button{min-height:28px!important;height:28px!important;padding:0 10px!important;border:1px solid #c7b7d8!important;border-radius:6px!important;background:rgba(255,255,255,.35)!important;color:#5c3878!important}
.stApp .st-key-hero [class*="st-key-ghost-needs"] button p{font-size:10px!important;color:inherit!important}
/* Search and RTL browsing tabs in one compact horizontal row. */
.stApp .st-key-filterbox{gap:7px!important}
.stApp .st-key-filters{direction:rtl!important;flex-wrap:nowrap!important;gap:7px!important;align-items:center!important}
.stApp .st-key-filters>[data-testid="stLayoutWrapper"]:has([data-testid="stTextInput"]){flex:1 1 auto!important;min-width:120px!important;width:auto!important}
.stApp .st-key-filters [data-testid="stTextInputRootElement"]{min-height:34px!important;height:34px!important;border-radius:7px!important;background:#fff!important;border:1px solid #e5e0eb!important}
.stApp .st-key-filters input{font-size:12px!important}
.stApp .st-key-filters [data-testid="stInputInstructions"]{display:none!important}
.stApp .st-key-browse-tabs{direction:rtl!important;flex-wrap:nowrap!important;gap:5px!important;width:auto!important;flex:none!important}
.stApp .st-key-browse-tabs>[data-testid="stElementContainer"]{width:auto!important;flex:none!important}
.stApp .st-key-browse-tabs .stButton button{min-height:30px!important;height:30px!important;padding:0 10px!important;border:1px solid #ded9e7!important;border-radius:6px!important;background:#fff!important;color:#4f4659!important;box-shadow:none!important}
.stApp .st-key-browse-tabs .stButton button p{font-size:12px!important;color:inherit!important;white-space:nowrap!important}
.stApp .st-key-browse-tabs .stButton [data-testid="stBaseButton-primary"]{background:#f2eafd!important;border-color:#9a67ca!important;color:#6423a8!important}
.stApp [class*="st-key-chipscat"]{direction:rtl!important;flex-wrap:nowrap!important;overflow-x:auto!important;overflow-y:hidden!important;scrollbar-width:none!important;mask-image:none!important;-webkit-mask-image:none!important;gap:0!important;padding:0 0 3px!important;border:1px solid #e9e5ee!important;border-radius:8px!important;background:#fff!important}
.stApp [class*="st-key-chipscat"]::-webkit-scrollbar{display:none!important}
.stApp [class*="st-key-chipscat"]>[data-testid="stElementContainer"]{width:auto!important;flex:none!important;border-inline-start:1px solid #f0edf3!important}
.stApp [class*="st-key-chipscat"] .stButton button{min-height:38px!important;height:38px!important;padding:0 10px!important;border:0!important;border-radius:0!important;background:transparent!important;color:#554b5f!important;box-shadow:none!important}
.stApp [class*="st-key-chipscat"] .stButton button p{font-size:11px!important;color:inherit!important;white-space:nowrap!important}
.stApp [class*="st-key-chipscat"] .stButton [data-testid="stBaseButton-primary"]{background:#f4effa!important;color:#6125a0!important}
.stApp [class*="st-key-chipscat"] .stButton [data-testid="stBaseButton-primary"] p{font-weight:700!important}
/* Four photo cards, with the explicit detail button visible below content. */
.stApp [class*="st-key-card-g-"]{background:var(--ref-surface)!important;border:1px solid var(--ref-line)!important;border-radius:8px!important;box-shadow:none!important;overflow:hidden!important;gap:0!important}
.stApp [class*="st-key-card-g-"] .card-in .pic{position:relative!important;aspect-ratio:1.9!important;margin:6px 6px 0!important;border-radius:6px!important;background:#f0edf4!important;display:block!important}
.stApp [class*="st-key-card-g-"] .card-in .pic>img{width:100%!important;height:100%!important;object-fit:cover!important}
.stApp [class*="st-key-card-g-"] .card-in .pic>svg:not(.clock-icon){width:40%!important;height:auto!important;position:absolute;inset:30% 30%!important}
.stApp [class*="st-key-card-g-"] .card-heart{position:absolute!important;top:6px!important;left:6px!important;z-index:2!important;width:20px;height:20px;border-radius:50%;display:grid;place-items:center;background:rgba(255,255,255,.9);color:#6e6576;box-shadow:0 1px 3px rgba(0,0,0,.1)}
.stApp [class*="st-key-card-g-"] .card-heart svg{width:13px!important;height:13px!important;fill:none!important;stroke:currentColor!important;stroke-width:1.7!important}
.stApp [class*="st-key-card-g-"] .cstat{position:absolute!important;top:6px!important;right:6px!important;z-index:3!important;font-size:8px!important}
.stApp [class*="st-key-card-g-"] .cb{padding:7px 8px 4px!important;display:grid!important;gap:2px!important}
.stApp [class*="st-key-card-g-"] .cb h3{font-size:12px!important;line-height:1.4!important;white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;color:#241d2b!important}
.stApp [class*="st-key-card-g-"] .posted{display:flex!important;align-items:center!important;gap:4px!important;color:#7b7181!important;font-size:10px!important;line-height:1.3!important}
.stApp [class*="st-key-card-g-"] .clock-icon{width:12px!important;height:12px!important;fill:none!important;stroke:currentColor!important;stroke-width:1.5!important;flex:none!important}
.stApp [class*="st-key-card-g-"] [data-testid="stElementContainer"]:has(.stButton){position:static!important;inset:auto!important;z-index:auto!important;width:auto!important;height:auto!important;padding:0 7px 7px!important}
.stApp [class*="st-key-card-g-"] .stButton,.stApp [class*="st-key-card-g-"] .stButton button{position:static!important;width:100%!important;height:auto!important;min-height:24px!important;opacity:1!important}
.stApp [class*="st-key-card-g-"] .stButton button{padding:0 6px!important;border:1px solid #c9b2df!important;border-radius:5px!important;background:#f6effd!important;color:#542383!important;box-shadow:none!important}
.stApp [class*="st-key-card-g-"] .stButton button p{font-size:10px!important;color:inherit!important;line-height:1.2!important}
/* Guest notice stays informative without adding an unrelated turquoise panel to the reference layout. */
.stApp [class*="st-key-page-items"] .note.fix{padding:7px 11px!important;gap:3px!important;border:1px solid #e3d7ef!important;border-radius:8px!important;background:#f8f4fc!important;color:#6f6479!important}
.stApp [class*="st-key-page-items"] .note.fix b{font-size:12px!important;color:#5d2b93!important}
.stApp [class*="st-key-page-items"] .note.fix p{font-size:11px!important;line-height:1.45!important}
/* Light defaults for chips/details use CSS variables so other cards remain legible. */
html[data-theme="dark"]{--ref-page:#100c1c;--ref-surface:#1d1828;--ref-line:#393244;--ref-text:#f5f1fa;--ref-muted:#aaa1b7}
html[data-theme="dark"] body,html[data-theme="dark"] .stApp,html[data-theme="dark"] [data-testid="stAppViewContainer"],html[data-theme="dark"] [data-testid="stMain"]{background:var(--ref-page)!important;color:var(--ref-text)!important}
html[data-theme="dark"] .st-key-topbar{background:#110d1e!important;border-color:#292331!important}
html[data-theme="dark"] .st-key-topbar .mark{color:#a885ff!important}
html[data-theme="dark"] .st-key-topbar .hood{background:#21182e;border-color:#392b4a;color:#e4d9f2}
html[data-theme="dark"] .st-key-topbar .location-icon{stroke:#b296ff}
html[data-theme="dark"] .stApp .st-key-topbar .st-key-lang-toggle .stButton>button{border-color:#8e64dc!important;color:#d6c4ff!important}
html[data-theme="dark"] .stApp .st-key-sbnav{background:#171222!important;border-color:#292331!important}
html[data-theme="dark"] .stApp .st-key-sbnav .sb-who b{color:#f4effb!important}
html[data-theme="dark"] .stApp .st-key-sbnav .sb-who span,html[data-theme="dark"] .stApp .st-key-sbnav .sb-ml{color:#b6acc2!important}
html[data-theme="dark"] .stApp .st-key-sbnav .st-key-sb-list .stButton>button{color:#eee8f4!important}
html[data-theme="dark"] .stApp .st-key-sbnav .st-key-sb-list .stButton [data-testid="stBaseButton-primary"]{background:#3a2858!important;color:#d7b7ff!important}
html[data-theme="dark"] .stApp .st-key-sbnav .st-key-sb-foot{border-color:#30283a!important}
html[data-theme="dark"] .stApp .st-key-sbnav .st-key-sb-foot .stButton>button{color:#c9bfd3!important}
html[data-theme="dark"] .stApp .st-key-sbnav .st-key-sb-ctl .stButton>button{background:#1b1528!important;border-color:#3a3146!important;color:#d5c9e1!important}
html[data-theme="dark"] .stApp .st-key-hero{background:linear-gradient(115deg,#38117c 0%,#5718aa 56%,#31116c 100%)!important;box-shadow:none!important}
html[data-theme="dark"] .stApp .st-key-hero::before{opacity:.55!important;background:radial-gradient(ellipse at 65% 75%,rgba(153,98,239,.55),transparent 45%),radial-gradient(ellipse at 15% 0%,rgba(198,150,255,.2),transparent 40%)!important}
html[data-theme="dark"] .stApp .st-key-hero h1{color:#fff!important}
html[data-theme="dark"] .stApp .st-key-hero .sub,html[data-theme="dark"] .stApp .st-key-hero .sub p{color:#e0d2ef!important}
html[data-theme="dark"] .stApp .st-key-hero .glass{background:rgba(255,255,255,.11)!important;border-color:rgba(255,255,255,.16)!important}
html[data-theme="dark"] .stApp .st-key-hero .glass .lbl,html[data-theme="dark"] .stApp .st-key-hero .gstats span:not(.num){color:#e8ddf5!important}
html[data-theme="dark"] .stApp .st-key-hero .gstats b{color:#fff!important}
html[data-theme="dark"] .stApp .st-key-hero [class*="st-key-teal-add"] button{background:linear-gradient(135deg,#a46aff,#8245e6)!important;border-color:#a46aff!important}
html[data-theme="dark"] .stApp .st-key-hero [class*="st-key-ghost-needs"] button{background:rgba(255,255,255,.08)!important;border-color:#8b6ca8!important;color:#f1e8ff!important}
html[data-theme="dark"] .stApp .st-key-filters [data-testid="stTextInputRootElement"]{background:#1d1828!important;border-color:#3a3243!important}
html[data-theme="dark"] .stApp .st-key-filters input{color:#f2edf7!important;-webkit-text-fill-color:#f2edf7!important}
html[data-theme="dark"] .stApp .st-key-browse-tabs .stButton button{background:#1d1828!important;border-color:#42364f!important;color:#e6ddea!important}
html[data-theme="dark"] .stApp .st-key-browse-tabs .stButton [data-testid="stBaseButton-primary"]{background:#3a2858!important;border-color:#8c66be!important;color:#e4c8ff!important}
html[data-theme="dark"] .stApp [class*="st-key-chipscat"]{background:#1a1524!important;border-color:#3a3243!important}
html[data-theme="dark"] .stApp [class*="st-key-chipscat"]>[data-testid="stElementContainer"]{border-color:#30283a!important}
html[data-theme="dark"] .stApp [class*="st-key-chipscat"] .stButton button{color:#ddd5e5!important}
html[data-theme="dark"] .stApp [class*="st-key-chipscat"] .stButton [data-testid="stBaseButton-primary"]{background:#392651!important;color:#e0c5ff!important}
html[data-theme="dark"] .stApp [class*="st-key-card-g-"]{background:#1d1828!important;border-color:#393244!important}
html[data-theme="dark"] .stApp [class*="st-key-card-g-"] .cb h3{color:#f2edf7!important}
html[data-theme="dark"] .stApp [class*="st-key-card-g-"] .posted{color:#b8aec4!important}
html[data-theme="dark"] .stApp [class*="st-key-card-g-"] .card-heart{background:#5a5363;color:#fff}
html[data-theme="dark"] .stApp [class*="st-key-card-g-"] .stButton button{background:#332842!important;border-color:#58436e!important;color:#e5d6f5!important}
html[data-theme="dark"] .stApp [class*="st-key-page-items"] .note.fix{background:#211834!important;border-color:#4b3764!important;color:#d5c9e0!important}
html[data-theme="dark"] .stApp [class*="st-key-page-items"] .note.fix b{color:#d9b4ff!important}
html[data-theme="dark"] .stApp .st-key-browse-tabs [data-testid="stBaseButton-secondary"]:hover{background:#30243d!important}
@media(max-width:900px){
 .stApp:has(.st-key-sbnav :is(.sb-s-auto,.sb-s-wide,.sb-s-rail,.sb-s-hidden)) [data-testid="stMain"]{margin-inline-start:146px!important;width:calc(100vw - 146px)!important;max-width:none!important;flex:0 0 calc(100vw - 146px)!important}
 .stApp .st-key-hero>[data-testid="stHorizontalBlock"]{gap:7px!important}
 .stApp .st-key-hero .sub,.stApp .st-key-hero .sub p{display:none!important}
 .stApp .st-key-hero h1{font-size:19px!important}
 .stApp .st-key-hero .gstats>div{padding-inline:5px!important}
 .stApp .st-key-hero .gstats b{font-size:14px!important}
}
@media(max-width:640px){
 .stApp .st-key-sbnav{width:58px!important;max-width:58px!important;padding:8px 5px!important}
 .stApp:has(.st-key-sbnav :is(.sb-s-auto,.sb-s-wide,.sb-s-rail,.sb-s-hidden)) [data-testid="stMain"]{margin-inline-start:58px!important;width:calc(100vw - 58px)!important;max-width:none!important;flex:0 0 calc(100vw - 58px)!important}
 .stApp .st-key-sbnav .sb-who,.stApp .st-key-sbnav .st-key-sb-foot{display:none!important}
 .stApp .st-key-sbnav .st-key-sb-list .stButton>button{width:42px!important;justify-content:center!important;padding:0!important}
 .stApp .st-key-sbnav .st-key-sb-list .stButton>button [data-testid="stMarkdownContainer"]{display:none!important}
 .stApp .st-key-sbnav .st-key-sb-ctl{justify-content:center!important}
 .stApp .st-key-sbnav .st-key-sb-fold{display:none!important}
 .stApp .st-key-sbnav .st-key-sb-list .stButton>button [data-testid="stIconMaterial"]{font-size:19px!important}
 .stApp .st-key-topbar{padding-inline:8px!important;min-height:48px!important}
 .stApp .st-key-topbar .mark{font-size:18px!important}
 .stApp .st-key-topbar .hood{font-size:9px!important;max-width:130px;overflow:hidden}
 .stApp .st-key-topbar .st-key-sb-ham>.stButton>button{width:30px!important;height:30px!important;min-height:30px!important}
 .stApp .st-key-topbar .st-key-lang-toggle .stButton>button{min-height:30px!important;padding-inline:6px!important}
 .stApp .st-key-hero{padding:9px 8px!important;min-height:112px!important}
 .stApp .st-key-hero>[data-testid="stHorizontalBlock"]{gap:4px!important}
 .stApp .st-key-hero h1{font-size:15px!important}
 .stApp .st-key-hero .glass{padding:7px 5px!important}
 .stApp .st-key-hero .gstats b{font-size:12px!important}
 .stApp .st-key-hero .gstats span:not(.num){font-size:7px!important}
 .stApp .st-key-browse-tabs{gap:3px!important}
 .stApp .st-key-browse-tabs .stButton button{padding-inline:5px!important}
 .stApp .st-key-browse-tabs .stButton button p{font-size:8px!important}
 .stApp [class*="st-key-chipscat"] .stButton button{padding-inline:7px!important}
 .stApp [class*="st-key-chipscat"] .stButton button p{font-size:9px!important}
 .stApp [class*="st-key-card-g-"] .cb h3{font-size:11px!important}
}
</style>
"""


def inject():
    """حقن CSS بعد الثيم والمكونات العامة، دون تغيير منطق التطبيق."""
    st.markdown(CSS, unsafe_allow_html=True)
