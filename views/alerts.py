"""التنبيهات: الرسائل الجديدة، والطلبات، والتأخير، والتقييم، وحاجات الجيران اللي تقدر تلبيها."""
import streamlit as st

from core import store, ui
from core.session import db, go, me


def page():
    ui.md('<h1 style="margin-top:8px!important">التنبيهات</h1>')
    ns = store.notes(db(), me())
    if not ns:
        ui.md(ui.empty("لا توجد لديك تنبيهات.", "كل شيء على ما يرام.", icon="notifications"))
    for k, (kind, text, (dest, arg)) in enumerate(ns):
        with st.container(key=f"al-{k}", horizontal=True, vertical_alignment="center"):
            if kind == "bad":
                ui.md(f'<style>.st-key-al-{k}{{background:var(--r1)!important}}</style>')
            ui.md(f'<p style="font-weight:700;color:{"var(--r9)" if kind == "bad" else "var(--ink)"}">{ui.esc(text)}</p>')
            st.space("stretch")
            if st.button("افتح", key=f"{'danger-' if kind == 'bad' else ''}alb-{k}"):
                if dest == "chat":
                    go("chats", thread=arg)
                elif dest == "mine":
                    go("mine", mine_tab=arg)
                else:
                    go("needs")
