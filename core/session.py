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
    return store.GUEST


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
    """ينقلك لصفحة ثانية."""
    st.session_state.update(state)
    st.session_state.page = page
    st.query_params["p"] = page
    st.rerun()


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
    st.query_params.clear()
    st.session_state.page = "items"
    st.session_state["_toast"] = "طلعت من حسابك"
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
