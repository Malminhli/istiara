"""مقترحات خلفية الموقع (الوضع النهاري): ثلاث أفكار يختار منها صاحب المشروع.

A «شبكة ناعمة»: نقاط صغيرة مرتبة على صفحة بنفسجية فاتحة، وفوقها بقع ضوء كبيرة (بنفسجي وفيروزي) تتحرك ببطء،
   وحول الإصبع أو الماوس تبان النقاط أوضح شوي.
B «زخرفة هندسية»: نقشة نجمة ثمانية (خاتم) بخطوط رفيعة وخفيفة، وكل كم ثانية يمر عليها لمعان ينوّر الخطوط.
C «أشكال زجاجية»: أشكال كبيرة شفافة (مربعات بزوايا دائرية، دوائر، حلقة) تطفو ببطء وتتحرك مع الإصبع والماوس.

كلها طبقة وحدة ثابتة (#ist-bgl) ورا المحتوى (z-index:-1) وما تاخذ ضغطات، والحركة transform و opacity بس،
وتوقف مع prefers-reduced-motion. هذا الملف للوضع النهاري بس؛ الوضع الليلي له ملف ثاني (core/bgopt_dark.py).

شكل الطبقة (عشان ملف الليل يلوّنها):
  #ist-bgl.opt-a > .a-blob.a1/.a2/.a3 + .a-dots + .a-spot > .a-spot-in
  #ist-bgl.opt-b > .b-wash + .b-fade > (.b-lat + .b-shine > .b-band.b1/.b2)
  #ist-bgl.opt-c > .c-wash + .c-p.c1..c7 > .c-f > (.c-sh + .c-s.<kind>.<tint>)
متغيرات الحركة على الطبقة نفسها: --mx --my (من -1 إلى 1)، --px --py (مكان الإصبع بالبكسل)، --sp (نسبة النزول)، وكلاس lit وقت اللمس.

الاستخدام: bgopt_light.inject("A") مرة في كل تشغيل، بدل backgrounds.inject().
"""
import json
import math
import urllib.parse
from functools import lru_cache

import streamlit as st

NAMES = {"A": "شبكة ناعمة", "B": "زخرفة هندسية", "C": "أشكال زجاجية"}


def _svg(inner, size):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}">{inner}</svg>'
    return 'url("data:image/svg+xml;charset=utf-8,' + urllib.parse.quote(svg, safe=" =:/,.-") + '")'


# ---------- المشترك ----------
_BASE = """
html body,html body .stApp.stApp,html body .stApp [data-testid="stAppViewContainer"],html body .stApp [data-testid="stMain"]{background:transparent!important}
#ist-bgl{position:fixed;inset:0;z-index:-1;pointer-events:none;overflow:hidden;contain:strict;background:#f6f4fc}
#ist-bgl div,#ist-bgl i{position:absolute;display:block;pointer-events:none}
@media (prefers-reduced-motion:reduce){#ist-bgl *{animation:none!important;transition:none!important}}
@media print{#ist-bgl{display:none}}
html[data-theme="dark"] #ist-bgl,html.ist-dark #ist-bgl{display:none!important}
[data-testid="stElementContainer"]:has(script[data-ist="bgl"]){display:none!important}
"""

