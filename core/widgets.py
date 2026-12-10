"""أزرار التنقل والتبديل بشكل فخم ومتحرك (streamlit-antd-components):

- seg():   مفتاح تبديل بخلفية بنفسجية تنزلق للخيار المختار (sac.segmented).
- chips(): أنواع الأغراض كأزرار بأيقونة ولون كل نوع، تنسحب يمين ويسار في الجوال (sac.buttons).
- nav():   شريط الصفحات فوق، بأيقونات وخط يتحرك تحت الصفحة المفتوحة وعدد غير المقروء (sac.tabs).

كل وحدة منها تنرسم في iframe. الصفحة عربية من اليمين لليسار والمكوّن من اليسار لليمين، فنعكس ترتيب الخيارات
عشان أول خيار يطلع يمين (والأنواع نخليها من اليمين لليسار بـ SKIN تحت). المكوّن يرجّع رقم الخيار، ونحوّله للمفتاح هنا.

نرسم المكوّن بـ component_func مباشرة بدل sac.segmented() وأخواتها: هي تكتب الاختيار في session_state وترجّعه كل
مرة، واحنا نبي نعرف «وش انضغط الحين» بس، ونحدد نحن وش يعرض المكوّن (مثلاً بعد go("mine", mine_tab="l")).
"""
import json

import streamlit as st
from streamlit_antd_components.utils.component_func import CustomEncoder, component_func
from streamlit_antd_components.utils.data_class import BsIcon, ButtonsItem, SegmentedItem, TabsItem, Tag
from streamlit_antd_components.utils.parser import ParseItems

from core import ui

PURPLE = "#4f29b7"

# أيقونة لكل نوع (أسماء Bootstrap Icons، مدمجة في المكتبة فما تحتاج إنترنت)
CAT_ICON = {
    "all": "grid", "tools": "tools", "ladders": "ladder", "medical": "bandaid", "study": "backpack",
    "office": "printer", "books": "book", "electronics": "laptop", "kitchen": "cup-hot", "events": "balloon",
    "camping": "fire", "travel": "suitcase", "kids": "balloon-heart", "sports": "bicycle", "garden": "flower1",
    "cleaning": "bucket", "car": "car-front", "other": "box-seam",
}

# أيقونات الصفحات في الشريط العلوي
NAV_ICON = {
    "items": "grid", "needs": "megaphone", "mine": "arrow-left-right", "chats": "chat-dots",
    "mizan": "piggy-bank", "alerts": "bell", "me": "person-circle",
}


def _css(css):
    st.html(f"<style>{css}</style>")  # ستايل بس، فما ياخذ مكان في الصفحة


# ملاحظة: لا تكتب «<» داخل السكربت، st.html يشيل السكربت كله لو لقاها.
# المكوّنات تنرسم في iframe من نفس الموقع، فنقدر نلبسها من الصفحة: خلفية شفافة بدل الرمادي، نفس خط الموقع،
# وأزرار الأنواع في سطر واحد من اليمين تنسحب بالإصبع. لو ما اشتغل هذا لأي سبب، المكوّنات تشتغل عادي بشكلها الأصلي.
SKIN = """<span class="ist-skin"></span><style>[data-testid="stElementContainer"]:has(.ist-skin){display:none!important}</style><script>
(function () {
  if (window.__istSkin) return; window.__istSkin = 1;
  var CSS = "@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@400;700&display=swap');" +
    "html,body{background:transparent!important}" +
    "body,button,.ant-tabs,.ant-btn,.mantine-SegmentedControl-label{font-family:'IBM Plex Sans Arabic','IBM Plex Sans',system-ui,sans-serif!important}" +
    ".ant-tabs-tab-btn,.mantine-SegmentedControl-label{font-weight:700}" +
    "html.ist-chips{direction:rtl}" +
    "html.ist-chips body{overflow-x:auto;overflow-y:hidden;-webkit-overflow-scrolling:touch;scrollbar-width:none;overscroll-behavior-x:contain}" +
    "html.ist-chips body::-webkit-scrollbar{display:none}" +
    "html.ist-chips .ant-space{flex-wrap:nowrap!important;padding:3px 2px}" +
    "html.ist-chips .ant-space-item{flex:none}" +
    "html.ist-chips .ant-btn{transition:background-color .25s ease,color .25s ease,border-color .25s ease,transform .15s ease!important}" +
    "html.ist-chips .ant-btn:active{transform:scale(.95)}" +
    "@media (min-width:760px){html.ist-chips .ant-space{flex-wrap:wrap!important;row-gap:8px!important}html.ist-chips body{overflow-x:hidden}}";
  var FIT = "(function(){if(window.__istFit)return;window.__istFit=1;var h=0;function f(){var n=document.body.scrollHeight;" +
    "if(n&&n!==h){h=n;parent.postMessage({isStreamlitMessage:true,type:'streamlit:setFrameHeight',height:n},'*');}}" +
    "new ResizeObserver(f).observe(document.body);f();" +
    "function r(){window.dispatchEvent(new Event('resize'));}setTimeout(r,60);if(document.fonts)document.fonts.ready.then(r);" +
    "if(document.documentElement.classList.contains('ist-chips')){var last=null,first=1;" +
    "function c(){var b=document.querySelector('.ant-btn-primary');if(!b||b===last)return;last=b;var r=b.getBoundingClientRect();" +
    "if(8>r.left||r.right>innerWidth-8)window.scrollBy({left:r.left+r.width/2-innerWidth/2,behavior:first?'auto':'smooth'});first=0;}" +
    "new MutationObserver(c).observe(document.body,{subtree:true,attributes:true,attributeFilter:['class'],childList:true});c();}})();";
  function skin(f) {
    try {
      var d = f.contentDocument;
      if (!d || !d.head || !d.body || d.getElementById('ist-skin')) return;
      if (f.closest('[class*="st-key-wbox-chips-"]')) d.documentElement.classList.add('ist-chips');
      var s = d.createElement('style'); s.id = 'ist-skin'; s.textContent = CSS; d.head.appendChild(s);
      var j = d.createElement('script'); j.textContent = FIT; d.body.appendChild(j);
    } catch (e) {}
  }
  function scan() {
    document.querySelectorAll('iframe[src*="streamlit_antd_components"]').forEach(function (f) {
      if (!f.__ist) { f.__ist = 1; f.addEventListener('load', function () { skin(f); }); }
      skin(f);
    });
  }
  var t = 0;
  new MutationObserver(function () { if (!t) t = requestAnimationFrame(function () { t = 0; scan(); }); })
    .observe(document.body, {childList: true, subtree: true});
  scan();
})();
</script>"""


