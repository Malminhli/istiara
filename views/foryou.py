"""«مقترح لك»: بطاقات تسحبها بإصبعك يمين ويسار (scroll-snap، تشتغل على الآيفون بدون جافاسكربت).
كل بطاقة فيها «يهمني» (يفتح الغرض) و«مو الحين» (يخفيه ويقلل اهتمامك بتصنيفه شوي).
الاهتمامات خاصة فيك، وتقدر تمسحها بضغطة."""
import streamlit as st

from core import rewards, store, ui
from core.session import commit, go

PRIVACY = "نقترح لك من طلباتك والتصنيفات اللي تصفحتها. هالبيانات تشوفها أنت بس، وما نشاركها مع أحد."
SKIP = "fy_skip"  # الأغراض اللي قلت عنها «مو الحين» في هالجلسة

# صف بطاقات يتمرر بالعرض ويقف على كل بطاقة (scroll-snap)، والبطاقة الجاية تطل من الطرف عشان تعرف إنه يتسحب
CSS = """<style>
.st-key-fy-deck{flex-wrap:nowrap!important;overflow-x:auto;overflow-y:hidden;scroll-snap-type:x mandatory;overscroll-behavior-x:contain;
  -webkit-overflow-scrolling:touch;scrollbar-width:none;gap:14px!important;padding:6px 4px 16px;scroll-padding-inline:4px;touch-action:pan-x pan-y}
.st-key-fy-deck::-webkit-scrollbar{display:none}
@media (pointer:fine){.st-key-fy-deck{scrollbar-width:thin;scrollbar-color:var(--l200) transparent}
  .st-key-fy-deck::-webkit-scrollbar{display:block;height:6px}.st-key-fy-deck::-webkit-scrollbar-thumb{background:var(--l200);border-radius:3px}}
.st-key-fy-deck>div{flex:0 0 min(78vw,300px)!important;width:min(78vw,300px)!important;scroll-snap-align:start;scroll-snap-stop:always}
.stApp [class*="st-key-fyc-"]{width:100%!important;flex:1 1 auto!important;
  background:#fff;border-radius:18px;border:1.5px solid var(--l100);box-shadow:0 10px 28px rgba(40,20,90,.10);overflow:hidden;gap:0!important}
.fyc .pic{aspect-ratio:4/3;background:var(--tint);display:grid;place-items:center;overflow:hidden;position:relative}
.fyc .pic img{width:100%;height:100%;object-fit:cover;display:block}
.fyc .pic .ico{width:46%;height:auto}
.fyc .fyd{position:absolute;bottom:10px;right:10px;z-index:1;background:rgba(255,255,255,.92);color:var(--v9);border-radius:999px;padding:3px 10px;font-size:13px;font-weight:700;
  box-shadow:0 2px 8px rgba(42,19,97,.16)}
.fyc .fyb{padding:12px 14px 4px;display:grid;gap:6px}
.fyc .meta{font-size:13px;color:var(--mut);display:flex;align-items:center;gap:6px}
.fyc .meta::before{content:"";width:8px;height:8px;border-radius:2px;background:var(--ct,var(--v6));flex:none}
.fyc h3{font-size:18px!important;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.fyc .fyp{display:flex;gap:6px;flex-wrap:wrap}
.fyc .fyp span{font-size:13px;font-weight:700;border-radius:8px;padding:2px 9px;background:var(--l50);color:var(--v6)}
.fyc .fyp span.dep{background:var(--o1);color:var(--o7)}
.fyc .fyp span.free{background:var(--t05);color:var(--t7)}
.stApp [class*="st-key-fyk-"]{padding:8px 14px 14px;gap:8px!important;flex-wrap:nowrap!important}
.stApp [class*="st-key-fyk-"]>div{flex:1 1 0!important;width:auto!important;min-width:0}
.stApp [class*="st-key-fyk-"] .stButton button{width:100%;min-height:46px;border-radius:12px}
.stApp [class*="st-key-fyk-"] [class*="st-key-fy-no-"] .stButton button{background:var(--l50)!important;border-color:var(--l50)!important;color:var(--v7)!important}
.stApp [class*="st-key-fyk-"] .stButton button:active{transform:scale(.96)}
.fyhint{display:flex;align-items:center;gap:6px;color:var(--mut);font-size:14px}
.fyhint svg{width:22px;height:14px;flex:none}
@media (prefers-reduced-motion:no-preference){
  .stApp [class*="st-key-fyc-"]{animation:fy-in .55s cubic-bezier(.2,.7,.2,1) backwards}
  .st-key-fy-deck>div:nth-child(2) [class*="st-key-fyc-"]{animation-delay:.08s}
  .st-key-fy-deck>div:nth-child(3) [class*="st-key-fyc-"]{animation-delay:.16s}
  .fyhint svg path{animation:fy-nudge 1.6s ease-in-out 3}
}
@keyframes fy-in{from{opacity:0;transform:translateX(-28px) scale(.97)}to{opacity:1;transform:none}}
@keyframes fy-nudge{0%,100%{transform:translateX(0)}50%{transform:translateX(-6px)}}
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
    dist = f'<span class="fyd">يبعد {ui.esc(far)}</span>' if far else ""
    dep = (f'<span class="dep">ضمان {it.get("dep", 0):,} ريال</span>' if it.get("coll") else '<span class="free">بدون ضمان</span>')
    days = f'<span>لين {store.day_txt(it["maxDays"])}</span>' if it.get("maxDays") else ""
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
            ui.md('<p class="hint">افتح أغراض تهمك، ونقترح لك أغراض قريبة منها هنا. اقتراحاتك تشوفها أنت بس.</p>')
        return
    with st.container(key="box-foryou"):
        with st.container(horizontal=True, vertical_alignment="center"):
            ui.md(f'<div><h2>مقترح لك</h2><p class="hint" style="margin-top:4px">{PRIVACY}</p></div>')
            st.space("stretch")
            if has_ints and st.button("امسح اهتماماتي", key="fy-clear", type="tertiary"):
                rewards.clear_interests(d, u["id"])
                st.session_state.pop(SKIP, None)
                commit("انمسحت اهتماماتك")
        if not recs:
            ui.md('<p class="hint">شفت كل الاقتراحات. افتح أغراض تهمك ونجيب لك غيرها.</p>')
            if st.button("رجّع اللي تخطيته", key="fy-reset", type="tertiary"):
                st.session_state.pop(SKIP, None)
                st.rerun()
            return
        ui.md(CSS)
        if len(recs) > 1:
            ui.md(f'<div class="fyhint">{ARROWS}<span>اسحب البطاقات تشوف الباقي ({len(recs)})</span></div>')
        with st.container(key="fy-deck", horizontal=True):
            for it in recs:
                with st.container(key=f"fyc-{it['id']}"):
                    ui.md(_card_html(d, u, it))
                    with st.container(key=f"fyk-{it['id']}", horizontal=True):
                        if st.button("يهمني", key=f"fy-yes-{it['id']}", type="primary", icon=":material/favorite:"):
                            go("item", item=it["id"])
                        if st.button("مو الحين", key=f"fy-no-{it['id']}"):
                            skip(d, u, it)
        why = sorted(rewards.interest_scores(d, u["id"]).items(), key=lambda kv: -kv[1])[:3]
        if why:
            ui.md('<p class="hint">لأنك مهتم بـ: ' + "، ".join(store.CATS[c]["n"] for c, _ in why) + '.</p>')


def skip(d, u, it):
    """«مو الحين»: نخفي الغرض من اقتراحات هالجلسة، وننقص الاهتمام بتصنيفه درجة."""
    st.session_state.setdefault(SKIP, []).append(it["id"])
    if lower_interest(d, u["id"], it["cat"]):
        try:
            store.save(d)
        except store.Conflict:  # مو مهم لو ما انحفظ، الغرض انخفى على كل حال
            pass
    st.session_state["_toast"] = f"تمام، بنقلل من «{store.CATS[it['cat']]['n']}» في اقتراحاتك"
    st.rerun()
