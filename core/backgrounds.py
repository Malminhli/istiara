"""خلفيات الصفحات: طبقة زخرفة ثابتة ورا المحتوى، تختلف من صفحة لصفحة، وتتحرك بهدوء وتتفاعل مع الماوس واللمس.

الفكرة:
- طبقة وحدة (#ist-bg) يضيفها سكربت صغير في <body> مرة وحدة، ورا كل المحتوى (z-index:-1) وما تاخذ ضغطات.
- كل صفحة لها شكل ولون خاص (مربعات، فقاعات كلام، أسهم، عملات...). نختار الشكل من CSS بـ :has()
  على حاوية الصفحة (st-key-page-<page>)، فما يحتاج بايثون يعرف وش الصفحة.
- الأشكال كلها SVG مكتوبة داخل CSS (data URI) كـ mask، ولونها من متغيرات CSS، فالوضع الليلي يغيّر اللون بس.
- الحركة: transform و opacity بس، 8 أشكال طايرة + نقشة وحدة، وتوقف كلها مع prefers-reduced-motion.

الاستخدام: backgrounds.inject() مرة في كل تشغيل (داخل ui.inject مثلاً).
"""
import urllib.parse
from functools import lru_cache

import streamlit as st


def _mask(inner, vb="0 0 64 64"):
    """شكل أبيض على شفاف، نستخدمه mask ولونه يجي من background."""
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{inner}</svg>'
    return 'url("data:image/svg+xml;charset=utf-8,' + urllib.parse.quote(svg, safe=" =:/,.-") + '")'


_S = 'fill="none" stroke="#fff" stroke-linecap="round" stroke-linejoin="round"'

# ---------- الأشكال الطايرة (64x64) ----------
SHAPES = {
    "sq": f'<rect x="7" y="7" width="50" height="50" rx="15" {_S} stroke-width="3.5"/>',
    "sqf": '<rect x="6" y="6" width="52" height="52" rx="16" fill="#fff"/>',
    "box": f'<g {_S} stroke-width="3.5"><path d="M8 21L32 9l24 12v23L32 56 8 44z"/><path d="M8 21l24 12 24-12M32 33v23M20 15l24 12"/></g>',
    "dot": '<circle cx="32" cy="32" r="22" fill="#fff"/>',
    "ring": f'<circle cx="32" cy="32" r="26" {_S} stroke-width="3"/>',
    "dia": f'<path d="M32 5l27 27-27 27L5 32z" {_S} stroke-width="3.5"/>',
    "bub": f'<path d="M12 10h40a8 8 0 0 1 8 8v22a8 8 0 0 1-8 8H30L16 58V48h-4a8 8 0 0 1-8-8V18a8 8 0 0 1 8-8z" {_S} stroke-width="3.5"/>',
    "bubf": '<path d="M12 10h40a8 8 0 0 1 8 8v22a8 8 0 0 1-8 8H30L16 58V48h-4a8 8 0 0 1-8-8V18a8 8 0 0 1 8-8z" fill="#fff"/>',
    "bubdots": (f'<path d="M12 10h40a8 8 0 0 1 8 8v22a8 8 0 0 1-8 8H30L16 58V48h-4a8 8 0 0 1-8-8V18a8 8 0 0 1 8-8z" {_S} stroke-width="3.5"/>'
                '<circle cx="21" cy="29" r="3.5" fill="#fff"/><circle cx="32" cy="29" r="3.5" fill="#fff"/><circle cx="43" cy="29" r="3.5" fill="#fff"/>'),
    "swap": f'<g {_S} stroke-width="4"><path d="M12 26a21 21 0 0 1 36-9"/><path d="M50 7v11H39"/><path d="M52 38a21 21 0 0 1-36 9"/><path d="M14 57V46h11"/></g>',
    "arrow": f'<g {_S} stroke-width="4.5"><path d="M8 32h46"/><path d="M40 18l14 14-14 14"/></g>',
    "coin": f'<circle cx="32" cy="32" r="26" {_S} stroke-width="3.5"/><circle cx="32" cy="32" r="18" {_S} stroke-width="2" stroke-dasharray="3 5"/>',
    "stack": (f'<g {_S} stroke-width="3.2"><ellipse cx="32" cy="16" rx="20" ry="7"/><path d="M12 16v10c0 4 9 7 20 7s20-3 20-7V16"/>'
              '<path d="M12 26v10c0 4 9 7 20 7s20-3 20-7V26"/><path d="M12 36v10c0 4 9 7 20 7s20-3 20-7V36"/></g>'),
    "coinf": '<circle cx="32" cy="32" r="26" fill="#fff"/>',
    "bell": (f'<g {_S} stroke-width="3.5"><path d="M32 8a4 4 0 0 1 4 4v1.5A17 17 0 0 1 49 30v11l6 7H9l6-7V30a17 17 0 0 1 13-16.5V12a4 4 0 0 1 4-4z"/>'
             '<path d="M26 52a6 6 0 0 0 12 0"/></g>'),
    "hex": f'<path d="M32 4l24 14v28L32 60 8 46V18z" {_S} stroke-width="3.5"/>',
    "hexf": '<path d="M32 4l24 14v28L32 60 8 46V18z" fill="#fff"/>',
    "spark": '<path d="M32 4c3 16 12 25 28 28-16 3-25 12-28 28-3-16-12-25-28-28 16-3 25-12 28-28z" fill="#fff"/>',
    "star": f'<path d="M32 6l7.6 16.4L57 24.6 44 37l3.4 18L32 46.4 16.6 55 20 37 7 24.6l17.4-2.2z" {_S} stroke-width="3.5"/>',
    "plus": f'<path d="M32 10v44M10 32h44" {_S} stroke-width="9"/>',
    "plusl": f'<g {_S} stroke-width="3.5"><rect x="7" y="7" width="50" height="50" rx="15"/><path d="M32 21v22M21 32h22"/></g>',
}

