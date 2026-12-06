"""إضافة غرض: الاسم، والنوع، والقيمة، ومين يشوفه، ومبلغ الضمان، والصورة."""
import streamlit as st

from core import store, ui
from core.session import db, go, me


def page():
    d, u = db(), me()
    if st.button("→ رجوع للأغراض", key="back-add", type="tertiary"):
        go("items")
    left, right = st.columns(2, gap="large")
    with left, st.container(key="box-add"):
        ui.md("<h1>أضف غرض تسلّفه</h1>")
        name = st.text_input("اسم الغرض", max_chars=60, placeholder="مثلاً: مكينة قص عشب")
        cat = st.selectbox("النوع", list(store.CATS), format_func=lambda k: store.CATS[k]["n"])
        desc = st.text_area("وصف قصير", max_chars=200, placeholder="وش معه؟ وش حالته؟ أي تنبيه للاستخدام؟")
        a, b = st.columns(2)
        value = a.number_input("القيمة التقريبية (ريال)", min_value=0, step=10, value=0)
        max_days = b.number_input("أقصى مدة (أيام)", min_value=1, max_value=30, value=3)
        keys = list(store.AUD)
        aud = st.radio("مين يشوف الغرض؟", keys, format_func=lambda k: store.AUD[k], horizontal=True,
                       index=1 if u["g"] == "f" and u.get("womenOnly") else 0, help=ui.TERMS["aud"][1])
        coll = st.checkbox("يحتاج مبلغ ضمان (للأغراض الغالية بس)", help=ui.TERMS["rahn"][1])
        dep = 0
        if coll:
            dep = st.number_input("مبلغ الضمان (ريال)", min_value=10, step=10, value=store.deposit(int(value)) if value else 100,
                                  help="يدفعه المستعير وقت الاستلام، ويرجع له كامل لما يرجّع الغرض سليم.")
        clean = st.checkbox("نظّفته وجاهز للاستخدام")
        err = st.empty()
        if st.button("اعرض الغرض للحي", type="primary"):
            if not name.strip():
                err.markdown('<p class="err">اكتب اسم الغرض.</p>', unsafe_allow_html=True)
            elif value <= 0:
                err.markdown('<p class="err">اكتب القيمة التقريبية بالريال.</p>', unsafe_allow_html=True)
            else:
                photo = st.session_state.get("add-photo")
                iid = store.new_id("i")
                d["items"].append({"id": iid, "owner": u["id"], "name": name.strip(), "cat": cat, "desc": desc.strip() or "بدون وصف.",
                                   "value": int(value), "coll": coll, "dep": int(dep), "maxDays": int(max_days), "aud": aud,
                                   "photo": photo, "cleanedOn": store.today().isoformat() if clean else None})
                store.save(d)
                st.session_state.pop("add-photo", None)
                st.session_state["_toast"] = "صار غرضك متاح للحي"
                go("item", item=iid)
    with right:
        with st.container(key="box-photo"):
            ui.md("<b>صورة الغرض</b>")
            if st.toggle("صورة تجريبية", key="add-demo"):
                st.session_state["add-photo"] = f"ph:{cat}:{(name.strip() or 'صورة الغرض')[:18].replace(':', ' ')}:out"
            else:
                f = st.file_uploader("ارفع صورة", type=["jpg", "jpeg", "png", "webp"], key="add-file")
                if f is not None and st.session_state.get("add-file-id") != f.file_id:
                    st.session_state["add-photo"] = ui.save_upload(f)
                    st.session_state["add-file-id"] = f.file_id
                elif f is None:
                    st.session_state.pop("add-photo", None)
            if st.session_state.get("add-photo"):
                ui.md(f'<div class="bigpic"><img src="{ui.img_src(st.session_state["add-photo"])}" alt=""></div>')
        ui.md('<div class="callout"><b>ليش الصورة مهمة؟</b><p>الصورة تخلي جيرانك يعرفون الغرض قبل ما يطلبونه، وتصير أول صفحة في سيرته.</p></div>'
              f'<div class="callout" style="margin-top:14px"><b>متى أطلب مبلغ ضمان؟</b><p>{ui.TERMS["rahn"][1]} اطلبه للأغراض الغالية اللي يضرك لو ضاعت، '
              'مثل الكرسي المتحرك أو الطابعة. الأغراض البسيطة ما تحتاج ضمان.</p></div>')
