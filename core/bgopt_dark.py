"""خلفيات مقترحة للوضع الليلي (3 اقتراحات يختار منها صاحب المشروع). كل اقتراح له نسخة نهارية في bgopt_light.py.

- A «شبكة ناعمة»: نقاط صغيرة خفيفة على كامل الصفحة، وورا منها 3 بقع ضوء كبيرة (بنفسجي وتركوازي) تتحرك ببطء شديد.
  النقاط اللي فوق البقع تاخذ لونها، كأن الضوء ينعكس عليها. ولمسة الإصبع (أو الماوس) تنوّر النقاط حولها شوي.
- B «زخرفة هندسية»: شبكة نجوم ثمانية (زخرفة إسلامية) بخطوط رفيعة جداً، ويمر عليها كل كم ثانية شعاع ضوء هادي
  يخلي الخطوط تلمع (تركوازي إلى بنفسجي) ويكمّل طريقه.
- C «أشكال زجاجية»: أشكال كبيرة زجاجية (مربعات بزوايا دائرية، دوائر، حلقة) بحواف تلمع، تطفو ببطء
  وتتحرك شوي مع الإصبع أو الماوس (عمق مختلف لكل شكل). بدون blur ثقيل: الزجاج كله تدرجات وحدود.

كل القواعد تحت html[data-theme="dark"]، فالنهاري ما يتأثر (الطبقة مخفية فيه).
الحركة: transform و opacity بس، وتوقف كلها مع prefers-reduced-motion.

الاستخدام: bgopt_dark.inject("a") (أو "b" أو "c") مرة في كل تشغيل، بدل backgrounds.inject().
"""
import json
import math
import urllib.parse
from functools import lru_cache

import streamlit as st

D = 'html[data-theme="dark"]'
PAGE = "#0f0b1e"  # نفس --page في الوضع الليلي (core/theme.py)
OPTIONS = ("a", "b", "c")


def _opt(option) -> str:
    o = str(option or "a").strip().lower()
    return o if o in OPTIONS else "a"


def _svg(inner, vb):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}">{inner}</svg>'
    return 'url("data:image/svg+xml;charset=utf-8,' + urllib.parse.quote(svg, safe=" =:/,.-") + '")'


# ---------- B: بلاطة النجمة الثمانية ----------
def _star(cx, cy, r):
    """محيط نجمة ثمانية (16 رأس: 8 بعيدة و8 قريبة)."""
    ri = r * 0.7654  # نصف القطر الداخلي لنجمة {8/2}
    pts = []
    for k in range(16):
        a, rr = math.radians(k * 22.5), (r if k % 2 == 0 else ri)
        pts.append(f"{cx + rr * math.cos(a):.2f} {cy + rr * math.sin(a):.2f}")
    return "M" + "L".join(pts) + "Z"


def _lattice_path(t=96):
    """زخرفة «النجمة والصليب»: نجمة في نص البلاطة ونجمة في كل زاوية، رؤوسها المايلة تتلامس،
    والفراغ بينها يطلع صلبان. البلاطة تتكرر بدون فواصل."""
    r = t / (2 * math.sqrt(2))
    return "".join(_star(x, y, r) for x, y in ((t / 2, t / 2), (0, 0), (t, 0), (0, t), (t, t)))


def _lattice(width, t=96, extra=""):
    path = _lattice_path(t)
    inner = (f'<path d="{path}" fill="none" stroke="#fff" stroke-width="{width}" '
             f'stroke-linejoin="round" stroke-linecap="round"/>{extra}')
    return _svg(inner, f"0 0 {t} {t}")


# نقطة صغيرة في نص كل نجمة (جوهرة)
_JEWELS = '<circle cx="48" cy="48" r="1.6" fill="#fff"/>' + "".join(
    f'<circle cx="{x}" cy="{y}" r="1.6" fill="#fff"/>' for x in (0, 96) for y in (0, 96))