# ---------- النقشات المتكررة: (الرسمة، حجم المربع) ----------
PATTERNS = {
    "grid": (f'<rect x="12" y="12" width="16" height="16" rx="5" {_S} stroke-width="1.6"/>', 40),
    "dots": ('<circle cx="10" cy="10" r="1.7" fill="#fff"/><circle cx="30" cy="30" r="1.7" fill="#fff"/>', 40),
    "talk": (f'<path d="M10 12h16a4 4 0 0 1 4 4v7a4 4 0 0 1-4 4h-8l-5 4v-4h-3a4 4 0 0 1-4-4v-7a4 4 0 0 1 4-4z" {_S} stroke-width="1.5"/>'
             '<circle cx="44" cy="44" r="1.8" fill="#fff"/><circle cx="50" cy="44" r="1.8" fill="#fff"/><circle cx="56" cy="44" r="1.8" fill="#fff"/>', 64),
    "arrows": (f'<g {_S} stroke-width="1.6"><path d="M8 14h14M17 9l5 5-5 5"/><path d="M50 46H36M41 41l-5 5 5 5"/></g>', 60),
    "bubbles": ('<circle cx="12" cy="12" r="4" fill="none" stroke="#fff" stroke-width="1.5"/><circle cx="36" cy="30" r="2" fill="#fff"/>'
                '<circle cx="20" cy="40" r="1.4" fill="#fff"/>', 48),
    "rings": (f'<circle cx="14" cy="14" r="6.5" {_S} stroke-width="1.5"/><circle cx="42" cy="42" r="1.8" fill="#fff"/>', 56),
    "pulse": (f'<circle cx="20" cy="20" r="8" {_S} stroke-width="1.3"/><circle cx="20" cy="20" r="2.2" fill="#fff"/>', 40),
    "hexes": (f'<path d="M14 5l9 5v10l-9 5-9-5V10z" {_S} stroke-width="1.5"/><path d="M40 33l2.2 4.8 4.8 2.2-4.8 2.2L40 47l-2.2-4.8L33 40l4.8-2.2z" fill="#fff"/>', 52),
    "plus": (f'<path d="M16 10v12M10 16h12" {_S} stroke-width="2"/><circle cx="36" cy="36" r="1.8" fill="#fff"/>', 44),
    "mixed": (f'<rect x="8" y="8" width="13" height="13" rx="4" {_S} stroke-width="1.6"/><circle cx="50" cy="14" r="2" fill="#fff"/>'
              f'<circle cx="15" cy="51" r="6" {_S} stroke-width="1.6"/><path d="M51 42l8 8-8 8-8-8z" {_S} stroke-width="1.6"/>', 72),
}