# ---------- A: شبكة ناعمة ----------
_DOT = "radial-gradient(circle at 1.5px 1.5px,var(--dc) 1.1px,transparent 1.6px) 0 0/var(--dg) var(--dg)"
_A = """
#ist-bgl.opt-a{background:linear-gradient(180deg,#f9f8fe 0%,#f3f0fc 55%,#f1f4fb 100%);--dg:22px}
#ist-bgl .a-blob{border-radius:50%;will-change:transform;animation:a-drift var(--t) ease-in-out var(--dl) infinite}
#ist-bgl .a1{width:78vmax;height:78vmax;right:-30vmax;top:-26vmax;--t:38s;--dl:0s;--x1:-7vmax;--y1:5vmax;--x2:-2vmax;--y2:10vmax;
 background:radial-gradient(closest-side,rgba(110,72,224,.30),rgba(110,72,224,.12) 55%,rgba(110,72,224,0))}
#ist-bgl .a2{width:68vmax;height:68vmax;left:-30vmax;top:30vh;--t:44s;--dl:-12s;--x1:8vmax;--y1:-6vmax;--x2:4vmax;--y2:6vmax;
 background:radial-gradient(closest-side,rgba(64,214,202,.34),rgba(64,214,202,.12) 55%,rgba(64,214,202,0))}
#ist-bgl .a3{width:64vmax;height:64vmax;right:-22vmax;bottom:-34vmax;--t:52s;--dl:-26s;--x1:-6vmax;--y1:-8vmax;--x2:5vmax;--y2:-3vmax;
 background:radial-gradient(closest-side,rgba(160,128,248,.26),rgba(160,128,248,.1) 55%,rgba(160,128,248,0))}
#ist-bgl .a-dots{inset:0;--dc:rgba(42,19,97,.17);background:DOT;
 -webkit-mask:radial-gradient(120% 90% at 50% 0%,#000 30%,rgba(0,0,0,.55) 75%,rgba(0,0,0,.4));mask:radial-gradient(120% 90% at 50% 0%,#000 30%,rgba(0,0,0,.55) 75%,rgba(0,0,0,.4))}
#ist-bgl .a-spot{left:0;top:0;width:360px;height:360px;opacity:0;background:radial-gradient(closest-side,rgba(87,227,216,.16),transparent);transition:opacity .22s cubic-bezier(.2,.8,.2,1),transform .22s cubic-bezier(.2,.8,.2,1);
 transform:translate3d(calc(var(--px,-999px) - 180px),calc(var(--py,-999px) - 180px),0);
 -webkit-mask:radial-gradient(closest-side,#000 20%,transparent);mask:radial-gradient(closest-side,#000 20%,transparent)}
#ist-bgl .a-spot-in{left:0;top:0;width:100vw;height:100vh;--dc:rgba(79,41,183,.62);transition:transform .22s cubic-bezier(.2,.8,.2,1);
 transform:translate3d(calc(180px - var(--px,-999px)),calc(180px - var(--py,-999px)),0);
 background:DOT}
#ist-bgl.lit .a-spot{opacity:1}
@keyframes a-drift{0%,100%{transform:translate3d(0,0,0) scale(1)}33%{transform:translate3d(var(--x1),var(--y1),0) scale(1.08)}66%{transform:translate3d(var(--x2),var(--y2),0) scale(.94)}}
@media (max-width:640px){#ist-bgl.opt-a{--dg:20px}#ist-bgl .a-spot{width:260px;height:260px;transform:translate3d(calc(var(--px,-999px) - 130px),calc(var(--py,-999px) - 130px),0)}
 #ist-bgl .a-spot-in{transform:translate3d(calc(130px - var(--px,-999px)),calc(130px - var(--py,-999px)),0)}}
""".replace("DOT", _DOT)


# ---------- B: زخرفة هندسية (نجمة ثمانية / خاتم) ----------
def _pts(cx, cy, ro, ri, n=8):
    """نجمة بـ n رؤوس: نقاط برا (ro) وجوا (ri) بالتناوب، أول رأس على اليمين."""
    out = []
    for k in range(2 * n):
        r = ro if k % 2 == 0 else ri
        a = math.pi * k / n
        out.append(f"{cx + r * math.cos(a):.2f} {cy + r * math.sin(a):.2f}")
    return "M" + " L".join(out) + "z"


def _star(cx, cy, h=20.0):
    # الخاتم: مربعين متداخلين نصف ضلعهم h. حدوده 16 نقطة: الرؤوس على بعد h*جذر2، والزوايا الداخلة على بعد h/cos(22.5)
    ro, ri = h * 2 ** .5, h / math.cos(math.pi / 8)
    return (f'<path d="{_pts(cx, cy, ro, ri)}"/>'
            f'<path d="{_pts(cx, cy, ro * .4, ri * .4)}" stroke-width="1"/>')