def _skin():
    st.html(SKIN, unsafe_allow_javascript=True)


def _text_w(label, px):
    """عرض تقريبي للنص بالبكسل (الحروف العربية تقريباً نص حجم الخط)."""
    return len(label) * px * 0.56


# ---------- الحالة ----------
# لكل مكوّن نحفظ: ver (رقم نسخته)، keys (المفاتيح بنفس ترتيب الرسم)، seen (آخر قيمة جاتنا من المتصفح)،
# I (رقم الخيار اللي نرسله له). المكوّن يتبع I: أول ما ينرسم يبدأ عليه، وإذا تغيّر ينقل له.
# نرسله دايم الاختيار الحالي، فلو Streamlit أعاد رسم المكوّن من الصفر يطلع على الاختيار الصح.
def _reg():
    return st.session_state.setdefault("_wgt", {})


def _num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _state(base, keys, current):
    """يرجّع (ckey, index, clicked). clicked = المفتاح اللي ضغطه المستخدم من آخر مرة، أو None."""
    reg = _reg()
    b = reg.get(base)
    want = keys.index(current) if current in keys else None
    clicked = None
    alive = b is not None and f"{base}-{b['ver']}" in st.session_state
    if alive:
        v = _num(st.session_state.get(f"{base}-{b['ver']}"))
        if v is not None and v != b["seen"]:  # المستخدم ضغط خيار
            b["seen"] = v
            if 0 <= v < len(b["keys"]) and b["keys"][v] in keys:
                clicked = b["keys"][v]
                want = keys.index(clicked)  # اللي يناديها بيعتمد الاختيار الجديد
        if want is not None:
            if b["I"] != want:
                b["I"] = b["seen"] = want
            elif b["seen"] != want:  # نادر: يعرض غير اللي نبيه وما تغيّر شي نرسله، فنرسمه من جديد
                alive = False
    if not alive:
        ver = (b["ver"] + 1) if b else 0
        b = reg[base] = {"ver": ver, "I": want, "seen": want}
    b["keys"] = keys
    return f"{base}-{b['ver']}", b["I"], clicked


def _draw(kind, ckey, items_kw, kv, index, **kw):
    # stValue ثابت (None): نتحكم بالاختيار من index بس
    kw.update(items=items_kw, kv=kv, index=index, stValue=None, return_index=True)
    return component_func(id=kind, kw=json.loads(json.dumps(kw, cls=CustomEncoder)), default=index, key=ckey)