# ---------- كل صفحة: النقشة، 4 أشكال (a,b,c,d)، ولونين للنهار ولونين للّيل، وحركة خاصة ----------
# a = الشكل الكبير، b = شكل معبّى، c = شكل ثاني، d = صغير معبّى.
# anim: الحركة الخاصة لأشكال c و d بس: rise (فقاعات تطلع لفوق) أو pulse (نبض). بدونها كلها تطفو.
THEMES = {
    "base":   dict(pat="mixed",   a="sq",    b="sqf",   c="ring",   d="dia",   day=("#6b47d6", "#1fb5a7"), night=("#9b7bff", "#57e3d8")),
    "items":  dict(pat="grid",    a="box",   b="sqf",   c="sq",     d="dot",   day=("#6b47d6", "#9a7cf0"), night=("#9b7bff", "#c3b0ff")),
    "needs":  dict(pat="talk",    a="bubdots", b="bubf", c="bub",   d="dot",   day=("#14a395", "#6b47d6"), night=("#57e3d8", "#9b7bff")),
    "mine":   dict(pat="arrows",  a="swap",  b="dot",   c="arrow",  d="dia",   day=("#2f6fe0", "#4fb3e8"), night=("#7aa8ff", "#57d0f5")),
    "chats":  dict(pat="bubbles", a="bub",   b="dot",   c="ring",   d="bubf",  day=("#6b47d6", "#14a395"), night=("#a487ff", "#57e3d8"), anim="rise"),
    "mizan":  dict(pat="rings",   a="coin",  b="coinf", c="stack",   d="dot",   day=("#d4930f", "#b5701c"), night=("#ffc857", "#ffa94d")),
    "alerts": dict(pat="pulse",   a="bell",  b="dot",   c="ring",   d="dot",   day=("#7a4fe0", "#d9548f"), night=("#a989ff", "#ff7eb6"), anim="pulse"),
    "me":     dict(pat="hexes",   a="hex",   b="hexf",  c="star",   d="spark", day=("#6b47d6", "#d4930f"), night=("#a487ff", "#ffcf5a")),
    "add":    dict(pat="plus",    a="plusl", b="sqf",   c="plus",   d="dot",   day=("#4f29b7", "#14a395"), night=("#9b7bff", "#57e3d8")),
    "item":   dict(pat="grid",    a="sq",    b="sqf",   c="ring",   d="dot",   day=("#6b47d6", "#9a7cf0"), night=("#9b7bff", "#c3b0ff")),
    "auth":   dict(pat="mixed",   a="sq",    b="sqf",   c="ring",   d="dia",   day=("#6b47d6", "#1fb5a7"), night=("#9b7bff", "#57e3d8")),
}

# 8 أشكال طايرة، أغلبها في أطراف الشاشة: (الشكل, اللون, مكان, حجم, شفافية نهار/ليل, عمق التتبع, مدة, تأخير, حركة x y دوران)
FLOATS = [
    ("a", 1, "left:-28px;top:18%", 132, .16, .40, 16, 20, 0, "14px", "-18px", "8deg"),
    ("b", 2, "right:4%;top:23%", 58, .10, .14, 9, 14, -3, "-10px", "16px", "-12deg"),
    ("c", 2, "left:6%;top:60%", 64, .20, .42, 11, 18, -7, "12px", "-14px", "16deg"),
    ("a", 1, "right:-36px;top:64%", 150, .13, .34, 18, 24, -11, "-16px", "-12px", "-7deg"),
    ("d", 1, "left:15%;top:88%", 26, .16, .30, 6, 12, -2, "10px", "-10px", "40deg"),
    ("d", 2, "right:15%;top:11%", 22, .22, .40, 7, 13, -6, "-8px", "12px", "-30deg"),
    ("c", 1, "right:9%;top:46%", 40, .18, .40, 13, 17, -9, "8px", "-16px", "24deg"),
    ("b", 1, "left:22%;top:34%", 30, .08, .12, 10, 15, -4, "-12px", "10px", "18deg"),
]


