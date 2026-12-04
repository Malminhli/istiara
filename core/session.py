"""حالة الجلسة: مين داخل، وقاعدة البيانات، والتنقل بين الصفحات."""
import streamlit as st

from core import store


def db() -> dict:
    return st.session_state.db


def me() -> dict:
    return store.user(db(), st.session_state.get("uid"))


def commit(msg: str | None = None, rerun: bool = True):
    """يحفظ التغييرات في الملف ويعرض رسالة قصيرة بعد إعادة التحميل."""
    store.save(db())
    if msg:
        st.session_state["_toast"] = msg
    if rerun:
        st.rerun()


def go(page: str, **state):
    """ينقلك لصفحة ثانية، مثل الروابط في نسخة HTML."""
    st.session_state.update(state)
    st.session_state.page = page
    st.query_params["p"] = page
    st.rerun()


def login(uid: str):
    st.session_state.uid = uid
    st.query_params["u"] = uid
