"""ميزان الأثر الصادق: ما نحسب كم استعارة صارت، نحسب كم شراء انلغى فعلاً."""
import streamlit as st

from core import store, ui
from core.session import db


def page():
    d = db()
    period = st.session_state.get("period", "all")
    m = store.mizan(d, period)
    pct = round(m["buy"] / m["total"] * 100) if m["total"] else 0
    with st.container(horizontal=True, vertical_alignment="bottom"):
        ui.md(f'<div><h1>{m["buy"]} من {m["total"]} استعارة منعت شراء فعلي</h1><p class="hint" style="margin-top:8px">'
              'ميزان الأثر: ما نحسب كم استعارة صارت، نحسب كم شراء انلغى فعلاً. بيانات تجريبية.</p></div>')
        st.space("stretch")
        p = ui.seg([("all", "كل الفترة"), ("30", "آخر 30 يوم")], period, "period")
        if p:
            st.session_state.period = p
            st.rerun()
    ui.md(f'<div class="kpis"><div class="kpi"><b>{m["sar"]:,} ريال</b><span>وفّرها الحي فعلاً</span></div>'
          f'<div class="kpi"><b>{m["co2"]:,} كجم</b><span>CO₂ ما انبعث (تقديري)</span></div>'
          f'<div class="kpi"><b>{pct}%</b><span>من الاستعارات منعت شراء</span></div><div class="kpi"><b>{m["total"]}</b><span>استعارة رجعت</span></div></div>')
    top = max(m["fsar"], 1)
    with st.container(key="box-honest"):
        ui.md('<h2>الحساب الصادق مقابل الحساب المبالغ</h2><p class="hint">أغلب المنصات تعتبر كل استعارة شراء انلغى. إحنا نحسب بس اللي قالوا «بشتري واحد».</p>'
              + ui.bar("الحساب المبالغ", "كل استعارة = شراء", 100, f"{m['fsar']:,} ريال", "#c9c4d9")
              + ui.bar("الحساب الصادق", "بس جواب «بشتري واحد»", m["sar"] / top * 100, f"{m['sar']:,} ريال")
              + ui.bar("الكربون المبالغ", "", 100, f"{m['fco2']:,} كجم", "#c9c4d9")
              + ui.bar("الكربون الصادق", "", m["co2"] / max(m["fco2"], 1) * 100, f"{m['co2']:,} كجم", "var(--s2)"))
    with st.container(key="box-answers"):
        rows = "".join(ui.bar(store.ANS[k], f"{m[k]} من {m['total']} استعارة", m[k] / m["total"] * 100 if m["total"] else 0,
                              f"{round(m[k] / m['total'] * 100) if m['total'] else 0}%", c)
                       for k, c in (("buy", "var(--s1)"), ("rent", "var(--s2)"), ("skip", "var(--s3)")))
        ui.md('<h2>وش جاوب الناس؟</h2><p class="hint">سؤال الإرجاع: «لو ما لقيته هنا، وش كنت بتسوي؟»</p>' + rows)
    body = "".join(f'<tr><td>{store.CATS[k]["n"]}</td><td class="n">{v["n"]}</td><td class="n">{v["buy"]}</td><td class="n">{v["sar"]:,}</td><td class="n">{v["co2"]:,}</td></tr>'
                   for k, v in sorted(m["by"].items(), key=lambda kv: -kv[1]["sar"])) or '<tr><td colspan="5">ما فيه استعارات في هالفترة.</td></tr>'
    ui.md('<h2 style="margin-bottom:12px!important">حسب النوع</h2><div class="tbl"><table><thead><tr><th>النوع</th><th class="n">استعارات</th>'
          f'<th class="n">منعت شراء</th><th class="n">ريال</th><th class="n">كجم CO₂</th></tr></thead><tbody>{body}</tbody></table></div>')
    left, right = st.columns(2, gap="large")
    left.markdown('<div class="callout"><b>كيف ينحسب الرقم؟</b><p>الفلوس = القيمة التقريبية للغرض اللي كتبها صاحبه. الكربون = رقم ثابت لكل نوع (الجدول). '
                  'الاثنين ينحسبون بس لو المستعير قال إنه كان بيشتري.</p><p class="hint">الناس ممكن تبالغ وتختار «بشتري». هذا حد من حدود الطريقة، ونذكره بصراحة.</p></div>',
                  unsafe_allow_html=True)
    f = "".join(f'<tr><td>{c["n"]}</td><td class="n">{c["co2"]}</td></tr>' for c in store.CATS.values())
    right.markdown(f'<div class="tbl"><table><thead><tr><th>النوع</th><th class="n">كجم CO₂ لكل شراء</th></tr></thead><tbody>{f}</tbody></table></div>'
                   '<p class="hint" style="margin-top:8px">أرقام افتراضية للعرض. استبدلوها بأرقام من دراسات تقييم دورة حياة المنتج (LCA) واذكروا مصدر كل رقم.</p>',
                   unsafe_allow_html=True)