def _lighten(hexc, k=.45):
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(round(v + (255 - v) * k) for v in (r, g, b))


def _vars(t):
    p, size = PATTERNS[t["pat"]]
    out = [f'--pat:{_mask(p, f"0 0 {size} {size}")};--pt:{size}px']
    out += [f'--s{k}:{_mask(SHAPES[t[k]])}' for k in "abcd"]
    out.append(f'--h1:{t["day"][0]};--h2:{t["day"][1]};--n1:{t["night"][0]};--n2:{t["night"][1]}')
    anim = t.get("anim")
    if anim == "rise":
        out.append("--an:bg-rise;--ad:normal;--ae:linear")
    elif anim == "pulse":
        out.append("--an:bg-pulse;--ad:normal;--ae:cubic-bezier(.2,.6,.3,1)")
    else:
        out.append("--an:bg-float;--ad:alternate;--ae:ease-in-out")
    return ";".join(out)


_BASE_CSS = """
html body,html body .stApp.stApp,html body .stApp [data-testid="stAppViewContainer"],html body .stApp [data-testid="stMain"]{background:transparent!important}
#ist-bg{position:fixed;inset:0;z-index:-1;pointer-events:none;overflow:hidden;contain:strict;background:#f4f2fb;--c1:var(--h1);--c2:var(--h2);--po:.2}
#ist-bg div,#ist-bg i{position:absolute;display:block;pointer-events:none}
#ist-bg .bg-amb{inset:0}
#ist-bg .bg-amb i{width:80vmax;height:80vmax;border-radius:50%;opacity:.13}
#ist-bg .bg-amb .b1{left:-34vmax;top:-38vmax;background:radial-gradient(closest-side,var(--c1),transparent)}
#ist-bg .bg-amb .b2{right:-36vmax;bottom:-40vmax;background:radial-gradient(closest-side,var(--c2),transparent);opacity:.11}
#ist-bg .bg-par{inset:0;translate:calc(var(--mx,0) * -6px) calc(var(--my,0) * -6px + var(--sp,0) * -28px);transition:translate 1.1s cubic-bezier(.2,.7,.2,1)}
#ist-bg .bg-fade{inset:-40px;opacity:var(--po);-webkit-mask:linear-gradient(90deg,#000 4%,rgba(0,0,0,.28) 24%,rgba(0,0,0,.28) 76%,#000 96%);mask:linear-gradient(90deg,#000 4%,rgba(0,0,0,.28) 24%,rgba(0,0,0,.28) 76%,#000 96%)}
#ist-bg .bg-pat{inset:calc(-1 * var(--pt)) calc(-1 * var(--pt)) 0 0;background:linear-gradient(135deg,var(--c1),var(--c2));
 -webkit-mask:var(--pat) 0 0/var(--pt) var(--pt) repeat;mask:var(--pat) 0 0/var(--pt) var(--pt) repeat;animation:bg-drift 48s linear infinite}
#ist-bg .bg-fl{inset:0}
#ist-bg .f{width:calc(var(--w) * var(--z,1));height:calc(var(--w) * var(--z,1));opacity:var(--o);background:var(--c);
 -webkit-mask:var(--m) center/contain no-repeat;mask:var(--m) center/contain no-repeat;
 translate:calc(var(--mx,0) * var(--d) * -1px) calc(var(--my,0) * var(--d) * -1px + var(--sp,0) * var(--d) * -3px);
 transition:translate 1.3s cubic-bezier(.2,.7,.2,1);animation:bg-float var(--t) ease-in-out var(--dl) infinite alternate}
#ist-bg :is(.f3,.f5,.f6,.f7){animation-name:var(--an);animation-direction:var(--ad);animation-timing-function:var(--ae)}
#ist-bg .bg-glow{left:0;top:0;width:560px;height:560px;border-radius:50%;opacity:0;background:radial-gradient(closest-side,var(--c1),transparent);
 translate:calc(var(--gx,-999px) - 280px) calc(var(--gy,-999px) - 280px);transition:opacity .8s ease,translate .5s cubic-bezier(.2,.7,.2,1);will-change:translate}
#ist-bg.lit .bg-glow{opacity:.12}
@keyframes bg-drift{to{transform:translate3d(var(--pt),var(--pt),0)}}
@keyframes bg-float{from{transform:translate3d(0,0,0) rotate(0)}to{transform:translate3d(var(--fx),var(--fy),0) rotate(var(--fr))}}
@keyframes bg-rise{0%{transform:translate3d(0,60px,0) scale(.85);opacity:0}18%,78%{opacity:var(--o)}100%{transform:translate3d(var(--fx),-140px,0) scale(1.05);opacity:0}}
@keyframes bg-pulse{0%{transform:scale(.5);opacity:0}25%{opacity:var(--o)}100%{transform:scale(1.7);opacity:0}}
html[data-theme="dark"] #ist-bg{background:#0f0b1e;--c1:var(--n1);--c2:var(--n2);--po:.24}
html[data-theme="dark"] #ist-bg .bg-amb i{opacity:.16}
html[data-theme="dark"] #ist-bg .bg-amb .b2{opacity:.12}
html[data-theme="dark"] #ist-bg .f{opacity:var(--on)}
html[data-theme="dark"] #ist-bg.lit .bg-glow{opacity:.2}
@media (max-width:640px){
#ist-bg{--z:.72;--po:.15}
html[data-theme="dark"] #ist-bg{--po:.2}
#ist-bg .bg-fade{-webkit-mask:linear-gradient(180deg,#000,rgba(0,0,0,.6) 45%,#000);mask:linear-gradient(180deg,#000,rgba(0,0,0,.6) 45%,#000)}
#ist-bg .bg-glow{width:360px;height:360px;translate:calc(var(--gx,-999px) - 180px) calc(var(--gy,-999px) - 180px)}
#ist-bg .f7,#ist-bg .f8{display:none}
}
@media (prefers-reduced-motion:reduce){#ist-bg *{animation:none!important;transition:none!important}#ist-bg .bg-glow{display:none}}
@media print{#ist-bg{display:none}}
[data-testid="stElementContainer"]:has(script[data-ist="bg"]){display:none!important}
"""