# نجمة في نص المربع ونجوم على الزوايا: رؤوسها تتلاقى، والفراغ بينها يصير صلبان (نقشة النجمة والصليب)
_LAT = _svg('<g fill="none" stroke="#fff" stroke-width="1.25" stroke-linejoin="round">'
            + "".join(_star(x, y) for x, y in ((40, 40), (0, 0), (80, 0), (0, 80), (80, 80)))
            + '</g><g fill="#fff">' + "".join(f'<circle cx="{x}" cy="{y}" r="1.7"/>' for x, y in ((40, 0), (0, 40), (80, 40), (40, 80)))
            + '</g>', 80)

_B = """
#ist-bgl.opt-b{background:linear-gradient(180deg,#f8f6fd 0%,#f4f1fc 60%,#f0f3fb 100%);--tile:84px}
#ist-bgl .b-wash{inset:0;background:radial-gradient(70vmax 55vmax at 100% 0%,rgba(110,72,224,.14),transparent 70%),
 radial-gradient(60vmax 50vmax at 0% 100%,rgba(64,214,202,.16),transparent 70%)}
#ist-bgl .b-fade{inset:0;-webkit-mask:radial-gradient(75% 60% at 50% 45%,rgba(0,0,0,.55),#000 85%);mask:radial-gradient(75% 60% at 50% 45%,rgba(0,0,0,.55),#000 85%)}
#ist-bgl .b-lat,#ist-bgl .b-shine{inset:0;-webkit-mask:LAT 0 0/var(--tile) var(--tile) repeat;mask:LAT 0 0/var(--tile) var(--tile) repeat}
#ist-bgl .b-lat{background:linear-gradient(160deg,rgba(79,41,183,.22),rgba(110,72,224,.17) 50%,rgba(31,170,160,.2))}
#ist-bgl .b-band{top:-30vh;left:0;height:160vh;width:46vmax;will-change:transform;
 background:linear-gradient(90deg,rgba(87,227,216,0),rgba(87,227,216,.85) 38%,rgba(107,71,214,.9) 62%,rgba(107,71,214,0));
 animation:b-sweep 11s cubic-bezier(.45,.05,.35,1) infinite}
#ist-bgl .b-band.b2{width:30vmax;opacity:.6;animation-delay:-5.5s;animation-duration:11s;
 background:linear-gradient(90deg,rgba(107,71,214,0),rgba(107,71,214,.7) 50%,rgba(107,71,214,0))}
@keyframes b-sweep{0%{transform:translate3d(115vw,0,0) skewX(-22deg)}55%,100%{transform:translate3d(-60vmax,0,0) skewX(-22deg)}}
@media (max-width:640px){#ist-bgl.opt-b{--tile:64px}#ist-bgl .b-band{width:60vmax}#ist-bgl .b-band.b2{width:40vmax}
 #ist-bgl .b-fade{-webkit-mask:linear-gradient(180deg,#000,rgba(0,0,0,.45) 35%,rgba(0,0,0,.45) 70%,#000);mask:linear-gradient(180deg,#000,rgba(0,0,0,.45) 35%,rgba(0,0,0,.45) 70%,#000)}}
""".replace("LAT", _LAT)


# ---------- C: أشكال زجاجية ----------
# (الشكل, اللون, المكان, العرض, الارتفاع, الدوران, عمق التتبع, مدة الطفو, تأخير, حركة x, حركة y, دوران الطفو)
SHAPES = [
    ("sq", "p", "right:-64px;top:31%", 280, 280, 16, 22, 24, -4, "-14px", "22px", "6deg"),
    ("ci", "t", "left:-72px;top:20%", 230, 230, 0, 16, 28, -11, "18px", "-16px", "0deg"),
    ("ring", "m", "right:-46px;top:70%", 250, 250, 0, 32, 32, -7, "-16px", "-20px", "24deg"),
    ("sq", "t", "left:3%;top:80%", 120, 120, -14, 46, 19, -3, "12px", "-14px", "-10deg"),
    ("ci", "p", "right:6%;top:17%", 72, 72, 0, 60, 17, -9, "-10px", "14px", "0deg"),
    ("pill", "l", "left:-54px;top:55%", 250, 100, -28, 20, 26, -15, "16px", "12px", "-5deg"),
    ("ring", "t", "left:9%;top:11%", 66, 66, 0, 54, 21, -5, "10px", "-12px", "30deg"),
]

