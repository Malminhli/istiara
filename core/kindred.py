"""واجهة الرئيسية بأسلوب Kindred: يدين ترسمهم نقاط مثل شاشة LED، تتحرك ببطء وكل كم ثانية تتفكك يد نقطة نقطة وترجع بوضعية ثانية.
الرسم على <canvas> كل إطار (مو فيديو). مصدر الإضاءة: assets/hands.webp (أربع يدين، رسمناها بالكود في tools/hands.c).
الوضعية الأولى: يدين تمتد لبعض. الثانية: يد مفتوحة تعطي، ويد كفها لفوق تستقبل، وهذي فكرة استعارة.

ملاحظة: سكربت st.html ما يقبل الحرف «أصغر من»، فكل المقارنات في JS مكتوبة بالمقلوب (n > i بدل i أصغر من n)."""
import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st

from core import ui

CSS = """<style>
.stApp .st-key-hero{--kd-bg:#f7f7f5;--kd-ink:#111;--kd-mute:#858585;--kd-sub:#666;--kd-line:rgba(17,17,17,.08);
  background:var(--kd-bg)!important;color:var(--kd-ink);min-height:clamp(620px,calc(100vh - 60px),940px);align-items:center!important;
  padding:clamp(56px,11vh,128px) var(--padx) clamp(26px,5vh,56px)!important;gap:clamp(30px,3.6vw,52px)!important;
  box-shadow:inset 0 -1px 0 var(--kd-line)!important}
.stApp .st-key-hero::before,.stApp .st-key-hero::after{content:none!important}
#kdots{position:absolute;inset:0;width:100%;height:100%;display:block;z-index:0;pointer-events:none;border-radius:inherit}
.stApp .st-key-hero>[data-testid="stElementContainer"],.stApp .st-key-hero>[data-testid="stLayoutWrapper"]{position:relative;z-index:1}
.kd-copy{text-align:center;width:min(100%,780px);margin-inline:auto}
.stApp .st-key-hero .kd-copy h1{color:var(--kd-ink)!important;font-weight:600!important;font-size:clamp(38px,4.3vw,66px)!important;line-height:1.24!important}
.kd-copy h1 .l1{display:block;color:var(--kd-mute)}
.stApp .kd-copy p.kd-sub{margin:20px auto 0!important;max-width:42ch;color:var(--kd-sub)!important;font-size:clamp(15px,1.12vw,17px)!important;line-height:1.8!important}
.stApp .st-key-kd-btns{justify-content:center!important;align-items:center!important;gap:12px 14px!important;flex-wrap:wrap}
.stApp .st-key-kd-btns [data-testid="stElementContainer"]{width:auto!important;flex:none}
/* الزر الأسود ووهج الطيف تحته */
.stApp .st-key-kd-join .stButton{position:relative;isolation:isolate}
.stApp .st-key-kd-join .stButton::before{content:"";position:absolute;left:10%;right:10%;bottom:-6px;height:16px;border-radius:50%;z-index:-1;pointer-events:none;
  background:linear-gradient(90deg,#ffcf5a,#7dffa8,#5ad7ff,#9b7bff,#ff6fd8,#ffb36b);filter:blur(9px);opacity:.85;transition:all .3s ease}
.stApp .st-key-kd-join .stButton button{background:#111!important;color:#fff!important;border:0!important;border-radius:999px!important;min-height:48px;padding:12px 26px!important;
  box-shadow:none!important;transition:transform .3s ease!important}
.stApp .st-key-kd-join .stButton button p{font-weight:600!important}
.stApp .st-key-kd-ask .stButton button{background:rgba(255,255,255,.55)!important;color:var(--kd-ink)!important;border:1px solid rgba(17,17,17,.14)!important;border-radius:999px!important;
  min-height:48px;padding:12px 22px!important;box-shadow:none!important;-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);transition:transform .3s ease,border-color .3s ease!important}
@media (hover:hover){
  .stApp .st-key-kd-join .stButton:hover::before{opacity:1;filter:blur(12px);bottom:-9px}
  .stApp .st-key-kd-join .stButton button:hover,.stApp .st-key-kd-ask .stButton button:hover{transform:translateY(-1px)}
  .stApp .st-key-kd-ask .stButton button:hover{border-color:rgba(17,17,17,.3)!important}}
.stApp .st-key-kd-join .stButton button:focus-visible,.stApp .st-key-kd-ask .stButton button:focus-visible{outline:2px solid #7c5cf0!important;outline-offset:3px}
/* حالات المرور والضغط: قواعد الأزرار العامة أقوى، فنثبت ألواننا هنا */
.stApp .st-key-hero .st-key-kd-join .stButton button:is(:hover,:active,:focus){background:#111!important;background-color:#111!important;color:#fff!important;border:0!important}
.stApp .st-key-hero .st-key-kd-join .stButton button:active{background-color:#2a2a2a!important}
.stApp .st-key-hero .st-key-kd-ask .stButton button:is(:hover,:active,:focus){background-color:rgba(255,255,255,.8)!important;color:var(--kd-ink)!important;border-color:rgba(17,17,17,.3)!important}
html[data-theme="dark"] .stApp .st-key-hero .st-key-kd-join .stButton button:is(:hover,:active,:focus){background:#f3f1f8!important;background-color:#f3f1f8!important;color:#111!important}
html[data-theme="dark"] .stApp .st-key-hero .st-key-kd-join .stButton button:active{background-color:#dcd8e6!important}
html[data-theme="dark"] .stApp .st-key-hero .st-key-kd-ask .stButton button:is(:hover,:active,:focus){background-color:rgba(255,255,255,.1)!important;color:var(--kd-ink)!important;border-color:rgba(255,255,255,.34)!important}
/* سطر الأرقام تحت (مكان شعارات الشركاء في Kindred) */
.stApp .st-key-hero [data-testid="stElementContainer"]:has(.kd-stats){margin-top:auto}
.kd-stats{display:flex;flex-wrap:wrap;justify-content:center;gap:12px clamp(26px,4.6vw,66px);padding:0 16px;color:var(--kd-sub);font-size:clamp(14px,1.1vw,16px);font-weight:500}
.kd-stats span{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
.kd-stats svg{width:17px;height:17px;flex:none;opacity:.75}
.kd-stats .num{color:var(--kd-ink)}
/* الليلي: نفس الفكرة بالمقلوب، نقاط فاتحة على أسود دافي */
html[data-theme="dark"] .stApp .st-key-hero{--kd-bg:#0c0b10;--kd-ink:#f3f1f8;--kd-mute:#8e8a9c;--kd-sub:#aaa6b8;--kd-line:rgba(255,255,255,.08)}
html[data-theme="dark"] .stApp .st-key-kd-join .stButton button{background:#f3f1f8!important;color:#111!important}
html[data-theme="dark"] .stApp .st-key-kd-ask .stButton button{background:rgba(255,255,255,.05)!important;border-color:rgba(255,255,255,.18)!important;color:var(--kd-ink)!important}
@media (hover:hover){html[data-theme="dark"] .stApp .st-key-kd-ask .stButton button:hover{border-color:rgba(255,255,255,.34)!important}}
@media (max-width:760px){
  .stApp .st-key-hero{min-height:max(640px,calc(100svh - 64px));padding-top:clamp(40px,8vh,64px)!important}
  .kd-stats{gap:10px 22px;font-size:14px}}
</style>"""