@lru_cache(maxsize=1)
def css():
    """كل CSS الخلفيات (ثابت، فنبنيه مرة وحدة)."""
    out = [_BASE_CSS]
    # الأشكال الطايرة
    for i, (s, c, pos, w, o, on, d, t, dl, fx, fy, fr) in enumerate(FLOATS, 1):
        out.append(f"#ist-bg .f{i}{{{pos};--w:{w}px;--m:var(--s{s});--c:var(--c{c});--o:{o};--on:{on};--d:{d};"
                   f"--t:{t}s;--dl:{dl}s;--fx:{fx};--fy:{fy};--fr:{fr}}}")
    # كل صفحة. القاعدة العامة (بدون صفحة) تشمل الدخول وصفحة البداية.
    out.append(f"#ist-bg{{{_vars(THEMES['base'])}}}")
    for page, t in THEMES.items():
        if page != "base":
            out.append(f"body:has(.st-key-page-{page}) #ist-bg{{{_vars(t)}}}")
    # صفحة الغرض: لون نوعه ورسمته (من الصورة الكبيرة اللي فيها كلاس ct-النوع)
    from core.ui import ICON, TONES  # هنا عشان ما يصير استيراد دائري لو ui.py استورد هالملف
    for k, (_bg, fg) in TONES.items():
        icon = _mask(f'<g {_S} stroke-width="3.4">{ICON.get(k, ICON["other"])}</g>')
        out.append(f"body:has(.st-key-page-item .bigpic .ct-{k}) #ist-bg{{--h1:{fg};--h2:{_lighten(fg, .35)};"
                   f"--n1:{_lighten(fg, .5)};--n2:{_lighten(fg, .7)};--sa:{icon};--sc:{icon}}}")
    return "<style>\n" + "\n".join(out) + "\n</style>"


