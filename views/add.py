"""إضافة غرض: الاسم، والنوع، وقيمة الضمان، ومين يشوفه، والصورة."""
import streamlit as st

from core import celebrate, store, ui
from core.session import db, go, me


def page():
    d, u = db(), me()
    celebrate.flush()
    if st.button("العودة إلى الأغراض", key="back-add", type="tertiary", icon=":material/arrow_forward:"):
        go("items")
    left, right = st.columns(2, gap="large")
    with left, st.container(key="box-add"):
        ui.md("<h1>أضف غرضاً تعيره لجيرانك</h1>")
        name = st.text_input("اسم الغرض", max_chars=60, placeholder="مثلاً: آلة قص العشب")
        cat = st.selectbox("النوع", list(store.CATS), format_func=lambda k: store.CATS[k]["n"])
        desc = st.text_area("وصف قصير", max_chars=200, placeholder="ماذا يأتي معه؟ وما حالته؟ وهل من تنبيه للاستخدام؟")
        a, b = st.columns(2)
        with a:
            # رقم واحد: قيمة الضمان. ما يدفعها المستعير وقت الاستلام، يدفعها بس لو الغرض ما رجع سليم.
            # فاضي أو صفر = بدون ضمان. (الأغراض القديمة فيها value و dep منفصلين وتبقى تشتغل.)
            guar = st.number_input("قيمة الضمان (ريال)", min_value=0, step=10, value=None, key="add-guar",
                                   placeholder="بدون ضمان", help=ui.TERMS["rahn"][1])
            ui.md('<p class="hint guar-hint" style="margin-top:-10px">تُدفع فقط إذا لم يرجع الغرض سليماً</p>')
        max_days = b.number_input("أقصى مدة (أيام)", min_value=1, max_value=30, value=3)
        keys = list(store.AUD)
        aud = st.radio("من يرى الغرض؟", keys, format_func=lambda k: store.AUD[k], horizontal=True,
                       index=1 if u["g"] == "f" and u.get("womenOnly") else 0, help=ui.TERMS["aud"][1])
        clean = st.checkbox("نظّفته وهو جاهز للاستخدام")
        err = st.empty()
        if st.button("اعرض الغرض للحي", type="primary"):
            if not name.strip():
                err.markdown('<p class="err">اكتب اسم الغرض.</p>', unsafe_allow_html=True)
            else:
                g = int(guar or 0)
                photo = st.session_state.get("add-photo")
                iid = store.new_id("i")
                # value = قيمة الضمان نفسها: أقرب رقم لسعر الغرض، ويستخدمه الميزان لحساب التوفير
                d["items"].append({"id": iid, "owner": u["id"], "name": name.strip(), "cat": cat, "desc": desc.strip() or "بدون وصف.",
                                   "value": g, "coll": g > 0, "dep": g, "maxDays": int(max_days), "aud": aud,
                                   "photo": photo, "cleanedOn": store.today().isoformat() if clean else None})
                store.save(d)
                st.session_state.pop("add-photo", None)
                st.session_state.pop("add-guar", None)
                celebrate.celebrate("add", "أصبح غرضك متاحاً للحي", once=iid)  # يطلع في صفحة الغرض
                go("item", item=iid)
    with right:
        with st.container(key="box-photo"):
            ui.md("<b>صورة الغرض</b>")
            f = st.file_uploader("ارفع صورة (اختياري)", type=["jpg", "jpeg", "png", "webp"], key="add-file")
            if f is not None and st.session_state.get("add-file-id") != f.file_id:
                st.session_state["add-photo"] = ui.save_upload(f)
                st.session_state["add-file-id"] = f.file_id
            elif f is None:
                st.session_state.pop("add-photo", None)
            if st.session_state.get("add-photo"):
                ui.md(f'<div class="bigpic"><img src="{ui.img_src(st.session_state["add-photo"])}" alt=""></div>')
        ui.md('<div class="callout"><b>لماذا الصورة مهمة؟</b><p>الصورة تعرّف جيرانك بالغرض قبل أن يطلبوه، وتصبح أول صفحة في سيرته.</p></div>'
              f'<div class="callout" style="margin-top:14px"><b>متى أضع قيمة ضمان؟</b><p>{ui.TERMS["rahn"][1]} ضعها للأغراض الغالية التي يضرك فقدها، '
              'مثل الكرسي المتحرك أو الطابعة، واتركها فارغة للأغراض البسيطة.</p></div>')