# ---------- شكل الطبقة لكل اقتراح: [كلاس, أولاد...] ----------
DOM = {
    "a": [["oa-base"], ["oa-glow", ["oa-g1"], ["oa-g2"], ["oa-g3"]], ["oa-dots"],
          ["oa-lit", ["oa-g1"], ["oa-g2"], ["oa-g3"], ["oa-spot"]], ["oa-vig"]],
    "b": [["ob-base"], ["ob-amb", ["om1"], ["om2"]],
          ["ob-fade", ["ob-lat"], ["ob-jw"], ["ob-halo", ["ob-band"]], ["ob-core", ["ob-band"]]], ["ob-vig"]],
    "c": [["oc-base"], ["oc-amb", ["om1"], ["om2"], ["om3"]],
          ["oc-s oc-s1", ["oc-g"]], ["oc-s oc-s2", ["oc-g"]], ["oc-s oc-s3", ["oc-g"]],
          ["oc-s oc-s4", ["oc-g"]], ["oc-s oc-s5", ["oc-g"]], ["oc-s oc-s6", ["oc-g"]], ["oc-spot"], ["oc-vig"]],
}

_COMMON = f"""
#ist-bgopt{{display:none}}
{D} body,{D} .stApp.stApp,{D} .stApp [data-testid="stAppViewContainer"],{D} .stApp [data-testid="stMain"]{{background:transparent!important}}
{D} #ist-bgopt{{display:block;position:fixed;inset:0;z-index:-1;pointer-events:none;overflow:hidden;contain:strict;background:{PAGE}}}
{D} #ist-bgopt i{{position:absolute;display:block;pointer-events:none}}
[data-testid="stElementContainer"]:has(script[data-ist="bgopt"]){{display:none!important}}
@media (prefers-reduced-motion:reduce){{{D} #ist-bgopt *{{animation:none!important;transition:none!important}}}}
@media print{{#ist-bgopt{{display:none!important}}}}
"""

# ---------- A: شبكة ناعمة ----------
_A = """
%D #ist-bgopt .oa-base{inset:0;background:radial-gradient(130% 70% at 50% -12%,#1b1142 0%,rgba(27,17,66,0) 62%),linear-gradient(180deg,#110c25 0%,#0e0a1d 55%,#0b0817 100%)}
%D #ist-bgopt .oa-glow,%D #ist-bgopt .oa-lit{inset:0}
%D #ist-bgopt :is(.oa-glow,.oa-lit) i{border-radius:50%;will-change:transform}
%D #ist-bgopt .oa-g1{width:92vmax;height:92vmax;right:-38vmax;top:-46vmax;animation:oa-d1 44s ease-in-out infinite alternate}
%D #ist-bgopt .oa-g2{width:74vmax;height:74vmax;left:-42vmax;top:22vh;animation:oa-d2 56s ease-in-out -18s infinite alternate}
%D #ist-bgopt .oa-g3{width:86vmax;height:86vmax;right:-30vmax;bottom:-52vmax;animation:oa-d3 50s ease-in-out -9s infinite alternate}
%D #ist-bgopt .oa-glow .oa-g1{background:radial-gradient(closest-side,rgba(124,92,240,.42),rgba(79,41,183,.16) 52%,rgba(79,41,183,0))}
%D #ist-bgopt .oa-glow .oa-g2{background:radial-gradient(closest-side,rgba(87,227,216,.17),rgba(87,227,216,.05) 55%,rgba(87,227,216,0))}
%D #ist-bgopt .oa-glow .oa-g3{background:radial-gradient(closest-side,rgba(98,58,214,.30),rgba(42,19,97,.18) 55%,rgba(42,19,97,0))}
/* نقاط ثابتة خفيفة في كل مكان، وتخف تحت */
%D #ist-bgopt .oa-dots{inset:0;background:radial-gradient(circle,rgba(214,204,255,.15) 0 1px,rgba(214,204,255,0) 1.5px) 0 0/22px 22px;
 -webkit-mask:linear-gradient(180deg,#000 0%,rgba(0,0,0,.7) 55%,rgba(0,0,0,.35) 100%);mask:linear-gradient(180deg,#000 0%,rgba(0,0,0,.7) 55%,rgba(0,0,0,.35) 100%)}
/* نفس النقاط بس ملونة بلون البقع اللي تحتها: البقع نفسها بحركتها، ومقصوصة على شكل النقاط */
%D #ist-bgopt .oa-lit{-webkit-mask:radial-gradient(circle,#000 0 1.15px,transparent 1.7px) 0 0/22px 22px;mask:radial-gradient(circle,#000 0 1.15px,transparent 1.7px) 0 0/22px 22px}
%D #ist-bgopt .oa-lit .oa-g1{background:radial-gradient(closest-side,rgba(190,170,255,.95),rgba(140,110,250,.45) 50%,rgba(124,92,240,0))}
%D #ist-bgopt .oa-lit .oa-g2{background:radial-gradient(closest-side,rgba(120,240,230,.85),rgba(87,227,216,.3) 50%,rgba(87,227,216,0))}
%D #ist-bgopt .oa-lit .oa-g3{background:radial-gradient(closest-side,rgba(170,145,255,.7),rgba(124,92,240,.25) 50%,rgba(124,92,240,0))}
%D #ist-bgopt .oa-spot{left:0;top:0;width:300px;height:300px;border-radius:50%;opacity:0;
 background:radial-gradient(closest-side,rgba(150,245,236,.95),rgba(87,227,216,.35) 45%,rgba(87,227,216,0));
 translate:calc(var(--qgx,-999px) - 150px) calc(var(--qgy,-999px) - 150px);transition:opacity .9s ease,translate .6s cubic-bezier(.2,.7,.2,1)}
%D #ist-bgopt.lit .oa-spot{opacity:1}
%D #ist-bgopt .oa-vig{inset:0;background:radial-gradient(140% 100% at 50% 40%,rgba(11,8,23,0) 55%,rgba(8,6,18,.55) 100%)}
@keyframes oa-d1{from{transform:translate3d(0,0,0) scale(1)}to{transform:translate3d(-14vmax,10vmax,0) scale(1.12)}}
@keyframes oa-d2{from{transform:translate3d(0,0,0) scale(1.05)}to{transform:translate3d(16vmax,-12vmax,0) scale(.92)}}
@keyframes oa-d3{from{transform:translate3d(0,0,0) scale(.95)}to{transform:translate3d(-18vmax,-14vmax,0) scale(1.08)}}
@media (max-width:640px){
%D #ist-bgopt .oa-dots{background-size:20px 20px}
%D #ist-bgopt .oa-lit{-webkit-mask-size:20px 20px;mask-size:20px 20px}
%D #ist-bgopt .oa-g1{width:120vmax;height:120vmax;right:-62vmax;top:-58vmax}
%D #ist-bgopt .oa-g2{width:100vmax;height:100vmax;left:-64vmax;top:28vh}
%D #ist-bgopt .oa-spot{width:240px;height:240px;translate:calc(var(--qgx,-999px) - 120px) calc(var(--qgy,-999px) - 120px)}
}
"""

