"""حالة الجلسة: مين داخل (أو ضيف)، وقاعدة البيانات، والتنقل بين الصفحات."""
import streamlit as st

from core import store


def db() -> dict:
    return st.session_state.db


def me() -> dict:
    """المستخدم الحالي، أو «ضيف» إذا ما سجّل دخول."""
    uid = st.session_state.get("uid")
    if uid and any(u["id"] == uid for u in db()["users"]):
        return store.user(db(), uid)
    g = dict(store.GUEST)
    if st.session_state.get("g_loc"):
        g.update(hood=st.session_state.get("g_hood") or "", loc=st.session_state["g_loc"])
    return g


def set_guest_area(hood, loc):
    """الضيف يختار حيّه (أو نقطة على الخريطة) قبل ما يدخل. ينحفظ في الرابط عشان يبقى لو حدّث الصفحة."""
    if loc:
        st.session_state.g_hood, st.session_state.g_loc = hood, (round(loc[0], 5), round(loc[1], 5))
    else:
        for k in ("g_hood", "g_loc"):
            st.session_state.pop(k, None)
    # الرابط (h و at) ينكتب في آخر الدورة من sync_url()


def restore_guest_area():
    if "g_loc" in st.session_state or not st.query_params.get("at"):
        return
    try:
        lat, lon = (float(x) for x in st.query_params["at"].split(","))
    except ValueError:
        return
    if 24.0 < lat < 25.0 and 39.2 < lon < 40.1:  # داخل حدود المدينة المنورة تقريباً
        st.session_state.g_hood, st.session_state.g_loc = st.query_params.get("h", ""), (lat, lon)


def is_guest() -> bool:
    return bool(me().get("guest"))


def commit(msg: str | None = None, rerun: bool = True):
    """يحفظ التغييرات في الملف ويعرض رسالة قصيرة بعد إعادة التحميل."""
    store.save(db())
    if msg:
        st.session_state["_toast"] = msg
    if rerun:
        st.rerun()


def go(page: str, **state):
    """ينقلك لصفحة ثانية. الرابط يتحدث في آخر الدورة (sync_url)، فيصير له مكان في تاريخ المتصفح وزر الرجوع يرجّعك."""
    st.session_state.update(state)
    st.session_state.page = page
    st.rerun()


# ---------- الرابط وزر الرجوع في المتصفح ----------
# الصفحة وفلاترها تنحفظ في الرابط (?p=item&item=...). Streamlit 1.68 نفسه يضيف كل رابط جديد لتاريخ المتصفح،
# ولما تضغط رجوع (أو تسحب للخلف في الآيفون) يعيد تشغيل الصفحة بالرابط القديم ويعلّم الدورة إنها رجوع (is_history_nav).
# فهنا: from_url() يقرا الرابط ويرجّع الصفحة، وsync_url() يكتب الرابط مرة وحدة بس في آخر كل دورة.
PAGES = ("items", "item", "add", "needs", "mine", "chats", "mizan", "alerts", "me", "auth", "admin")
# فلتر في الرابط: (مفتاحه في session_state، القيمة الافتراضية، القيم المسموحة)
FILTERS = {
    "cat": ("cat", "all", None),  # None: أي نوع من store.CATS
    "view": ("view", "grid", ("grid", "board")),
    "mine": ("mine_tab", "b", ("b", "l")),
    "period": ("period", "all", ("all", "30")),
    "auth": ("auth_tab", "login", ("login", "signup")),
}
PAGE_FILTERS = {"items": ("cat", "view"), "mine": ("mine",), "mizan": ("period",), "auth": ("auth",)}
PAGE_ID = {"item": ("item", "item"), "chats": ("t", "thread")}  # الصفحة: (اسمه في الرابط، مفتاحه في session_state)
URL_KEYS = {"p", "item", "t", "h", "at", "s", *FILTERS}  # أي مفتاح ثاني في الرابط (لميزة ثانية) نخليه مثل ما هو


