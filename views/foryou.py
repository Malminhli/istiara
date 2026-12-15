"""«مقترح لك»: بطاقات تسحبها بإصبعك يمين ويسار (scroll-snap، تشتغل على الآيفون بدون جافاسكربت).
كل بطاقة فيها «يهمني» (يفتح الغرض) و«مو الحين» (يخفيه ويقلل اهتمامك بتصنيفه شوي).
الاهتمامات خاصة فيك، وتقدر تمسحها بضغطة.

الكمبيوتر: لو الاقتراحات قليلة (3 أو أقل) تبدأ البطاقات من بداية السطر بعرضها العادي. لو كثيرة تبقى صف يتمرر بالعرض.
الجوال: نفس البطاقات اللي تنسحب."""
import streamlit as st

from core import rewards, store, ui
from core.session import commit, go

PRIVACY = "نقترح لك بناءً على طلباتك والتصنيفات التي تصفحتها. هذه البيانات تراها أنت فقط، ولا نشاركها مع أحد."
SKIP = "fy_skip"  # الأغراض اللي قلت عنها «مو الحين» في هالجلسة

# صف بطاقات يتمرر بالعرض ويقف على كل بطاقة (scroll-snap)، والبطاقة الجاية تطل من الطرف عشان تعرف إنه يتسحب
CSS = """<style>
/* الصندوق نفسه مسطّح (بدون بطاقة حول البطاقات): البطاقات هي المستوى الوحيد */
.stApp .st-key-box-foryou{background:transparent!important;box-shadow:none!important;padding:0!important;gap:12px!important}
[class*="st-key-fy-deck"]{flex-wrap:nowrap!important;overflow-x:auto;overflow-y:hidden;scroll-snap-type:x mandatory;overscroll-behavior-x:contain;
  -webkit-overflow-scrolling:touch;scrollbar-width:none;gap:16px!important;padding:4px 4px 12px;scroll-padding-inline:4px;touch-action:pan-x pan-y}
[class*="st-key-fy-deck"]::-webkit-scrollbar{display:none}
@media (pointer:fine){[class*="st-key-fy-deck"]{scrollbar-width:thin;scrollbar-color:var(--l200) transparent}
  [class*="st-key-fy-deck"]::-webkit-scrollbar{display:block;height:6px}[class*="st-key-fy-deck"]::-webkit-scrollbar-thumb{background:var(--l200);border-radius:3px}}
[class*="st-key-fy-deck"]>div{flex:0 0 min(78vw,300px)!important;width:min(78vw,300px)!important;scroll-snap-align:start;scroll-snap-stop:always}
/* نفس وصفة بطاقة الغرض: سطح + ظل واحد + زاوية 18 */
.stApp [class*="st-key-fyc-"]{width:100%!important;flex:1 1 auto!important;
  background:var(--surf,#fff);border-radius:var(--r-m);border:0;box-shadow:var(--sh);overflow:hidden;gap:0!important}
.fyc .pic{aspect-ratio:4/3;display:grid;place-items:center;overflow:hidden;position:relative;margin:0;border-radius:0}
.fyc .pic::after{content:"";position:absolute;inset:0;pointer-events:none;box-shadow:inset 0 0 0 1px rgba(42,19,97,.07);z-index:1}
.fyc .pic img{width:100%;height:100%;object-fit:cover;display:block}
.fyc .pic .ico{width:42%;height:auto}
.fyc .fyd{position:absolute;bottom:8px;inset-inline-end:8px;z-index:2;background:rgba(255,255,255,.94);color:var(--v9);border-radius:999px;padding:2px 9px;font-size:13px;font-weight:600;
  box-shadow:0 0 0 1px var(--hair)}
.fyc .fyb{padding:16px 20px 4px;display:grid;gap:6px}
.fyc .meta{font-size:13px;color:var(--mut)}
.fyc h3{font-size:18px!important;font-weight:600!important;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fyc .fyp{display:flex;gap:6px;flex-wrap:wrap}
.fyc .fyp span{font-size:13px;font-weight:600;border-radius:999px;padding:2px 9px;background:var(--l50);color:var(--v6)}
.fyc .fyp span.dep{background:var(--o1);color:var(--o7)}
.fyc .fyp span.free{background:var(--t05);color:var(--t7)}
.stApp [class*="st-key-fyk-"]{padding:10px 20px 20px;gap:8px!important;flex-wrap:nowrap!important}
.stApp [class*="st-key-fyk-"]>div{flex:1 1 0!important;width:auto!important;min-width:0}
.stApp [class*="st-key-fyk-"] .stButton button{width:100%;min-height:44px;border-radius:var(--r-s)}
.stApp [class*="st-key-fyk-"] [class*="st-key-fy-no-"] .stButton button{background:transparent!important;border-color:transparent!important;color:var(--mut)!important}
@media (hover:hover){.stApp [class*="st-key-fyk-"] [class*="st-key-fy-no-"] .stButton button:hover{background:var(--l50)!important;color:var(--v7)!important}}
.fyhint{display:flex;align-items:center;gap:6px;color:var(--mut);font-size:14px}
.fyhint svg{width:22px;height:14px;flex:none}
@media (prefers-reduced-motion:no-preference){.fyhint svg path{animation:fy-nudge 1.6s var(--ease,ease) 2}}
@keyframes fy-nudge{0%,100%{transform:translateX(0)}50%{transform:translateX(-6px)}}
@media (min-width:900px){
  /* اقتراحات قليلة: البطاقات تبدأ من بداية السطر بعرض 300px، بدون لوحة جانبية تعبي المكان */
  .st-key-fy-deck-few{overflow:visible!important;scroll-snap-type:none!important;padding:4px 0 8px!important;align-items:stretch!important;flex-wrap:wrap!important;row-gap:16px!important}
  .st-key-fy-deck-few>div{flex:0 1 300px!important;width:auto!important;min-width:240px;max-width:300px}
  .st-key-fy-deck-few>div>[class*="st-key-fyc-"]{height:100%}
  .st-key-fy-deck-few [class*="st-key-fyc-"]>:has(>[class*="st-key-fyk-"]),.st-key-fy-deck-few [class*="st-key-fyc-"]>[class*="st-key-fyk-"]{margin-top:auto}
  .st-key-box-foryou .fyhint.few{display:none}
}
</style>"""