# ---------- حفظ الاختيار في الرابط ----------
def _url(key, keys, current):
    """الاختيار ينحفظ في الرابط (?cat=tools)، فلو حدّث الصفحة يرجع نفس الفلتر.
    يرجع القيمة من الرابط مرة وحدة بس: أول ما ينرسم المكوّن في الصفحة اللي انفتح عليها الموقع."""
    done = st.session_state.setdefault("_wg_url", set())
    q = st.query_params.get(key)
    if key not in done:
        done.add(key)
        boot = st.session_state.get("_boot_page")
        if boot and boot == st.session_state.get("page") and q in keys and q != current:
            return q
    default = keys[0] if keys else None
    if current == default or current not in keys:
        if q is not None and current == default:
            del st.query_params[key]
    elif q != current:
        st.query_params[key] = current
    return None


# ---------- مفتاح التبديل ----------
def seg(options, current, key):
    """مفتاح تبديل بخلفية بنفسجية تنزلق. يرجّع المفتاح اللي انضغط (لو غير الحالي)، أو None."""
    keys = [v for v, _ in options]
    restored = _url(key, keys, current)
    shown_current = restored or current
    rkeys = keys[::-1]
    ckey, index, clicked = _state(f"wseg-{key}", rkeys, shown_current)
    items, kv = ParseItems([SegmentedItem(label=lab) for _, lab in options][::-1]).single(key_field="value")
    w = int(sum(_text_w(lab, 16) + 36 for _, lab in options) + 12)
    _skin()
    _css(f".st-key-wbox-seg-{key}{{width:{w}px!important;max-width:100%;flex:none!important}}"
         f"@media(max-width:640px){{.st-key-wbox-seg-{key}{{width:100%!important}}}}"
         f".st-key-wbox-seg-{key} iframe{{display:block}}")
    with st.container(key=f"wbox-seg-{key}"):
        _draw("segmented", ckey, items, kv, index, label=None, description=None, align="center",
              direction="horizontal", size="md", radius="xl", color=PURPLE, bg_color="#ffffff", divider=False,
              use_container_width=True, disabled=False, readonly=False)
    if restored:
        return restored
    return clicked if clicked and clicked != current else None


# ---------- الأنواع ----------
def chips(options, current, key):
    """أزرار الأنواع: أيقونة ولون كل نوع، والمختار يتعبّى بلونه. سطر واحد ينسحب يمين ويسار في الجوال."""
    keys = [v for v, _ in options]
    restored = _url(key, keys, current)
    shown_current = restored or current
    # هنا ما نعكس الترتيب: SKIN يخلي الإطار من اليمين لليسار، عشان السحب يبدأ من أول نوع
    ckey, index, clicked = _state(f"wchips-{key}", keys, shown_current)
    its = []
    for val, lab in options:
        fg = PURPLE if val == "all" else ui.cat_tone(val)[1]
        its.append(ButtonsItem(label=lab, icon=BsIcon(CAT_ICON.get(val, "box-seam")), color=fg))
    items, kv = ParseItems(its).single(key_field="value")
    _skin()
    _css(f".st-key-wbox-chips-{key} iframe{{display:block}}")
    with st.container(key=f"wbox-chips-{key}"):
        _draw("buttons", ckey, items, kv, index, label=None, description=None, size=15, radius="xl",
              variant="outline", color=PURPLE, align="start", direction="horizontal", gap="sm", use_container_width=False)
    if restored:
        return restored
    return clicked if clicked and clicked != current else None


# ---------- الشريط العلوي ----------
NAV_CSS = """
.stApp .st-key-navbar [data-testid="stElementContainer"]{width:100%!important;flex:1 1 auto!important}
.stApp .st-key-navbar iframe{display:block}
"""


def nav(tabs, current, badges=None):
    """الشريط العلوي. tabs = [(key, label)]، badges = {key: عدد}. يرجّع الصفحة اللي انضغطت، أو None."""
    badges = badges or {}
    keys = [k for k, _ in tabs]
    rkeys = keys[::-1]
    ckey, index, clicked = _state("wnav", rkeys, current)
    its = []
    for k, lab in tabs[::-1]:
        n = badges.get(k) or 0
        tag = Tag(label=str(n) if n < 100 else "99+", color="#b3261e", bordered=False, radius="xl", size=12) if n else None
        its.append(TabsItem(label=lab, icon=NAV_ICON.get(k), tag=tag))
    items, kv = ParseItems(its).single()
    _skin()
    _css(NAV_CSS)
    # align="end" يخرب حساب السحب في rc-tabs لما ما تكفي الشاشة، فنخليها تتمدد على العرض كله بدال
    _draw("tabs", ckey, items, kv, index, align="start", position="top", size=16, variant="default",
          color=PURPLE, height=None, use_container_width=True)
    return clicked if clicked and clicked != current else None