def _ok_filter(param, v):
    allowed = FILTERS[param][2]
    return v in (allowed if allowed is not None else ("all", *store.CATS))


def is_history_nav() -> bool:
    """True إذا هالدورة جات من زر الرجوع أو التقدم في المتصفح (أو السحب للخلف في الآيفون)."""
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        return bool(getattr(get_script_run_ctx(), "is_history_navigation", False))
    except Exception:
        return False


def from_url():
    """يرجّع الصفحة ورقم الغرض والمحادثة والفلاتر من الرابط: أول ما ينفتح الموقع، ومع كل رجوع أو تقدم."""
    q = st.query_params
    page = q.get("p") or "items"
    page = page if page in PAGES else "items"
    st.session_state.page = page
    if page in PAGE_ID:
        param, key = PAGE_ID[page]
        if q.get(param):
            st.session_state[key] = q[param]
        else:
            st.session_state.pop(key, None)
    for param in PAGE_FILTERS.get(page, ()):
        key, default, _ = FILTERS[param]
        v = q.get(param)
        st.session_state[key] = v if v is not None and _ok_filter(param, v) else default


def url_now() -> dict:
    """الرابط اللي يوصف الصفحة الحالية بالضبط."""
    ss = st.session_state
    page = ss.get("page", "items")
    want = {"p": page}
    if page in PAGE_ID:
        param, key = PAGE_ID[page]
        if ss.get(key):
            want[param] = str(ss[key])
    for param in PAGE_FILTERS.get(page, ()):
        key, default, _ = FILTERS[param]
        v = ss.get(key, default)
        if v is not None and v != default:
            want[param] = str(v)
    if is_guest() and ss.get("g_loc"):  # الضيف: حيّه في الرابط عشان يبقى لو حدّث الصفحة
        if ss.get("g_hood"):
            want["h"] = ss["g_hood"]
        want["at"] = f"{ss.g_loc[0]},{ss.g_loc[1]}"
    return want


def sync_url():
    """يكتب الرابط مرة وحدة في آخر الدورة (رسالة وحدة للمتصفح = خطوة وحدة في التاريخ)، وبس لو تغيّر."""
    cur = st.query_params.to_dict()
    want = {k: v for k, v in cur.items() if k not in URL_KEYS}
    want.update(url_now())
    if want != cur:
        st.query_params.from_dict(want)


