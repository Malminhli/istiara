"""«مقترح لك»: بطاقات تسحبها بإصبعك يمين ويسار (scroll-snap، تشتغل على الآيفون بدون جافاسكربت).
كل بطاقة فيها «يهمني» (يفتح الغرض) و«مو الحين» (يخفيه ويقلل اهتمامك بتصنيفه شوي).
الاهتمامات خاصة فيك، وتقدر تمسحها بضغطة.

الكمبيوتر: لو الاقتراحات قليلة (3 أو أقل) ما نخلي مساحة فاضية: البطاقات تتوزع وجنبها لوحة «ليش نقترح لك»
(اهتماماتك وعدد الاقتراحات). لو كثيرة تبقى صف يتمرر بالعرض. الجوال: نفس البطاقات اللي تنسحب، واللوحة تختفي."""
import streamlit as st

from core import rewards, store, ui
from core.session import commit, go

PRIVACY = "نقترح لك بناءً على طلباتك والتصنيفات التي تصفحتها. هذه البيانات تراها أنت فقط، ولا نشاركها مع أحد."
SKIP = "fy_skip"  # الأغراض اللي قلت عنها «مو الحين» في هالجلسة

# صف بطاقات يتمرر بالعرض ويقف على كل بطاقة (scroll-snap)، والبطاقة الجاية تطل من الطرف عشان تعرف إنه يتسحب
CSS = """<style>
[class*="st-key-fy-deck"]{flex-wrap:nowrap!important;overflow-x:auto;overflow-y:hidden;scroll-snap-type:x mandatory;overscroll-behavior-x:contain;
  -webkit-overflow-scrolling:touch;scrollbar-width:none;gap:14px!important;padding:6px 4px 16px;scroll-padding-inline:4px;touch-action:pan-x pan-y}
[class*="st-key-fy-deck"]::-webkit-scrollbar{display:none}
@media (pointer:fine){[class*="st-key-fy-deck"]{scrollbar-width:thin;scrollbar-color:var(--l200) transparent}
  [class*="st-key-fy-deck"]::-webkit-scrollbar{display:block;height:6px}[class*="st-key-fy-deck"]::-webkit-scrollbar-thumb{background:var(--l200);border-radius:3px}}
[class*="st-key-fy-deck"]>div{flex:0 0 min(78vw,300px)!important;width:min(78vw,300px)!important;scroll-snap-align:start;scroll-snap-stop:always}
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
  [class*="st-key-fy-deck"]>div:nth-child(2) [class*="st-key-fyc-"]{animation-delay:.08s}
  [class*="st-key-fy-deck"]>div:nth-child(3) [class*="st-key-fyc-"]{animation-delay:.16s}
  .fyhint svg path{animation:fy-nudge 1.6s ease-in-out 3}
}
@keyframes fy-in{from{opacity:0;transform:translateX(-28px) scale(.97)}to{opacity:1;transform:none}}
/* لوحة «ليش نقترح لك»: تطلع على الكمبيوتر بس، لما الاقتراحات قليلة */
.st-key-fy-deck-few>div:has(>.st-key-fy-side){display:none!important}
.fyside{position:relative;overflow:hidden;height:100%;min-height:100%;box-sizing:border-box;border-radius:18px;padding:22px 22px 20px;color:var(--l100);
  background:radial-gradient(90% 70% at 100% 0%,rgba(87,227,216,.20),transparent 60%),linear-gradient(150deg,#5a34c4,#3b1c8c 55%,#2a1361);
  box-shadow:0 18px 40px -20px rgba(42,19,97,.65),inset 0 1px 0 rgba(255,255,255,.18);display:flex;flex-direction:column;gap:12px}
.fyside::before{content:"";position:absolute;width:150px;height:150px;border-radius:38px;left:-46px;bottom:-52px;background:rgba(255,255,255,.07);transform:rotate(22deg)}
.fyside::after{content:"";position:absolute;width:16px;height:16px;border-radius:4px;background:var(--t4);top:22px;left:22px;box-shadow:22px 0 0 -3px rgba(87,227,216,.45),40px 0 0 -6px rgba(87,227,216,.25)}
.fyside>*{position:relative;z-index:1}
.fyside .eb{font-size:13px;font-weight:700;color:var(--t1);display:inline-flex;align-items:center;gap:8px}
.fyside .eb::before{content:"";width:18px;height:3px;border-radius:3px;background:var(--t4)}
.fyside .big{font:700 clamp(40px,4vw,54px)/1 var(--sans);color:#fff;letter-spacing:-.02em}
.fyside .big small{display:block;font-size:15px;font-weight:700;color:var(--l100);letter-spacing:0;margin-top:6px}
.fyside .ints{display:flex;flex-wrap:wrap;gap:8px}
.fyside .ints span{display:inline-flex;align-items:center;gap:7px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.18);border-radius:999px;padding:4px 12px 4px 6px;font-size:14px;font-weight:700;color:#fff}
.fyside .ints .ico{width:24px;height:24px;padding:3px;border-radius:50%;background:#fff;color:var(--v6);box-sizing:border-box;stroke-width:4;flex:none}
.fyside .meter{display:grid;gap:6px;margin-top:auto}
.fyside .meter i{display:block;height:6px;border-radius:6px;background:rgba(255,255,255,.14);overflow:hidden}
.fyside .meter i b{display:block;height:100%;border-radius:inherit;background:linear-gradient(270deg,var(--t4),#9fe6dc);transform-origin:right;width:var(--w)}
.fyside .meter span{font-size:13px;color:rgba(255,255,255,.72)}
.fyside p{font-size:14px!important;color:var(--l100)!important;line-height:1.6}
@media (min-width:900px){
  .st-key-fy-deck-few{overflow:visible!important;scroll-snap-type:none!important;padding:6px 0 10px!important;align-items:stretch!important;
    flex-wrap:wrap!important;row-gap:14px!important}
  /* البطاقات تتمدد لين 320px، واللوحة تاخذ الباقي. لو ما فيه مكان (شاشة أصغر) اللوحة تنزل سطر لحالها */
  .st-key-fy-deck-few>div{flex:1 1 240px!important;width:auto!important;min-width:220px;max-width:320px}
  .st-key-fy-deck-few>div:has(>.st-key-fy-side){display:flex!important;flex:1 1 240px!important;min-width:240px;max-width:none}
  .st-key-fy-side{width:100%!important;height:100%}
  .st-key-fy-side [data-testid="stElementContainer"],.st-key-fy-side .stMarkdown,.st-key-fy-side .stMarkdown>div,
  .st-key-fy-side [data-testid="stMarkdownContainer"]{height:100%;flex:1 1 auto}
  .fyside{justify-content:space-between}
  .st-key-fy-deck-few>div>[class*="st-key-fyc-"]{height:100%}
  .st-key-fy-deck-few [class*="st-key-fyc-"]>:has(>[class*="st-key-fyk-"]),.st-key-fy-deck-few [class*="st-key-fyc-"]>[class*="st-key-fyk-"]{margin-top:auto}
  .st-key-box-foryou .fyhint.few,.st-key-box-foryou .fywhy.few{display:none}
}
@media (prefers-reduced-motion:no-preference){
  .fyside{animation:fy-in .6s cubic-bezier(.2,.7,.2,1) .2s backwards}
  .fyside .meter i b{animation:fy-grow 1s cubic-bezier(.2,.7,.2,1) .45s backwards}
  .fyside .ints span{animation:fy-pop .5s cubic-bezier(.3,1.6,.5,1) backwards}
  .fyside .ints span:nth-child(2){animation-delay:.08s}.fyside .ints span:nth-child(3){animation-delay:.16s}
}
@keyframes fy-grow{from{transform:scaleX(0)}to{transform:none}}
@keyframes fy-pop{from{opacity:0;transform:scale(.6)}to{opacity:1;transform:none}}
html[data-theme="dark"] .fyside{background:radial-gradient(90% 70% at 100% 0%,rgba(87,227,216,.14),transparent 60%),linear-gradient(150deg,#2f2160,#1d1442 60%,#150f30);
  box-shadow:0 18px 40px -20px rgba(0,0,0,.8),0 0 0 1px rgba(185,165,255,.16)}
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
        few = len(recs) <= 3  # قليلة: على الكمبيوتر تتوزع مع لوحة جنبها بدل مساحة فاضية
        why = sorted(rewards.interest_scores(d, u["id"]).items(), key=lambda kv: -kv[1])[:3]
        if len(recs) > 1:
            ui.md(f'<div class="fyhint{" few" if few else ""}">{ARROWS}<span>اسحب البطاقات لرؤية البقية ({len(recs)})</span></div>')
        with st.container(key="fy-deck-few" if few else "fy-deck", horizontal=True):
            for it in recs:
                with st.container(key=f"fyc-{it['id']}"):
                    ui.md(_card_html(d, u, it))
                    with st.container(key=f"fyk-{it['id']}", horizontal=True):
                        if st.button("يهمني", key=f"fy-yes-{it['id']}", type="primary", icon=":material/favorite:"):
                            go("item", item=it["id"])
                        if st.button("ليس الآن", key=f"fy-no-{it['id']}"):
                            skip(d, u, it)
            if few:  # آخر شي، فيطلع على اليسار (الصفحة من اليمين لليسار)
                with st.container(key="fy-side"):
                    ui.md(_side_html(recs, why))
        if why:
            ui.md(f'<p class="hint fywhy{" few" if few else ""}">لأنك مهتم بـ: ' + "، ".join(store.CATS[c]["n"] for c, _ in why) + '.</p>')


def _side_html(recs, why) -> str:
    """لوحة «ليش نقترح لك» جنب البطاقات (الكمبيوتر بس): كم اقتراح، واهتماماتك، ومؤشر قوة كل اهتمام."""
    n = len(recs)
    count = "اقتراح متاح الآن" if n == 1 else "اقتراحان متاحان الآن" if n == 2 else "اقتراحات متاحة الآن"
    ints = "".join(f'<span>{ui.ico(c)}{ui.esc(store.CATS[c]["n"])}</span>' for c, _ in why)
    top = why[0][1] if why else 0
    meter = "".join(f'<span>{ui.esc(store.CATS[c]["n"])}</span><i><b style="--w:{max(12, round(v / top * 100)) if top else 0}%"></b></i>'
                    for c, v in why[:2])
    return (f'<div class="fyside"><span class="eb">على ذوقك</span>'
            f'<div class="big">{n}<small>{count}</small></div>'
            f'<div><p style="margin-bottom:8px">لأنك مهتم بـ:</p><div class="ints">{ints}</div></div>'
            f'<div class="meter">{meter}</div>'
            '<p>كلما فتحت أغراضاً تهمك، أصبحت الاقتراحات أدق.</p></div>')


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