# ---------- B: زخرفة هندسية ----------
_B = """
%D #ist-bgopt{--qtl:104px}
%D #ist-bgopt .ob-base{inset:0;background:linear-gradient(180deg,#120c27 0%,#0f0b1e 50%,#0c0919 100%)}
%D #ist-bgopt .ob-amb{inset:0}
%D #ist-bgopt .ob-amb i{border-radius:50%}
%D #ist-bgopt .ob-amb .om1{width:110vmax;height:110vmax;left:50%;top:-78vmax;margin-left:-55vmax;background:radial-gradient(closest-side,rgba(98,62,220,.30),rgba(79,41,183,0));animation:ob-br 14s ease-in-out infinite alternate}
%D #ist-bgopt .ob-amb .om2{width:80vmax;height:80vmax;left:-40vmax;bottom:-50vmax;background:radial-gradient(closest-side,rgba(87,227,216,.10),rgba(87,227,216,0));animation:ob-br 17s ease-in-out -6s infinite alternate}
/* الشبكة أوضح في الأطراف وفوق، وأخف ورا المحتوى في النص */
%D #ist-bgopt .ob-fade{inset:0;-webkit-mask:radial-gradient(75% 62% at 50% 56%,rgba(0,0,0,.34) 0%,rgba(0,0,0,.58) 55%,#000 100%);
 mask:radial-gradient(75% 62% at 50% 56%,rgba(0,0,0,.34) 0%,rgba(0,0,0,.58) 55%,#000 100%)}
%D #ist-bgopt :is(.ob-lat,.ob-jw,.ob-halo,.ob-core){inset:0;-webkit-mask:var(--qm) 50% 0/var(--qtl) var(--qtl) repeat;mask:var(--qm) 50% 0/var(--qtl) var(--qtl) repeat}
%D #ist-bgopt .ob-lat{--qm:LAT;background:linear-gradient(160deg,rgba(200,186,255,.34),rgba(160,138,245,.2) 50%,rgba(120,220,214,.2))}
%D #ist-bgopt .ob-jw{--qm:JW;background:rgba(160,240,232,.45)}
%D #ist-bgopt .ob-halo{--qm:HALO;opacity:.42}
%D #ist-bgopt .ob-core{--qm:LAT}
/* شعاع الضوء: شريط مايل عريض يمشي من طرف لطرف، ثم يرتاح كم ثانية */
%D #ist-bgopt .ob-band{left:-50%;top:-50%;width:200%;height:200%;will-change:transform;
 background:linear-gradient(112deg,rgba(87,227,216,0) 41%,rgba(87,227,216,.16) 46%,rgba(87,227,216,.6) 48.8%,rgba(190,174,255,.95) 50%,rgba(124,92,240,.55) 51.3%,rgba(124,92,240,.16) 54%,rgba(124,92,240,0) 59%);
 transform:translate3d(-62%,0,0);animation:ob-sweep 11s cubic-bezier(.45,.05,.4,1) 1.2s infinite}
%D #ist-bgopt .ob-vig{inset:0;background:radial-gradient(140% 100% at 50% 45%,rgba(11,8,23,0) 50%,rgba(8,6,18,.6) 100%)}
@keyframes ob-sweep{0%{transform:translate3d(-62%,0,0)}62%{transform:translate3d(62%,0,0)}100%{transform:translate3d(62%,0,0)}}
@keyframes ob-br{from{opacity:.75;transform:scale(1)}to{opacity:1;transform:scale(1.06)}}
@media (max-width:640px){%D #ist-bgopt{--qtl:84px}}
"""