_C = """
#ist-bgl.opt-c{background:linear-gradient(170deg,#f8f6ff 0%,#f2eefd 55%,#eef5fb 100%);--z:1}
#ist-bgl .c-wash{inset:0;background:radial-gradient(60vmax 45vmax at 85% 15%,rgba(140,108,240,.16),transparent 70%),
 radial-gradient(55vmax 45vmax at 10% 70%,rgba(64,214,202,.14),transparent 70%)}
#ist-bgl .c-p{width:calc(var(--w) * var(--z));height:calc(var(--h) * var(--z));
 transform:translate3d(calc(var(--mx,0) * var(--d) * -1px),calc(var(--my,0) * var(--d) * -1px + var(--sp,0) * var(--d) * -4px),0);
 transition:transform 1.4s cubic-bezier(.2,.7,.2,1)}
#ist-bgl .c-f{inset:0;transform:rotate(var(--r));animation:c-float var(--t) ease-in-out var(--dl) infinite alternate}
#ist-bgl .c-sh{left:8%;right:8%;top:30%;bottom:-24%;border-radius:50%;background:radial-gradient(closest-side,rgba(66,34,160,.20),rgba(66,34,160,.07) 60%,transparent)}
#ist-bgl .c-s{inset:0;border-radius:30%;
 background:radial-gradient(110% 80% at 22% 12%,rgba(255,255,255,.95),rgba(255,255,255,.35) 32%,rgba(255,255,255,0) 58%),
  radial-gradient(90% 70% at 85% 100%,var(--deep),transparent 70%),linear-gradient(150deg,var(--g1),var(--g2));
 box-shadow:inset 0 0 0 1.5px rgba(255,255,255,.75),inset 0 -14px 30px -8px var(--deep),inset 0 10px 22px -10px rgba(255,255,255,.9)}
#ist-bgl .c-s.ci{border-radius:50%}
#ist-bgl .c-s.pill{border-radius:999px}
#ist-bgl .c-s.ring{border-radius:50%;box-shadow:none;--rw:23%;
 background:radial-gradient(70% 60% at 28% 18%,rgba(255,255,255,.95),rgba(255,255,255,0) 50%),
  conic-gradient(from 210deg,var(--g1),var(--g2),var(--deep),var(--g1),rgba(255,255,255,.9),var(--g1));
 -webkit-mask:radial-gradient(closest-side,transparent calc(100% - var(--rw)),#000 calc(100% - var(--rw) + 1px));
 mask:radial-gradient(closest-side,transparent calc(100% - var(--rw)),#000 calc(100% - var(--rw) + 1px))}
#ist-bgl .c-p:has(.ring) .c-sh{left:18%;right:18%;top:84%;bottom:-16%;opacity:.7}
#ist-bgl .c-s.p{--g1:rgba(212,200,255,.85);--g2:rgba(126,94,236,.5);--deep:rgba(79,41,183,.32)}
#ist-bgl .c-s.t{--g1:rgba(214,252,247,.9);--g2:rgba(80,220,208,.5);--deep:rgba(18,150,140,.3)}
#ist-bgl .c-s.m{--g1:rgba(200,186,255,.85);--g2:rgba(87,227,216,.6);--deep:rgba(79,41,183,.38)}
#ist-bgl .c-s.l{--g1:rgba(232,224,255,.95);--g2:rgba(156,126,246,.6);--deep:rgba(96,60,210,.34)}
@keyframes c-float{from{transform:rotate(var(--r)) translate3d(0,0,0)}to{transform:rotate(calc(var(--r) + var(--fr))) translate3d(var(--fx),var(--fy),0)}}
@media (max-width:640px){#ist-bgl.opt-c{--z:.7}#ist-bgl .c-p{opacity:.82}#ist-bgl .c1{top:47%!important}#ist-bgl .c3{top:76%!important}}
"""


def _c_css():
    out = [_C]
    for i, (_k, _t, pos, w, h, r, d, t, dl, fx, fy, fr) in enumerate(SHAPES, 1):
        out.append(f"#ist-bgl .c{i}{{{pos};--w:{w}px;--h:{h}px;--d:{d}}}"
                   f"#ist-bgl .c{i} .c-f{{--r:{r}deg;--t:{t}s;--dl:{dl}s;--fx:{fx};--fy:{fy};--fr:{fr}}}")
    return "\n".join(out)