# السكربت: يضيف الطبقة مرة وحدة، ويحدّث متغيرات الحركة (--mx --my --gx --gy --sp) على الطبقة نفسها بس، مو على <html>،
# عشان المتصفح ما يعيد حساب ستايل الصفحة كلها مع كل حركة ماوس. ملاحظة: st.html يشيل أي سكربت فيه علامة "أصغر من".
JS = """
(function () {
  if (window.__istbg) return; window.__istbg = 1;
  var d = document, el = d.getElementById('ist-bg');
  function mk(p, c, tag) { var e = d.createElement(tag || 'div'); e.className = c; p.appendChild(e); return e; }
  if (!el) {
    el = d.createElement('div'); el.id = 'ist-bg'; el.setAttribute('aria-hidden', 'true');
    var amb = mk(el, 'bg-amb'); mk(amb, 'b1', 'i'); mk(amb, 'b2', 'i');
    mk(mk(mk(el, 'bg-par'), 'bg-fade'), 'bg-pat');
    var fl = mk(el, 'bg-fl');
    for (var i = 1; i !== 9; i++) mk(fl, 'f f' + i, 'i');
    mk(el, 'bg-glow');
    d.body.insertBefore(el, d.body.firstChild);
  }
  if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var s = el.style, mx = 0, my = 0, gx = -999, gy = -999, sp = 0, lit = false, raf = 0, off = 0;
  function flush() {
    raf = 0;
    s.setProperty('--mx', mx.toFixed(3)); s.setProperty('--my', my.toFixed(3));
    s.setProperty('--gx', gx + 'px'); s.setProperty('--gy', gy + 'px'); s.setProperty('--sp', sp.toFixed(3));
    el.classList.toggle('lit', lit);
  }
  function q() { if (!raf) raf = requestAnimationFrame(flush); }
  function at(x, y) {
    var w = window.innerWidth || 1, h = window.innerHeight || 1;
    mx = Math.max(-1, Math.min(1, x / w * 2 - 1)); my = Math.max(-1, Math.min(1, y / h * 2 - 1));
    gx = Math.round(x); gy = Math.round(y); lit = true; q();
  }
  function rest(ms) {
    clearTimeout(off);
    off = setTimeout(function () { lit = false; mx = 0; my = 0; q(); }, ms);
  }
  window.addEventListener('pointermove', function (e) {
    at(e.clientX, e.clientY);
    if (e.pointerType !== 'mouse') rest(1400);
  }, { passive: true });
  window.addEventListener('pointerdown', function (e) { at(e.clientX, e.clientY); if (e.pointerType !== 'mouse') rest(1400); }, { passive: true });
  d.documentElement.addEventListener('mouseleave', function () { rest(0); });
  window.addEventListener('blur', function () { rest(0); });
  d.addEventListener('scroll', function (e) {
    var t = e.target;
    if (t === d || t === d.documentElement) t = d.scrollingElement;
    if (!t || !t.querySelector || !(t === d.scrollingElement || t.querySelector('[data-testid="stMainBlockContainer"]'))) return;
    var m = t.scrollHeight - t.clientHeight;
    sp = m > 0 ? Math.min(1, t.scrollTop / m) : 0; q();
  }, { capture: true, passive: true });
})();
"""


def inject():
    """يرسم CSS الخلفيات وسكربتها. آمن لو انستدعى كل تشغيل: السكربت يشتغل مرة وحدة بس في الصفحة."""
    st.markdown(css(), unsafe_allow_html=True)
    st.html(f'<script data-ist="bg">{JS}</script>', unsafe_allow_javascript=True)
