"""«مقترح لك»: أغراض قريبة منك من التصنيفات اللي تهمك. الاهتمامات خاصة فيك، وتقدر تمسحها بضغطة."""
import streamlit as st

from core import rewards, store, ui
from core.session import commit
from views.common import item_card

PRIVACY = "نقترح لك من طلباتك والتصنيفات اللي تصفحتها. هالبيانات تشوفها أنت بس، وما نشاركها مع أحد."
# صف أفقي يتمرر بالعرض، والبطاقة بعرض ثابت
CSS = ('<style>.st-key-fy-row{flex-wrap:nowrap!important;overflow-x:auto;padding:4px 2px 10px;scroll-snap-type:x mandatory}'
       '.st-key-fy-row>div{flex:1 0 190px!important;max-width:260px;min-width:190px;scroll-snap-align:start}'
       '.st-key-fy-row [class*="st-key-card-"] .cb h3{font-size:16px!important}</style>')


def render(d, u, k=6):
    """يرسم «مقترح لك» للمستخدم. ما يطلع شي للضيف أو اللي موقّف الاقتراحات."""
    if not u or u.get("guest") or u.get("noRecs"):
        return
    recs = rewards.recommend(d, u, k)
    has_ints = bool(u.get("interests"))
    if not recs:
        if not rewards.interest_scores(d, u["id"]):
            ui.md('<p class="hint">افتح أغراض تهمك، ونقترح لك أغراض قريبة منها هنا. اقتراحاتك تشوفها أنت بس.</p>')
        return
    with st.container(key="box-foryou"):
        with st.container(horizontal=True, vertical_alignment="center"):
            ui.md(f'<div><h2>مقترح لك</h2><p class="hint" style="margin-top:4px">{PRIVACY}</p></div>')
            st.space("stretch")
            if has_ints and st.button("امسح اهتماماتي", key="fy-clear", type="tertiary"):
                rewards.clear_interests(d, u["id"])
                commit("انمسحت اهتماماتك")
        ui.md(CSS)
        with st.container(key="fy-row", horizontal=True, gap="medium"):
            for it in recs:
                with st.container():
                    item_card(it, prefix="fy")
        why = sorted(rewards.interest_scores(d, u["id"]).items(), key=lambda kv: -kv[1])[:3]
        ui.md('<p class="hint">لأنك مهتم بـ: ' + "، ".join(store.CATS[c]["n"] for c, _ in why) + '.</p>')