# ---------- C: أشكال زجاجية ----------
_C = """
%D #ist-bgopt .oc-spot{left:0;top:0;width:380px;height:380px;border-radius:50%;opacity:0;pointer-events:none;mix-blend-mode:screen;
 background:radial-gradient(closest-side,rgba(87,227,216,.07),rgba(124,92,240,.045) 50%,rgba(124,92,240,0));
 translate:calc(var(--qgx,-999px) - 190px) calc(var(--qgy,-999px) - 190px);transition:opacity .9s ease,translate .6s cubic-bezier(.2,.7,.2,1)}
%D #ist-bgopt.lit .oc-spot{opacity:.85}
@media (max-width:640px){%D #ist-bgopt .oc-spot{width:260px;height:260px;translate:calc(var(--qgx,-999px) - 130px) calc(var(--qgy,-999px) - 130px)}}
%D #ist-bgopt .oc-base{inset:0;background:radial-gradient(120% 60% at 85% 0%,#1d1246 0%,rgba(29,18,70,0) 60%),linear-gradient(180deg,#110c24 0%,#0e0a1d 60%,#0b0817 100%)}
%D #ist-bgopt .oc-amb{inset:0}
%D #ist-bgopt .oc-amb i{border-radius:50%}
%D #ist-bgopt .oc-amb .om1{width:70vmax;height:70vmax;right:-26vmax;top:-22vmax;background:radial-gradient(closest-side,rgba(110,76,236,.34),rgba(110,76,236,0))}
%D #ist-bgopt .oc-amb .om2{width:60vmax;height:60vmax;left:-28vmax;top:40vh;background:radial-gradient(closest-side,rgba(87,227,216,.15),rgba(87,227,216,0))}
%D #ist-bgopt .oc-amb .om3{width:64vmax;height:64vmax;right:-20vmax;bottom:-34vmax;background:radial-gradient(closest-side,rgba(79,41,183,.30),rgba(79,41,183,0))}
/* الغلاف (oc-s) يتحرك مع الإصبع بعمق --qd، والشكل نفسه (oc-g) يطفو بهدوء */
%D #ist-bgopt .oc-s{width:var(--qw);height:var(--qw);
 translate:calc(var(--qmx,0) * var(--qd) * -1px) calc(var(--qmy,0) * var(--qd) * -1px + var(--qsp,0) * var(--qd) * -2.2px);
 transition:translate 1.4s cubic-bezier(.2,.7,.2,1)}
%D #ist-bgopt .oc-g{inset:0;border-radius:var(--qr,28%);rotate:var(--qrot,0deg);will-change:transform;
 background:linear-gradient(145deg,rgba(255,255,255,.13) 0%,rgba(255,255,255,.035) 38%,rgba(255,255,255,.015) 62%,rgba(255,255,255,.06) 100%),
  radial-gradient(120% 90% at 20% 0%,var(--qtint) 0%,rgba(0,0,0,0) 65%);
 box-shadow:inset 0 1px 0 rgba(255,255,255,.22),inset 0 -14px 30px -18px var(--qedge2),0 24px 60px -22px rgba(4,2,14,.9),0 0 46px -12px var(--qedge);
 animation:oc-fl var(--qt) ease-in-out var(--qdl) infinite alternate}
/* الحافة اللامعة: تدرج بنفسجي/تركوازي مقصوص على شكل إطار */
%D #ist-bgopt .oc-g::before{content:"";position:absolute;inset:0;border-radius:inherit;padding:1.4px;
 background:linear-gradient(150deg,rgba(255,255,255,.55),var(--qedge) 30%,rgba(255,255,255,.06) 55%,var(--qedge2) 85%,rgba(255,255,255,.35));
 -webkit-mask:linear-gradient(#000 0 0) content-box,linear-gradient(#000 0 0);-webkit-mask-composite:xor;
 mask:linear-gradient(#000 0 0) content-box exclude,linear-gradient(#000 0 0)}
/* لمعة ناعمة فوق، مثل انعكاس الضوء على الزجاج */
%D #ist-bgopt .oc-g::after{content:"";position:absolute;left:10%;top:5%;width:62%;height:34%;border-radius:50%;
 background:radial-gradient(closest-side,rgba(255,255,255,.14),rgba(255,255,255,0))}
%D #ist-bgopt .oc-s1{--qw:340px;--qd:26;right:-96px;top:9%;--qrot:16deg;--qr:30%;--qtint:rgba(124,92,240,.30);--qedge:rgba(140,108,255,.75);--qedge2:rgba(87,227,216,.5);--qt:19s;--qdl:-4s;--qfx:-14px;--qfy:22px;--qfr:5deg}
%D #ist-bgopt .oc-s2{--qw:250px;--qd:18;left:-92px;top:50%;--qr:50%;--qtint:rgba(87,227,216,.22);--qedge:rgba(87,227,216,.7);--qedge2:rgba(124,92,240,.55);--qt:23s;--qdl:-9s;--qfx:18px;--qfy:-20px;--qfr:0deg}
%D #ist-bgopt .oc-s3{--qw:150px;--qd:38;right:13%;bottom:9%;--qr:50%;--qt:17s;--qdl:-2s;--qfx:-12px;--qfy:-18px;--qfr:0deg}
%D #ist-bgopt .oc-s4{--qw:110px;--qd:44;left:20%;top:17%;--qrot:-14deg;--qr:28%;--qtint:rgba(170,150,255,.26);--qedge:rgba(170,150,255,.7);--qedge2:rgba(87,227,216,.45);--qt:15s;--qdl:-6s;--qfx:12px;--qfy:16px;--qfr:-8deg}
%D #ist-bgopt .oc-s5{--qw:64px;--qd:56;left:44%;bottom:22%;--qr:50%;--qtint:rgba(87,227,216,.25);--qedge:rgba(87,227,216,.75);--qedge2:rgba(140,108,255,.5);--qt:13s;--qdl:-3s;--qfx:-10px;--qfy:-14px;--qfr:0deg}
%D #ist-bgopt .oc-s6{--qw:84px;--qd:50;right:30%;top:40%;--qrot:24deg;--qr:26%;--qtint:rgba(124,92,240,.22);--qedge:rgba(150,120,255,.65);--qedge2:rgba(87,227,216,.4);--qt:21s;--qdl:-11s;--qfx:10px;--qfy:-16px;--qfr:10deg}
/* الحلقة: إطار سميك زجاجي بدل شكل معبّى */
%D #ist-bgopt .oc-s3 .oc-g{background:none;box-shadow:0 0 40px -10px rgba(87,227,216,.55),inset 0 0 30px -12px rgba(87,227,216,.5)}
%D #ist-bgopt .oc-s3 .oc-g::before{padding:15px;background:linear-gradient(140deg,rgba(255,255,255,.5),rgba(87,227,216,.55) 25%,rgba(87,227,216,.10) 50%,rgba(140,108,255,.5) 80%,rgba(255,255,255,.3))}
%D #ist-bgopt .oc-s3 .oc-g::after{left:4%;top:4%;width:92%;height:92%;background:none;border:1px solid rgba(255,255,255,.16);box-sizing:border-box;
 -webkit-mask:none;mask:none;inset:auto}
%D #ist-bgopt .oc-vig{inset:0;background:radial-gradient(140% 100% at 50% 45%,rgba(11,8,23,0) 55%,rgba(8,6,18,.55) 100%)}
@keyframes oc-fl{from{transform:translate3d(0,0,0) rotate(0)}to{transform:translate3d(var(--qfx),var(--qfy),0) rotate(var(--qfr))}}
@media (max-width:640px){
%D #ist-bgopt .oc-s1{--qw:230px;right:-90px;top:12%}
%D #ist-bgopt .oc-s2{--qw:190px;left:-104px;top:52%}
%D #ist-bgopt .oc-s3{--qw:112px;right:-30px;bottom:12%}
%D #ist-bgopt .oc-s3 .oc-g::before{padding:11px}
%D #ist-bgopt .oc-s4{--qw:74px;left:-14px;top:24%}
%D #ist-bgopt .oc-s5{--qw:46px;left:auto;right:16%;bottom:36%}
%D #ist-bgopt .oc-s6{--qw:58px;right:auto;left:62%;top:6%}
}
"""


