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


def login(uid: str):
    """يفتح جلسة للحساب، ويحفظ رمزها في الرابط عشان ما تطلع لو حدّثت الصفحة."""
    old = st.query_params.get("s")
    if old:
        store.end_session(db(), old)
    token = store.new_session(db(), uid)
    st.session_state.uid = uid
    st.query_params["s"] = token
    store.save(db())


def logout():
    store.end_session(db(), st.query_params.get("s"))
    store.save(db())
    for k in ("uid", "page"):
        st.session_state.pop(k, None)
    st.query_params.clear()
    st.session_state.page = "items"
    st.session_state["_toast"] = "طلعت من حسابك"
    st.rerun()