ARROWS = ('<svg viewBox="0 0 22 14" aria-hidden="true"><path d="M8 2 3 7l5 5M14 2l5 5-5 5" fill="none" stroke="currentColor" '
          'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def lower_interest(d, uid, cat, step=1) -> bool:
    """«مو الحين»: ينقص اهتمامك بالتصنيف شوي (ولا ينزل تحت صفر). يرجّع True إذا تغيّر شي."""
    u = next((x for x in d["users"] if x["id"] == uid), None)
    ints = u.get("interests") if u and isinstance(u.get("interests"), dict) else None
    if not ints or cat not in ints:
        return False
    left = ints[cat] - step
    if left > 0:
        ints[cat] = left
    else:
        ints.pop(cat)
    return True


def _card_html(d, u, it) -> str:
    far = store.far(d, u, it["owner"])
    owner = store.user(d, it["owner"]) or {}
    dist = f'<span class="fyd">يبعد {ui.nums(far)}</span>' if far else ""
    dep = (f'<span class="dep">قيمة الضمان {it.get("dep", 0):,} ريال</span>' if it.get("coll") else '<span class="free">بدون ضمان</span>')
    days = f'<span>حتى {store.day_txt(it["maxDays"])}</span>' if it.get("maxDays") else ""
    return (f'<div class="fyc"><div class="pic">{ui.pic(it)}{dist}</div><div class="fyb">'
            f'<div class="meta">{store.CATS[it["cat"]]["n"]} · {ui.esc(owner.get("name", ""))}</div>'
            f'<h3>{ui.esc(it["name"])}</h3><div class="fyp">{dep}{days}</div></div></div>')


def render(d, u, k=6):
    """يرسم «مقترح لك» للمستخدم. ما يطلع شي للضيف أو اللي موقّف الاقتراحات."""
    if not u or u.get("guest") or u.get("noRecs"):
        return
    skipped = st.session_state.setdefault(SKIP, [])
    pool = rewards.recommend(d, u, k + len(skipped))
    recs = [it for it in pool if it["id"] not in skipped][:k]
    has_ints = bool(u.get("interests"))
    if not pool:
        if not rewards.interest_scores(d, u["id"]):
            ui.md('<p class="hint">افتح أغراضاً تهمك، وسنقترح لك هنا أغراضاً قريبة منها. اقتراحاتك تراها أنت فقط.</p>')
        return
    with st.container(key="box-foryou"):
        with st.container(horizontal=True, vertical_alignment="center"):
            ui.md('<div><h2>مقترح لك</h2><p class="hint" style="margin-top:4px">على ذوقك، ولا يراها أحد غيرك.</p></div>')
            st.space("stretch")
            if has_ints and st.button("امسح اهتماماتي", key="fy-clear", type="tertiary"):
                rewards.clear_interests(d, u["id"])
                st.session_state.pop(SKIP, None)
                commit("مُسحت اهتماماتك")
        if not recs:
            ui.md('<p class="hint">شاهدت كل الاقتراحات. افتح أغراضاً تهمك لنقترح لك غيرها.</p>')
            if st.button("أعد ما تخطيته", key="fy-reset", type="tertiary"):
                st.session_state.pop(SKIP, None)
                st.rerun()
            return
        ui.md(CSS)
        few = len(recs) <= 3  # قليلة: على الكمبيوتر تبدأ من بداية السطر بدل صف يتمرر
        why = sorted(rewards.interest_scores(d, u["id"]).items(), key=lambda kv: -kv[1])[:3]
        if len(recs) > 1:
            ui.md(f'<div class="fyhint{" few" if few else ""}">{ARROWS}<span>اسحب البطاقات لرؤية البقية ({len(recs)})</span></div>')
        with st.container(key="fy-deck-few" if few else "fy-deck", horizontal=True):
            for it in recs:
                with st.container(key=f"fyc-{it['id']}"):
                    ui.md(_card_html(d, u, it))
                    with st.container(key=f"fyk-{it['id']}", horizontal=True):
                        if st.button("يهمني", key=f"fy-yes-{it['id']}", icon=":material/favorite:"):
                            go("item", item=it["id"])
                        if st.button("ليس الآن", key=f"fy-no-{it['id']}"):
                            skip(d, u, it)
        if why:
            ui.md('<p class="hint fywhy">لأنك مهتم بـ: ' + "، ".join(store.CATS[c]["n"] for c, _ in why) + '.</p>')


def skip(d, u, it):
    """«مو الحين»: نخفي الغرض من اقتراحات هالجلسة، وننقص الاهتمام بتصنيفه درجة."""
    st.session_state.setdefault(SKIP, []).append(it["id"])
    if lower_interest(d, u["id"], it["cat"]):
        try:
            store.save(d)
        except store.Conflict:  # مو مهم لو ما انحفظ، الغرض انخفى على كل حال
            pass
    st.session_state["_toast"] = f"حسناً، سنقلل من «{store.CATS[it['cat']]['n']}» في اقتراحاتك"
    st.rerun()