# شجرة عناصر كل خيار: [كلاس, [أبناء]] (يبنيها السكربت؛ JSON ما فيه علامة "أصغر من")
TREES = {
    "A": [["a-blob a1", []], ["a-blob a2", []], ["a-blob a3", []], ["a-dots", []], ["a-spot", [["a-spot-in", []]]]],
    "B": [["b-wash", []], ["b-fade", [["b-lat", []], ["b-shine", [["b-band b1", []], ["b-band b2", []]]]]]],
    "C": [["c-wash", []]] + [[f"c-p c{i}", [["c-f", [["c-sh", []], [f"c-s {k} {t}", []]]]]]
                             for i, (k, t, *_r) in enumerate(SHAPES, 1)],
}


def _opt(option):
    o = str(option or "A").strip().upper()[:1]
    return o if o in TREES else "A"


@lru_cache(maxsize=4)
def css(option="A"):
    """CSS الخيار (A أو B أو C) للوضع النهاري، داخل <style>."""
    o = _opt(option)
    body = {"A": _A, "B": _B, "C": _c_css()}[o]
    return "<style>\n" + _BASE + body + "\n</style>"


# السكربت: يبني الطبقة مرة وحدة (ويعيد بناها لو تغيّر الخيار)، ويحدّث متغيرات الحركة على الطبقة بس.
# ملاحظة: st.html يشيل أي سكربت فيه علامة "أصغر من".
JS = """
(function () {
  var d = document, opt = 'OPT', tree = TREE;
  var el = d.getElementById('ist-bgl');
  function mk(p, n) { var e = d.createElement(n[0].indexOf('a-blob') === 0 ? 'i' : 'div'); e.className = n[0]; n[1].forEach(function (c) { mk(e, c); }); p.appendChild(e); }
  if (!el || el.getAttribute('data-opt') !== opt) {
    if (el) el.remove();
    el = d.createElement('div'); el.id = 'ist-bgl'; el.className = 'opt-' + opt.toLowerCase();
    el.setAttribute('data-opt', opt); el.setAttribute('aria-hidden', 'true');
    tree.forEach(function (n) { mk(el, n); });
    d.body.insertBefore(el, d.body.firstChild);
  }
  if (window.__istbgl) return; window.__istbgl = 1;
  if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var mx = 0, my = 0, px = -999, py = -999, sp = 0, lit = false, raf = 0, off = 0;
  function flush() {
    raf = 0; var e = d.getElementById('ist-bgl'); if (!e) return; var s = e.style;
    s.setProperty('--mx', mx.toFixed(3)); s.setProperty('--my', my.toFixed(3));
    s.setProperty('--px', px + 'px'); s.setProperty('--py', py + 'px'); s.setProperty('--sp', sp.toFixed(3));
    e.classList.toggle('lit', lit);
  }
  function q() { if (!raf) raf = requestAnimationFrame(flush); }
  function at(x, y) {
    var w = window.innerWidth || 1, h = window.innerHeight || 1;
    mx = Math.max(-1, Math.min(1, x / w * 2 - 1)); my = Math.max(-1, Math.min(1, y / h * 2 - 1));
    px = Math.round(x); py = Math.round(y); lit = true; q();
  }
  function rest(ms) { clearTimeout(off); off = setTimeout(function () { lit = false; mx = 0; my = 0; q(); }, ms); }
  function onp(e) { at(e.clientX, e.clientY); if (e.pointerType !== 'mouse') rest(1600); }
  window.addEventListener('pointermove', onp, { passive: true });
  window.addEventListener('pointerdown', onp, { passive: true });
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


def inject(option="A"):
    """يرسم خلفية الخيار (A أو B أو C). آمن لو انستدعى كل تشغيل: الطبقة تنبني مرة، وتنعاد بس لو تغيّر الخيار."""
    o = _opt(option)
    st.markdown(css(o), unsafe_allow_html=True)
    js = JS.replace("OPT", o).replace("TREE", json.dumps(TREES[o]))
    st.html(f'<script data-ist="bgl">{js}</script>', unsafe_allow_javascript=True)