# الرسم نفسه. كل المقارنات بالمقلوب (شوف ملاحظة أول الملف).
JS = r"""
(function () {
  if (window.__kd) { window.__kd.ensure(); return; }
  var SRC = { LA: [0, .06, .47, .40], RA: [.53, .06, .47, .40], LB: [0, .55, .47, .40], RB: [.53, .55, .47, .40] };
  var LOOP = 20, TAU = Math.PI * 2;
  var calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var S = { hero: null, cv: null, cx: null, tiles: null, W: 0, H: 0, run: false, vis: true, t0: 0, frame: 0 };
  function hsh(a, b) { var s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); }
  function clamp(x, a, b) { return x > b ? b : (a > x ? a : x); }
  function sm(a, b, x) { var t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); }
  function mixAt(t, on, off, d) { return sm(on, on + d, t) * (1 - sm(off, off + d, t)); }

  var img = new Image();
  img.onload = function () {
    var T = {};
    for (var k in SRC) {
      var r = SRC[k], sw = img.naturalWidth * r[2], sh = img.naturalHeight * r[3];
      var c = document.createElement('canvas'); c.width = 420; c.height = Math.round(420 * sh / sw);
      var x = c.getContext('2d'); x.imageSmoothingQuality = 'high';
      x.drawImage(img, img.naturalWidth * r[0], img.naturalHeight * r[1], sw, sh, 0, 0, c.width, c.height);
      T[k] = c;
    }
    S.tiles = T; layout(); if (calm) draw(0);
  };
  img.src = '__SRC__';

  var fA = document.createElement('canvas'), fB = document.createElement('canvas');
  var xA = fA.getContext('2d', { willReadFrequently: true }), xB = fB.getContext('2d', { willReadFrequently: true });

  function rel(el) {
    if (!el) return null;
    var h = S.hero.getBoundingClientRect(), r = el.getBoundingClientRect();
    return { x: r.left - h.left, y: r.top - h.top, w: r.width, h: r.height };
  }
  // الشبكة، ومكان اليدين، والمناطق الهادية (ما فيها نقاط) حول العنوان والأزرار والأرقام
  function layout() {
    var hero = S.hero; if (!hero || !S.cv) return;
    var W = hero.clientWidth, H = hero.clientHeight; if (!W || !H) return;
    var DPR = Math.min(2, window.devicePixelRatio || 1);
    if (S.W !== W || S.H !== H) { S.cv.width = Math.round(W * DPR); S.cv.height = Math.round(H * DPR); }
    S.W = W; S.H = H; S.DPR = DPR;
    var step = Math.max(5, W / 205), rs = step * 2.05;
    S.step = step; S.rs = rs; S.cols = Math.ceil(W / step); S.rows = Math.ceil(H / rs); S.R = step * .46;
    fA.width = fB.width = S.cols; fA.height = fB.height = S.rows;
    var portrait = H > W * 1.05; S.portrait = portrait;
    S.hw = W * (portrait ? 1.5 : .5);
    S.hh = S.hw * (.40 * 905) / (.47 * 1600);
    var copy = rel(hero.querySelector('.kd-copy')), btn = rel(hero.querySelector('.st-key-kd-btns')), st = rel(hero.querySelector('.kd-stats'));
    var top = btn ? btn.y + btn.h : H * .5, bot = st ? st.y : H * .9;
    S.cy = portrait ? top + (bot - top) * .46 : (copy ? copy.y + copy.h : H * .4) + (bot - (copy ? copy.y + copy.h : H * .4)) * .56;
    // كل خلية: معامل ثابت (تلاشي الوسط عند الأصابع + المناطق الهادية)
    var zones = [];
    function zone(r, px, py) { if (r && r.w) zones.push({ x: r.x + r.w / 2, y: r.y + r.h / 2, rx: r.w / 2 + px, ry: r.h / 2 + py }); }
    var h1 = hero.querySelector('.kd-copy h1 .l2') || hero.querySelector('.kd-copy h1');
    zone(rel(hero.querySelector('.kd-copy h1')), 30, 14); zone(rel(hero.querySelector('.kd-copy .kd-sub')), 26, 12);
    if (btn) { var bs = hero.querySelectorAll('.st-key-kd-btns .stButton button'); for (var b = 0; bs.length > b; b++) zone(rel(bs[b]), 22, 12); }
    zone(st, 20, 12);
    var n = S.cols * S.rows, Q = new Float32Array(n), SEED = new Float32Array(n);
    for (var j = 0; S.rows > j; j++) for (var i = 0; S.cols > i; i++) {
      var k = j * S.cols + i, x = (i + .5) * step, y = (j + .5) * rs;
      var q = sm(.035, .11, Math.abs((i + .5) / S.cols - .5));
      for (var z = 0; zones.length > z; z++) { var Z = zones[z]; q *= sm(.85, 1.25, Math.hypot((x - Z.x) / Z.rx, (y - Z.y) / Z.ry)); }
      Q[k] = q; SEED[k] = .55 * hsh(i, j) + .45 * hsh(j * 3.1, 7.7);
    }
    S.Q = Q; S.SEED = SEED;
  }

  function place(fx, tile, left, t) {
    var W = S.W, a = TAU * t / LOOP, ph = left ? 0 : Math.PI;
    var reach = (.035 * Math.sin(a + ph) + .012 * Math.sin(2 * a + 1.3 + ph)) * W;
    var sc = 1 + .07 * Math.sin(a + .9 + ph), rot = (left ? 1 : -1) * .045 * Math.sin(a + 2.1 + ph);
    // أطراف الأصابع (تقريباً 95% من عرض الصورة) توقف قبل النص بشوي، والساعد يطلع من طرف الشاشة
    var base = W * .455 - .95 * S.hw;
    var x = left ? base + reach : W - base - S.hw - reach, px = left ? 0 : W, cy = S.cy;
    fx.setTransform(S.cols / W, 0, 0, S.rows / S.H, 0, 0);
    fx.translate(px, cy); fx.rotate(rot); fx.scale(sc, sc); fx.translate(-px, -cy);
    fx.drawImage(tile, x, cy - S.hh / 2, S.hw, S.hh);
  }

  function draw(t) {
    if (!S.tiles || !S.Q || !S.cx) return;
    t = ((t % LOOP) + LOOP) % LOOP;
    var T = S.tiles, cols = S.cols, rows = S.rows;
    [[xA, T.LA, T.RA], [xB, T.LB, T.RB]].forEach(function (f) {
      var fx = f[0]; fx.setTransform(1, 0, 0, 1, 0, 0); fx.fillStyle = '#fff'; fx.fillRect(0, 0, cols, rows);
      place(fx, f[1], true, t); place(fx, f[2], false, t);
    });
    var dA = xA.getImageData(0, 0, cols, rows).data, dB = xB.getImageData(0, 0, cols, rows).data;
    var mL = mixAt(t, 6.2, 14.6, 1.6), mR = mixAt(t, 2.4, 10.4, 1.6), tick = Math.floor(t * 7);
    var c = S.cx, dark = document.documentElement.getAttribute('data-theme') === 'dark';
    c.setTransform(S.DPR, 0, 0, S.DPR, 0, 0); c.clearRect(0, 0, S.W, S.H);
    c.fillStyle = dark ? '#e9e6f2' : '#0d0d0d'; c.beginPath();
    var step = S.step, rs = S.rs, R = S.R, half = cols / 2;
    for (var j = 0; rows > j; j++) {
      var shift = hsh(j, tick) > .965 ? Math.round((hsh(tick, j) - .5) * 8) : 0, y = (j + .5) * rs;
      for (var i = 0; cols > i; i++) {
        var k = j * cols + i, q = S.Q[k]; if (.001 > q) continue;
        var seed = S.SEED[k], m = half > i ? mL : mR, useB = m > seed;
        var si = clamp(i - shift, 0, cols - 1), lum = (useB ? dB : dA)[(j * cols + si) * 4] / 255;
        // الفاتح: الظل نقاط كبيرة. الليلي بالعكس: النقاط فاتحة، فالمكان المضيء هو اللي ياخذ النقاط الكبيرة
        var v = dark ? (lum >= .95 ? 0 : clamp(.2 + (lum - .2) / .6 * .8, .14, 1)) : clamp((1 - lum - .16) / .42, 0, 1); if (!v) continue;
        if (m > .001 && .999 > m) { var dd = Math.abs(seed - m); if (.12 > dd) { v *= dd / .12; if (.4 >= hsh(i + tick, j)) v *= .3; } }
        v *= (.86 + .14 * Math.sin(t * 3.2 + seed * 40)) * q;
        var lv = v >= .87 ? 1 : v >= .65 ? .78 : v >= .39 ? .52 : v >= .13 ? .26 : 0; if (!lv) continue;
        var r = R * (lv === .26 ? .38 : lv), x = (i + .5) * step;
        c.moveTo(x + r, y); c.arc(x, y, r, 0, TAU);
      }
    }
    c.fill();
  }
  function loop(now) {
    if (!S.run) return;
    if (S.vis && !document.hidden) { if ((S.frame++ % 45) === 0) layout(); draw((now - S.t0) / 1000); }
    requestAnimationFrame(loop);
  }
  var ro = new ResizeObserver(function () { layout(); if (calm) draw(0); });
  var io = new IntersectionObserver(function (e) { S.vis = e[0].isIntersecting; });
  function ensure() {
    var hero = document.querySelector('.st-key-hero');
    if (!hero) { S.run = false; S.hero = null; return; }
    if (hero !== S.hero || !S.cv || !hero.contains(S.cv)) {
      if (S.hero) { ro.unobserve(S.hero); io.unobserve(S.hero); }
      S.hero = hero; S.W = 0;
      var cv = document.createElement('canvas'); cv.id = 'kdots'; cv.setAttribute('aria-hidden', 'true');
      hero.insertBefore(cv, hero.firstChild); S.cv = cv; S.cx = cv.getContext('2d');
      ro.observe(hero); io.observe(hero); layout();
    }
    if (calm) { draw(0); return; }
    if (!S.run) { S.run = true; S.t0 = performance.now(); requestAnimationFrame(loop); }
  }
  window.__kd = { ensure: ensure, draw: draw, layout: layout, S: S };
  ensure();
  // ستريمليت يعيد رسم الصفحة: نتأكد كل شوي إن اللوحة باقية داخل الواجهة
  setInterval(ensure, 700);
})();
"""

