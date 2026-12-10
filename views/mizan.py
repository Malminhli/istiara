"""عدّاد التوفير: ما نحسب كم استعارة صارت، نحسب كم ريال وفّره الحي فعلاً. وتحته «أفضل الجيران» بالنقاط."""
import streamlit as st

from core import avatars, rewards, store, ui
from core.session import db, me


def page():
    d = db()
    period = st.session_state.get("period", "all")
    m = store.mizan(d, period)
    pct = round(m["buy"] / m["total"] * 100) if m["total"] else 0
    with st.container(horizontal=True, vertical_alignment="bottom"):
        ui.md(f'<div><h1>وفّر الحي {m["sar"]:,} ريال</h1><p class="hint" style="margin-top:8px">'
              'عدّاد التوفير: بعد كل إرجاع نسأل المستعير «لو ما لقيته هنا، وش كنت بتسوي؟»، ونحسب قيمة الغرض بس لو قال «بشتري واحد».</p></div>')
        st.space("stretch")
        p = ui.seg([("all", "كل الفترة"), ("30", "آخر 30 يوم")], period, "period")
        if p:
            st.session_state.period = p
            st.rerun()
    ui.md(f'<div class="kpis"><div class="kpi"><b>{ui.count(m["sar"])} ريال</b><span>وفّرها الحي فعلاً</span></div>'
          f'<div class="kpi"><b>{ui.count(m["buy"])}</b><span>شراء انلغى</span></div>'
          f'<div class="kpi"><b>{ui.count(pct, "%")}</b><span>من الاستعارات منعت شراء</span></div><div class="kpi"><b>{ui.count(m["total"])}</b><span>استعارة رجعت</span></div></div>')
    if not m["total"]:
        ui.md('<div class="note fix"><b>العدّاد يبدأ مع أول استعارة</b><p>أول ما يرجع أول غرض لصاحبه، يطلع هنا كم وفّر الحي.</p></div>')
        leaders(d, me())
        return
    top = max(m["fsar"], 1)
    with st.container(key="box-honest"):
        ui.md('<h2>الحساب الصادق مقابل الحساب المبالغ</h2><p class="hint">أغلب المنصات تعتبر كل استعارة شراء انلغى. إحنا نحسب بس اللي قالوا «بشتري واحد».</p>'
              + ui.bar("الحساب المبالغ", "كل استعارة = شراء", 100, f"{m['fsar']:,} ريال", "#c9c4d9")
              + ui.bar("الحساب الصادق", "بس جواب «بشتري واحد»", m["sar"] / top * 100, f"{m['sar']:,} ريال"))
    with st.container(key="box-answers"):
        rows = "".join(ui.bar(store.ANS[k], f"{m[k]} من {m['total']} استعارة", m[k] / m["total"] * 100,
                              f"{round(m[k] / m['total'] * 100)}%", c)
                       for k, c in (("buy", "var(--s1)"), ("rent", "var(--s2)"), ("skip", "var(--s3)")))
        ui.md('<h2>وش جاوب الناس؟</h2><p class="hint">سؤال الإرجاع: «لو ما لقيته هنا، وش كنت بتسوي؟»</p>' + rows)
    body = "".join(f'<tr><td>{store.CATS[k]["n"]}</td><td class="n">{v["n"]}</td><td class="n">{v["buy"]}</td><td class="n">{v["sar"]:,}</td></tr>'
                   for k, v in sorted(m["by"].items(), key=lambda kv: -kv[1]["sar"]))
    ui.md('<h2 style="margin-bottom:12px!important">حسب النوع</h2><div class="tbl"><table><thead><tr><th>النوع</th><th class="n">استعارات</th>'
          f'<th class="n">منعت شراء</th><th class="n">ريال</th></tr></thead><tbody>{body}</tbody></table></div>')
    ui.md('<div class="callout"><b>كيف ينحسب الرقم؟</b><p>التوفير = القيمة التقريبية للغرض اللي كتبها صاحبه، وينحسب بس لو المستعير قال إنه كان بيشتريه.</p>'
          '<p class="hint">الناس ممكن تبالغ وتختار «بشتري». هذا حد من حدود الطريقة، ونذكره بصراحة.</p></div>')
    leaders(d, me())


def leaders(d, u):
    """أفضل الجيران حولك بالنقاط. نعرض الاسم بس، بدون رقم بيت أو موقع."""
    rows = rewards.ranking(d, u)
    top = rows[:rewards.TOP_N]
    with st.container(key="box-leaders"):
        ui.md(ui.section("أفضل الجيران", "النقاط", "أكثر الجيران حولك عطاءً والتزاماً. نعرض الاسم بس، بدون رقم البيت أو مكانه."))
        if not top:
            ui.md('<p class="hint">ما فيه نقاط حولك لين الحين. أول جار يعرض غرض يتصدر القائمة.</p>')
        else:
            body = "".join(leader_row(r, r["id"] == u.get("id"), store.user(d, r["id"])) for r in top)
            ui.md('<div class="tbl"><table><thead><tr><th style="width:48px">#</th><th>الجار</th><th>أعلى وسام</th>'
                  f'<th class="n">النقاط</th></tr></thead><tbody>{body}</tbody></table></div>')
        if not u.get("guest"):
            mine = next((r for r in rows if r["id"] == u["id"]), None)
            if u.get("noRank"):
                ui.md('<p class="hint">أنت مخفي من القائمة. تقدر تغيّرها من «حسابي».</p>')
            elif mine and mine["rank"] > rewards.TOP_N:
                ui.md(f'<p class="hint"><b>ترتيبك {mine["rank"]} من {len(rows)}</b> · {mine["points"]:,} نقطة. كمّل وتطلع في القائمة.</p>')
            elif not mine:
                ui.md('<p class="hint">ما عندك نقاط لين الحين. اعرض أول غرض وتاخذ أول نقاطك.</p>')
        ui.md(f'<p class="hint">النقاط: {rewards.OFFER_PTS} لكل غرض تعرضه، و{rewards.LEND_PTS} لكل غرض تسلّفه ويرجع لك، '
              f'و{rewards.ONTIME_PTS} لكل غرض ترجّعه في وقته، و{rewards.RATING_PTS} لكل تقييم {rewards.GOOD_RATING} أو 5 يوصلك.</p>')


def leader_row(r, me_row, who=None):
    """سطر في جدول أفضل الجيران: الترتيب، وصورة الجار واسمه، وأعلى وسام، والنقاط."""
    color = {1: "s1", 2: "s2", 3: "s3"}.get(r["rank"])
    rank = (f'<span class="bdg {color}" style="width:28px;height:28px;font-size:14px">{r["rank"]}</span>' if color
            else f'<span class="bdg" style="width:28px;height:28px;font-size:14px;color:var(--mut);text-shadow:none">{r["rank"]}</span>')
    you = ' <span class="hint">(أنت)</span>' if me_row else ""
    badge = f'<span class="pill busy">{ui.esc(r["badge"])}</span>' if r["badge"] else ""
    style = ' style="background:var(--l50)"' if me_row else ""
    return (f'<tr{style}><td>{rank}</td><td><span class="lname">{avatars.html(who or {"name": r["name"]}, size=34)}<span><b>{ui.esc(r["name"])}</b>{you}</span></span></td><td>{badge}</td>'
            f'<td class="n"><b>{r["points"]:,}</b> نقطة</td></tr>')