@lru_cache(maxsize=8)
def css(option="a") -> str:
    """CSS الاقتراح (a أو b أو c)، كله داخل html[data-theme="dark"]."""
    o = _opt(option)
    body = {"a": _A, "b": _B, "c": _C}[o].replace("%D", D)
    if o == "b":
        body = (body.replace("LAT", _lattice(1.05)).replace("HALO", _lattice(4.2))
                .replace("JW", _svg(_JEWELS, "0 0 96 96")))
    return "<style>\n" + (_COMMON + body).strip() + "\n</style>"


# السكربت: يبني الطبقة مرة وحدة (ويعيد بناء أولادها لو تغيّر الاقتراح)، ويحدّث متغيرات الإصبع/الماوس على الطبقة بس.
# ملاحظة: st.html يشيل أي سكربت فيه علامة "أصغر من"، فما نستخدمها.
JS = """
(function () {
  var OPT = '__OPT__', SPEC = __SPEC__, d = document;
  var el = d.getElementById('ist-bgopt');
  if (!el) { el = d.createElement('div'); el.id = 'ist-bgopt'; el.setAttribute('aria-hidden', 'true'); d.body.insertBefore(el, d.body.firstChild); }
  if (el.getAttribute('data-opt') !== OPT) {
    while (el.firstChild) el.removeChild(el.firstChild);
    (function build(p, list) {
      list.forEach(function (n) { var e = d.createElement('i'); e.className = n[0]; p.appendChild(e); build(e, n.slice(1)); });
    })(el, SPEC);
    el.setAttribute('data-opt', OPT); el.className = 'opt-' + OPT;
  }
  if (window.__istbgopt) return; window.__istbgopt = 1;
  if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  var s = el.style, mx = 0, my = 0, gx = -999, gy = -999, sp = 0, lit = false, raf = 0, off = 0;
  function flush() {
    raf = 0;
    s.setProperty('--qmx', mx.toFixed(3)); s.setProperty('--qmy', my.toFixed(3));
    s.setProperty('--qgx', gx + 'px'); s.setProperty('--qgy', gy + 'px'); s.setProperty('--qsp', sp.toFixed(3));
    el.classList.toggle('lit', lit);
  }
  function q() { if (!raf) raf = requestAnimationFrame(flush); }
  function at(x, y) {
    var w = window.innerWidth || 1, h = window.innerHeight || 1;
    mx = Math.max(-1, Math.min(1, x / w * 2 - 1)); my = Math.max(-1, Math.min(1, y / h * 2 - 1));
    gx = Math.round(x); gy = Math.round(y); lit = true; q();
  }
  function rest(ms) { clearTimeout(off); off = setTimeout(function () { lit = false; mx = 0; my = 0; q(); }, ms); }
  function mv(e) { at(e.clientX, e.clientY); if (e.pointerType !== 'mouse') rest(1600); }
  window.addEventListener('pointermove', mv, { passive: true });
  window.addEventListener('pointerdown', mv, { passive: true });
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


@lru_cache(maxsize=8)
def _js(option) -> str:
    o = _opt(option)
    return JS.replace("__OPT__", o).replace("__SPEC__", json.dumps(DOM[o]))


def inject(option="a"):
    """يرسم CSS الاقتراح وسكربته. آمن لو انستدعى كل تشغيل: الطبقة تنبني مرة وحدة."""
    st.markdown(css(option), unsafe_allow_html=True)
    st.html(f'<script data-ist="bgopt">{_js(option)}</script>', unsafe_allow_javascript=True)