# المتصفح: Streamlit يسوي pushState لكل تغيير في الرابط. هنا نخليه replaceState لو الصفحة نفسها ما تغيّرت
# (فلتر، تبويب داخل الصفحة، حي الضيف)، فزر الرجوع يرجّعك للصفحة اللي قبل، مو للفلتر اللي قبل.
# ملاحظة: st.html يشيل السكربت لو فيه علامة أصغر من، فما نستخدمها هنا.
HISTORY_JS = """
(function () {
  if (window.__istHist) return; window.__istHist = 1;
  var H = window.history, push = H.pushState, rep = H.replaceState;
  function key(u) {
    var q = new URL(u, location.href).searchParams, p = q.get('p') || 'items';
    return p + '|' + (p === 'item' ? (q.get('item') || '') : '') + '|' + (p === 'chats' ? (q.get('t') || '') : '');
  }
  function box() {  /* العنصر اللي يتمرر في Streamlit (أو الصفحة نفسها) */
    var c = document.querySelector('[data-testid="stMain"]');
    while (c && c !== document.body) {
      var o = getComputedStyle(c).overflowY;
      if ((o === 'auto' || o === 'scroll') && c.scrollHeight > c.clientHeight + 5) return c;
      c = c.parentElement;
    }
    return null;
  }
  function getY() { var c = box(); return c ? c.scrollTop : window.scrollY; }
  function setY(y) { var c = box(); if (c) c.scrollTop = y; else window.scrollTo(0, y); }
  /* مكانك في الصفحة لحظة الضغطة: وقت ما يوصل الرابط الجديد تكون الصفحة الجديدة انرسمت ومكان التمرير تغيّر */
  var tapY = null;
  ['pointerdown', 'touchstart', 'keydown'].forEach(function (k) {
    window.addEventListener(k, function () { tapY = getY(); }, { capture: true, passive: true });
  });
  H.pushState = function (s, t, u) {
    try { if (u != null && key(u) === key(location.href)) return rep.call(H, s, t, u); } catch (e) {}
    var y = tapY === null ? getY() : tapY;
    tapY = null;
    try { rep.call(H, Object.assign({}, H.state || {}, { istY: y }), ''); } catch (e) {}  /* نحفظ مكانك في الصفحة القديمة */
    var r = push.call(H, s, t, u);
    setY(0);
    return r;
  };
  if ('scrollRestoration' in H) H.scrollRestoration = 'manual';
  /* رجوع/تقدم: Streamlit يعيد رسم الصفحة من الرابط، وإحنا نرجّعك لنفس المكان اللي كنت فيه لما تنرسم */
  var tm = 0;
  function stop() { clearInterval(tm); tm = 0; }
  ['wheel', 'touchstart', 'keydown'].forEach(function (k) { window.addEventListener(k, stop, { capture: true, passive: true }); });
  window.addEventListener('popstate', function (e) {
    var y = (e.state && e.state.istY) || 0, p = new URL(location.href).searchParams.get('p') || 'items';
    var tries = 0, ok = 0, ran = 0;
    stop();
    /* نستنى Streamlit يخلص رسم الصفحة (المحتوى ينرسم على دفعات)، بعدين نرجّعك لمكانك ونثبّته شوي. نوقف لو بدأت تمرر بنفسك */
    tm = setInterval(function () {
      tries++;
      var app = document.querySelector('[data-testid="stApp"]');
      var running = app && app.getAttribute('data-test-script-state') === 'running';
      if (running) { ran = 1; ok = 0; }
      var pg = document.querySelector('.st-key-page-' + p), c = box();
      if (pg && !running && (ran || tries > 6)) {
        var room = c ? c.scrollHeight - c.clientHeight : document.documentElement.scrollHeight - window.innerHeight;
        var want = Math.min(y, Math.max(0, room));
        if (Math.abs(getY() - want) > 2) { setY(want); ok = 0; } else ok++;
      }
      if (ok > 5 || tries > 60) stop();
    }, 100);
  });
})();
"""


def history_script():
    """يركّب سكربت التاريخ مرة وحدة (السكربت نفسه يتأكد إنه ما يتكرر)."""
    with st.container(key="histjs"):
        st.html(f"<script>{HISTORY_JS}</script>", unsafe_allow_javascript=True)


COOKIE = "istiara_s"


def login(uid: str):
    """يفتح جلسة للحساب ويحفظ رمزها في كوكي بالمتصفح (مو في الرابط، عشان لو أرسلت الرابط لأحد ما يدخل حسابك)."""
    old = st.context.cookies.get(COOKIE)
    if old:
        store.end_session(db(), old)
    token = store.new_session(db(), uid)
    st.session_state.uid = uid
    st.session_state["_cookie"] = token
    store.save(db())


def logout():
    store.end_session(db(), st.context.cookies.get(COOKIE))
    store.save(db())
    st.session_state.pop("uid", None)
    st.session_state["_cookie"] = ""
    for k in ("item", "thread"):
        st.session_state.pop(k, None)
    st.session_state.page = "items"
    st.session_state["_toast"] = "سجّلت الخروج من حسابك"
    st.rerun()


def cookie_script():
    """يكتب أو يمسح كوكي الجلسة. يشتغل في الدورة اللي بعد الدخول أو الخروج."""
    token = st.session_state.pop("_cookie", None)
    if token is None:
        return
    import streamlit.components.v1 as components
    age = store.SESSION_DAYS * 86400 if token else 0
    with st.container(key="cookiejar"):
        components.html(f"<script>window.parent.document.cookie = '{COOKIE}={token}; path=/; max-age={age}; SameSite=Lax; Secure';</script>",
                        height=0)
