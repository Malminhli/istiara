"""عدّاد التوفير: ما نحسب كم استعارة صارت، نحسب كم ريال وفّره الحي فعلاً. وتحته «أفضل الجيران» بالنقاط."""
import streamlit as st

from core import avatars, rewards, store, ui
from core.session import db, me


def page():
    d = db()
    period = st.session_state.get("period", "all")
    m = store.mizan(d, period)
    pct = round(m["buy"] / m["total"] * 100) if m["total"] else 0
    # العنوان والشرح يتمددان، ومفتاح الفترة ينزل سطر لحاله لو ما فيه مكان (كان ينقص من طرف الشاشة)
    ui.md(HEAD_CSS)
    with st.container(horizontal=True, vertical_alignment="bottom", key="mizanhead"):
        ui.md(f'<div><h1>وفّر الحي {ui.count(m["sar"])} ريال</h1><p class="hint" style="margin-top:8px">'
              'عدّاد التوفير: بعد كل إرجاع نسأل المستعير «لو لم تجده هنا، ماذا كنت ستفعل؟»، ونحسب قيمة الغرض فقط إذا قال «سأشتري واحداً».</p></div>')
        st.space("stretch")
        p = ui.seg([("all", "كل الفترة"), ("30", "آخر 30 يوماً")], period, "period")
        if p:
            st.session_state.period = p
            st.rerun()
    if not m["total"]:  # ما فيه بيانات: حالة فاضية وحدة بدل أربع بطاقات أصفار
        ui.md(ui.empty("يبدأ العدّاد مع أول استعارة", "عندما يرجع أول غرض إلى صاحبه، يظهر هنا كم وفّر الحي.", icon="balance"))
        leaders(d, me())
        return
    ui.md(f'<div class="kpis"><div class="kpi"><b>{ui.count(m["sar"])} ريال</b><span>وفّرها الحي فعلاً</span></div>'
          f'<div class="kpi"><b>{ui.count(m["buy"])}</b><span>عملية شراء أُلغيت</span></div>'
          f'<div class="kpi"><b>{ui.count(pct, "%")}</b><span>من الاستعارات منعت شراء</span></div><div class="kpi"><b>{ui.count(m["total"])}</b><span>استعارة رجعت</span></div></div>')
    top = max(m["fsar"], 1)
    with st.container(key="box-honest"):
        ui.md('<h2>الحساب الصادق مقابل الحساب المبالغ فيه</h2><p class="hint">تعتبر أغلب المنصات كل استعارة عملية شراء أُلغيت. أما نحن فنحسب فقط من قالوا «سأشتري واحداً».</p>'
              + ui.bar("الحساب المبالغ فيه", "كل استعارة = شراء", 100, f"{m['fsar']:,} ريال", "#c9c4d9")
              + ui.bar("الحساب الصادق", "فقط جواب «سأشتري واحداً»", m["sar"] / top * 100, f"{m['sar']:,} ريال"))
    with st.container(key="box-answers"):
        rows = "".join(ui.bar(store.ANS[k], f"{m[k]} من {m['total']} استعارة", m[k] / m["total"] * 100,
                              f"{round(m[k] / m['total'] * 100)}%", c)
                       for k, c in (("buy", "var(--s1)"), ("rent", "var(--s2)"), ("skip", "var(--s3)")))
        ui.md('<h2>بماذا أجاب الناس؟</h2><p class="hint">سؤال الإرجاع: «لو لم تجده هنا، ماذا كنت ستفعل؟»</p>' + rows)
    body = "".join(f'<tr><td>{store.CATS[k]["n"]}</td><td class="n">{v["n"]}</td><td class="n">{v["buy"]}</td><td class="n">{v["sar"]:,}</td></tr>'
                   for k, v in sorted(m["by"].items(), key=lambda kv: -kv[1]["sar"]))
    ui.md('<h2 style="margin-bottom:12px!important">حسب النوع</h2><div class="tbl"><table><thead><tr><th>النوع</th><th class="n">استعارات</th>'
          f'<th class="n">منعت شراء</th><th class="n">ريال</th></tr></thead><tbody>{body}</tbody></table></div>')
    ui.md('<div class="callout"><b>كيف يُحسب الرقم؟</b><p>التوفير = قيمة الضمان التي حددها صاحب الغرض (أو القيمة التقريبية في الأغراض القديمة)، '
          'لأنها أقرب رقم لسعره، وتُحسب فقط إذا قال المستعير إنه كان سيشتريه. والغرض الجديد بدون ضمان لا يُضاف إلى المبلغ.</p>'
          '<p class="hint">قد يبالغ بعض الناس ويختارون «سأشتري». هذا حد من حدود الطريقة، ونذكره بصراحة.</p></div>')
    leaders(d, me())