ICONS = {
    "grid": '<svg viewBox="0 0 20 20" fill="currentColor"><path d="M2 2h7v7H2zm9 0h7v7h-7zM2 11h7v7H2zm9 0h7v7h-7z"/></svg>',
    "free": '<svg viewBox="0 0 20 20" fill="currentColor"><path d="M10 1a9 9 0 110 18 9 9 0 010-18zm-1.2 12.6l6-6-1.4-1.4-4.6 4.6-2.2-2.2-1.4 1.4z"/></svg>',
    "save": '<svg viewBox="0 0 20 20" fill="currentColor"><path d="M10 1l8 4.5v9L10 19l-8-4.5v-9zM10 6l-4 2.3v4.4L10 15l4-2.3V8.3z"/></svg>',
    "pin": '<svg viewBox="0 0 20 20" fill="currentColor"><path d="M10 1a6.5 6.5 0 016.5 6.5C16.5 12.4 10 19 10 19S3.5 12.4 3.5 7.5A6.5 6.5 0 0110 1zm0 4a2.5 2.5 0 100 5 2.5 2.5 0 000-5z"/></svg>',
}


@lru_cache(maxsize=1)
def _hands_uri():
    p = Path(__file__).resolve().parent.parent / "assets" / "hands.webp"
    return "data:image/webp;base64," + base64.b64encode(p.read_bytes()).decode()


def inject():
    ui.md(CSS)
    st.html(f"<script>{JS.replace('__SRC__', _hands_uri())}</script>", unsafe_allow_javascript=True)


def copy(line1, line2, sub):
    """العنوان سطرين (الأول رمادي، الثاني غامق) والوصف تحته، في النص."""
    w1, w2 = line1.split(), line2.split()
    sp = lambda ws, k0: " ".join(f'<span class="w" style="--i:{k0 + k}">{ui.esc(w)}</span>' for k, w in enumerate(ws))
    return (f'<div class="kd-copy"><h1><span class="l1">{sp(w1, 0)}</span><span class="l2">{sp(w2, len(w1))}</span></h1>'
            f'<p class="kd-sub">{ui.esc(sub)}</p></div>')


def stats(rows):
    """rows: [(أيقونة, رقم أو None, الكلام)]"""
    out = []
    for ic, n, txt in rows:
        num = f"{ui.count(n)} " if n is not None else ""
        out.append(f'<span>{ICONS[ic]}{num}{ui.esc(txt)}</span>')
    return f'<div class="kd-stats">{"".join(out)}</div>'
