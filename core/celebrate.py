"""احتفالات قصيرة: نثرة مربعات بنفسجية وفيروزية (CSS بس) مع رسالة، لما تخلص شي يستاهل.

الاستخدام بعد ما ينحفظ الشي (قبل st.rerun):
    celebrate.celebrate("request", "وصل طلبك")
وفي الصفحة اللي بعدها (أو في app.py) نادِ celebrate.flush() مرة وحدة، فيطلع الاحتفال مرة وحدة بس:
ينشال من الجلسة أول ما يطلع، فما يرجع مع أي إعادة تحميل.
"""
import math
import random

import streamlit as st

from core import rewards

QUEUE = "_celebrate"      # الاحتفالات اللي تنتظر تطلع
DONE = "_celebrate_done"  # مفاتيح الأفعال اللي احتفلنا فيها (عشان ما نحتفل بنفس الفعل مرتين)
SEEN = "_badges_seen"     # الأوسمة اللي شافتها الجلسة: {"uid": ..., "keys": [...]}

# لكل نوع: رسالة افتراضية، وأيقونة الرسالة، وكم قطعة تنثر
KINDS = {
    "request": ("وصل طلبك", ":material/send:", 22),
    "add": ("أصبح غرضك متاحاً للحي", ":material/volunteer_activism:", 26),
    "return": ("رجع الغرض سليماً", ":material/handshake:", 30),
    "badge": ("وسام جديد", ":material/workspace_premium:", 34),
}
COLORS = ("#4f29b7", "#6b47d6", "#57e3d8", "#9fe6dc", "#d9d0f5", "#2a1361")

CSS = """<style>
[data-testid="stElementContainer"]:has(.ist-cf){position:fixed!important;inset:0;width:auto!important;height:0;margin:0!important;z-index:1000000;pointer-events:none}
.ist-cf{position:fixed;left:50%;top:42%;width:0;height:0;pointer-events:none;z-index:1000000}
.ist-cf i{position:absolute;left:0;top:0;width:var(--w);height:var(--h);border-radius:var(--br);background:var(--c);opacity:0;
  animation:ist-cf-fly var(--t) var(--ease,cubic-bezier(.2,.8,.2,1)) var(--dl) forwards;will-change:transform,opacity}
.ist-cf b{position:absolute;left:-36px;top:-36px;width:72px;height:72px;border-radius:18px;border:3px solid #57e3d8;opacity:0;
  animation:ist-cf-ring .65s var(--ease,cubic-bezier(.2,.8,.2,1)) forwards}
.ist-cf b+b{border-color:#6b47d6;animation-delay:.12s}
@keyframes ist-cf-fly{
  0%{opacity:1;transform:translate(0,0) rotate(0) scale(.3)}
  12%{opacity:1}
  45%{transform:translate(var(--x),var(--y)) rotate(var(--r)) scale(1)}
  100%{opacity:0;transform:translate(calc(var(--x) * 1.2),calc(var(--y) + var(--fall))) rotate(calc(var(--r) * 2)) scale(.8)}}
@keyframes ist-cf-ring{0%{opacity:.9;transform:scale(.2) rotate(0)}100%{opacity:0;transform:scale(2.6) rotate(45deg)}}
@media (prefers-reduced-motion:reduce){.ist-cf{display:none}}
</style>"""


def celebrate(kind: str, msg: str | None = None, once: str | None = None):
    """يجهّز احتفال يطلع في التحميل الجاي (أو في نفس التحميل إذا ناديت flush بعده).
    once: مفتاح للفعل (مثل رقم الطلب)، إذا احتفلنا فيه قبل ما نحتفل مرة ثانية."""
    if once:
        done = st.session_state.setdefault(DONE, [])
        if once in done:
            return
        done.append(once)
    st.session_state.setdefault(QUEUE, []).append({"kind": kind if kind in KINDS else "request", "msg": msg})


def _burst(n: int) -> str:
    rnd = random.Random()
    pieces = []
    for k in range(n):
        ang = (k / n) * 360 + rnd.uniform(-12, 12)  # موزعة حول المركز
        dist = rnd.uniform(90, 190)
        x = math.cos(math.radians(ang)) * dist
        y = math.sin(math.radians(ang)) * dist * 0.8 - 40  # تميل لفوق شوي
        w = rnd.choice((7, 8, 10, 12))
        h = w if rnd.random() < .6 else max(4, w // 2)
        br = "50%" if rnd.random() < .25 else "2px"
        pieces.append(f'<i style="--x:{x:.0f}px;--y:{y:.0f}px;--r:{rnd.randint(-220, 220)}deg;--fall:{rnd.randint(60, 140)}px;'
                      f'--w:{w}px;--h:{h}px;--br:{br};--c:{rnd.choice(COLORS)};--t:{rnd.uniform(1.1, 1.6):.2f}s;--dl:{rnd.uniform(0, .12):.2f}s"></i>')
    return f'<div class="ist-cf" aria-hidden="true"><b></b><b></b>{"".join(pieces)}</div>'


def flush():
    """يطلع الاحتفالات اللي تنتظر (نثرة وحدة ورسالة لكل واحد)، ويشيلها من الجلسة. نادها برّا أي صندوق في الصفحة."""
    q = st.session_state.pop(QUEUE, None)
    if not q:
        return
    n = 0
    for c in q:
        text, icon, pieces = KINDS[c["kind"]]
        st.toast(c["msg"] or text, icon=icon)
        n = max(n, pieces)
    st.markdown(CSS + _burst(n), unsafe_allow_html=True)


# ---------- الأوسمة الجديدة ----------
def new_badges(d, u) -> list:
    """الأوسمة اللي حققها المستخدم من آخر مرة شافتها الجلسة. أول مرة في الجلسة (أو حساب ثاني) ما يرجّع شي، بس يسجّل اللي عنده."""
    if not u or u.get("guest") or not u.get("id"):
        return []
    earned = [b for b in rewards.badge_list(rewards.stats(d, u["id"])) if b["earned"] and b["need"] is not None]
    seen = st.session_state.get(SEEN)
    if not seen or seen.get("uid") != u["id"]:
        st.session_state[SEEN] = {"uid": u["id"], "keys": [b["key"] for b in earned]}
        return []
    fresh = [b for b in earned if b["key"] not in seen["keys"]]
    seen["keys"] += [b["key"] for b in fresh]  # الوسام يحتفل فيه مرة وحدة بالجلسة حتى لو راح ورجع
    return fresh


def show_new_badges(d, u):
    """يحتفل بأي وسام جديد: نثرة ورسالة «وسام جديد: ...». نادها بعد الدخول في كل تحميل، برّا أي صندوق."""
    for b in new_badges(d, u):
        celebrate("badge", f"وسام جديد: {b['name']}")
    flush()