HEAD_CSS = """<style>
.st-key-mizanhead{flex-wrap:wrap!important;row-gap:12px!important}
.st-key-mizanhead>[data-testid="stElementContainer"]:first-child{flex:1 1 32rem!important;min-width:0!important}
</style>"""


def leaders(d, u):
    """أفضل الجيران حولك بالنقاط. نعرض الاسم بس، بدون رقم بيت أو موقع."""
    rows = rewards.ranking(d, u)
    top = rows[:rewards.TOP_N]
    with st.container(key="box-leaders"):
        ui.md(ui.section("أفضل الجيران", hint="أكثر جيران حيّك عطاءً والتزاماً. نعرض الاسم فقط، بدون رقم البيت أو موقعه."))
        if not top:
            ui.md('<p class="hint">لا توجد نقاط في حيّك حتى الآن. أول جار يعرض غرضاً يتصدر القائمة.</p>')
        else:
            body = "".join(leader_row(r, r["id"] == u.get("id"), store.user(d, r["id"])) for r in top)
            ui.md('<div class="tbl"><table><thead><tr><th style="width:48px">#</th><th>الجار</th><th>أعلى وسام</th>'
                  f'<th class="n">النقاط</th></tr></thead><tbody>{body}</tbody></table></div>')
        if not u.get("guest"):
            mine = next((r for r in rows if r["id"] == u["id"]), None)
            if u.get("noRank"):
                ui.md('<p class="hint">أنت مخفي من القائمة. يمكنك تغيير ذلك من «حسابي».</p>')
            elif mine and mine["rank"] > rewards.TOP_N:
                ui.md(f'<p class="hint"><b>ترتيبك {mine["rank"]} من {len(rows)}</b> · {mine["points"]:,} نقطة. واصل لتظهر في القائمة.</p>')
            elif not mine:
                ui.md('<p class="hint">ليس لديك نقاط حتى الآن. اعرض أول غرض لتحصل على أول نقاطك.</p>')
        ui.md(f'<p class="hint">النقاط: {rewards.OFFER_PTS} لكل غرض تعرضه، و{rewards.LEND_PTS} لكل غرض تعيره ويرجع إليك، '
              f'و{rewards.ONTIME_PTS} لكل غرض ترجعه في موعده، و{rewards.RATING_PTS} لكل تقييم {rewards.GOOD_RATING} أو 5 يصلك.</p>')


def leader_row(r, me_row, who=None):
    """سطر في جدول أفضل الجيران: الترتيب، وصورة الجار واسمه، وأعلى وسام، والنقاط."""
    cls = "rk1" if r["rank"] == 1 else "rkn"  # الأول معبّى، والباقي لون خفيف (بدون قوس قزح)
    rank = f'<span class="bdg {cls}" style="width:28px;height:28px;font-size:14px">{r["rank"]}</span>'
    you = ' <span class="hint">(أنت)</span>' if me_row else ""
    badge = f'<span class="pill busy">{ui.esc(r["badge"])}</span>' if r["badge"] else ""
    style = ' style="background:var(--l50)"' if me_row else ""
    return (f'<tr{style}><td>{rank}</td><td><span class="lname">{avatars.html(who or {"name": r["name"]}, size=34)}<span><b>{ui.esc(r["name"])}</b>{you}</span></span></td><td>{badge}</td>'
            f'<td class="n"><b class="num">{r["points"]:,}</b> نقطة</td></tr>')
