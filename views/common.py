"""أجزاء تتكرر في أكثر من صفحة: موقع البيت، ونقطة التسليم، وبطاقة الغرض، وتنبيه الضيف."""
import streamlit as st
from datetime import datetime
from streamlit_folium import st_folium

from core import maps, store, ui
from core.session import db, go, me


def home_picker(key, init=None):
    """موقع البيت بالضبط: تختار حيّك عشان نقرّب لك، وتضغط على بيتك (أو زر «وين أنا»)، وتكتب رقم البيت.
    يرجّع {"loc", "hood", "home"} إذا كمّلت كل شي، أو None."""
    init = init or {}
    pt_key, hood_key, jump_key = f"{key}-pt", f"{key}-hood", f"{key}-jump"
    if pt_key not in st.session_state and init.get("loc"):
        st.session_state[pt_key] = tuple(init["loc"])
    if hood_key not in st.session_state:
        st.session_state[hood_key] = init.get("hood") or ""
    if f"{key}-home" not in st.session_state:
        st.session_state[f"{key}-home"] = init.get("home") or ""
    # نقرأ آخر ضغطة (أو «وين أنا») قبل ما نرسم أي شي، عشان الدبوس والحي يطلعون بنفس المرة بدون إعادة تحميل
    p = maps.fresh_point(st.session_state.get(f"{key}-map"), st.session_state.setdefault(f"{key}-seen", {}))
    if p:
        st.session_state[pt_key] = p
        st.session_state[hood_key] = maps.which_hood(*p) or st.session_state.get(jump_key) or st.session_state.get(hood_key, "")
        st.session_state[jump_key] = ""  # بعد ما تحط الدبوس، الخريطة تفتح عليه
    pt = st.session_state.get(pt_key)
    found = maps.which_hood(*pt) if pt else None

    ui.md('<div style="display:flex;gap:10px;align-items:center"><span class="bdg s1">1</span><h2>انتقل بالخريطة إلى حيّك</h2></div>')
    names = maps.names()
    jump = st.selectbox("اختر حيّك من القائمة لننقل الخريطة إليه", [""] + names,
                        format_func=lambda n: f"حي {n}" if n else "اختر حيّك (اختياري)", key=jump_key)
    ui.md('<p class="hint">حيّك ليس في القائمة؟ لا بأس، حرّك الخريطة وكبّرها بنفسك، أو اضغط زر «أين أنا» في الخريطة (يعمل بدقة أكبر من الجوال).</p>')

    ui.md('<div style="display:flex;gap:10px;align-items:center;margin-top:10px"><span class="bdg s1">2</span><h2>اضغط على بيتك بالضبط</h2></div>'
          '<p class="hint">كبّر الخريطة حتى تظهر الشوارع، ومن زر الطبقات في الأعلى اختر «قمر صناعي (البيوت)» لترى بيتك وتضع الدبوس عليه. '
          'أو اضغط زر «أين أنا» (تحت زرّي التكبير والتصغير) لنضع الدبوس في مكانك.</p>')
    if jump:
        center, zoom = maps.get(jump)["label"], 16
    else:
        center, zoom = (pt or maps.CENTER), (None if pt else 12)
    with st.container(key=f"mapwrap-{key}"):
        st_folium(maps.spot_map(center, pt, hood=jump or found, zoom=zoom, label="بيتك", follow_point=not jump),
                  key=f"{key}-map", height=480, use_container_width=True, returned_objects=["last_clicked", "last_located"])
    if pt:
        where = f"النقطة في حي {ui.esc(found)}" if found else "لم نتعرف على اسم الحي من الخريطة، اكتبه في الأسفل"
        ui.md(f'<p class="hint" style="color:var(--t9);font-weight:700">وضعت الدبوس على بيتك. {where}.</p>')
    else:
        ui.md('<p class="err">لم تضع الدبوس على بيتك بعد.</p>')

    ui.md('<div style="display:flex;gap:10px;align-items:center;margin-top:10px"><span class="bdg s1">3</span><h2>اسم الحي ورقم البيت</h2></div>')
    c1, c2 = st.columns(2)
    hood = c1.text_input("اسم حيّك أو حارتك", max_chars=40, placeholder="مثلاً: قباء", key=hood_key,
                         help="نملؤه لك من الخريطة، ويمكنك كتابته بالاسم الذي تعرفه.")
    home = c2.text_input("رقم البيت أو وصف قصير", max_chars=60, placeholder="مثلاً: شارع 14، بيت 7", key=f"{key}-home")
    ui.md('<div class="note fix"><b>موقع بيتك لا يظهر لأحد</b><p>يرى جيرانك اسمك والمسافة إلى بيتك فقط، ليعرفوا أن الغرض قريب. '
          'ويظهر رقم البيت لمن تتفق معه على التسليم فقط.</p></div>')
    if pt and hood.strip() and home.strip():
        return {"loc": [pt[0], pt[1]], "hood": hood.strip(), "home": home.strip()}
    return None


def need_account(text="لكي تستعير أو تضيف أغراضاً، تحتاج إلى حساب.", key="na"):
    """بطاقة تطلع للضيف بدل الأزرار اللي تحتاج حساب."""
    with st.container(key=f"box-guest-{key}"):
        ui.md(f'<b>سجّل الدخول أو أنشئ حساباً</b><p class="hint">{ui.esc(text)} إنشاء الحساب يستغرق دقيقة: اسمك وكلمة سر، ثم تحدد بيتك على الخريطة.</p>')
        with st.container(horizontal=True):
            if st.button("أنشئ حساباً", type="primary", key=f"{key}-signup"):
                go("auth", auth_tab="signup")
            if st.button("سجّل الدخول", key=f"{key}-login"):
                go("auth", auth_tab="login")


def spot_picker(key, center, max_m=None, zoom=None):
    """نقطة على الخريطة: تضغط على الخريطة أو زر «وين أنا» وينحط الدبوس، ونكتب لك في أي حي.
    قرّب تطلع الشوارع، ومن زر الطبقات اختر «قمر صناعي» تشوف البيوت."""
    # نقرأ آخر ضغطة قبل ما نرسم الخريطة، فالدبوس يطلع على طول بدون st.rerun (اللي كان يسكّر الصندوق أو النافذة)
    p = maps.fresh_point(st.session_state.get(f"{key}-map"), st.session_state.setdefault(f"{key}-seen", {}))
    if p:
        st.session_state[key] = p
    pt = st.session_state.get(key)
    h = maps.which_hood(*pt) if pt else None
    ui.md('<p class="hint">اضغط على الخريطة لتضع الدبوس، أو اضغط زر «أين أنا» لنضعه في مكانك. كبّر الخريطة لتظهر الشوارع، '
          'ومن زر الطبقات في الأعلى اختر «قمر صناعي (البيوت)» لترى البيوت.</p>')
    with st.container(key=f"mapwrap-{key}"):
        st_folium(maps.spot_map(center, pt, hood=h, zoom=None if pt else zoom), key=f"{key}-map", height=440, use_container_width=True,
                  returned_objects=["last_clicked", "last_located"])
    if not pt:
        return None
    if max_m and store.meters(center, pt) > max_m:
        ui.md(f'<p class="err">النقطة بعيدة. اختر مكاناً على بُعد {store.dist_txt(max_m)} أو أقل من بيتك.</p>')
        return None
    ui.md(f'<p class="hint" style="color:var(--t9);font-weight:700">{"النقطة في حي " + ui.esc(h) if h else "حددت النقطة، لكن لم نتعرف على اسم الحي من الخريطة"}</p>')
    return pt


@st.dialog("المكان على الخريطة", width="large")
def view_location(loc, title=""):
    if title:
        ui.md(f"<h3>{ui.esc(title)}</h3>")
    if loc.get("note"):
        ui.md(f"<p><b>{ui.esc(loc['note'])}</b></p>")
    pt = (loc["lat"], loc["lon"])
    st_folium(maps.spot_map(pt, pt, editable=False), key="view-loc-map",
              height=440, use_container_width=True, returned_objects=[])
    st.link_button("افتح في خرائط Google", maps.gmaps(*pt))


def posted_label(it):
    """نص نسبي لوقت النشر إن كان موجوداً؛ لا ننشئ حقلاً زمنياً أو نغيّر بيانات الأغراض."""
    raw = next((it.get(k) for k in ("postedAt", "posted_at", "createdAt", "created_at") if it.get(k)), None)
    if not raw:
        return "وقت النشر غير متاح"
    try:
        posted = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        now = datetime.now().astimezone()
        posted = posted.astimezone(now.tzinfo) if posted.tzinfo else posted.replace(tzinfo=now.tzinfo)
        seconds = max(0, (now - posted).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return "وقت النشر غير متاح"
    minutes = int(seconds // 60)
    if minutes < 1:
        return "الآن"
    if minutes == 1:
        return "قبل دقيقة"
    if minutes == 2:
        return "قبل دقيقتين"
    if minutes < 60:
        return f"قبل {minutes} دقائق" if minutes <= 10 else f"قبل {minutes} دقيقة"
    hours = minutes // 60
    if hours == 1:
        return "قبل ساعة"
    if hours == 2:
        return "قبل ساعتين"
    if hours < 24:
        return f"قبل {hours} ساعات" if hours <= 10 else f"قبل {hours} ساعة"
    days = hours // 24
    if days == 1:
        return "قبل يوم"
    if days == 2:
        return "قبل يومين"
    return f"قبل {days} أيام" if days <= 10 else f"قبل {days} يوماً"


def item_card(it, prefix="g"):
    """بطاقة الغرض: صورة، اسمه ووقت نشره؛ الحالة تظهر فوق الصورة عند عدم الإتاحة."""
    from core import orgs
    d, u = db(), me()
    badge = orgs.badge_html(store.user(d, it["owner"])) if it["owner"] != u["id"] else ""
    if not badge and it.get("aud", "all") != "all":
        badge = f'<span class="pill wo">{store.AUD[it["aud"]]}</span>'
    foot = f'<div class="cfoot">{badge}</div>' if badge else ""
    with st.container(key=f"card-{prefix}-{it['id']}"):
        ui.md(f'<div class="card-in"><div class="pic">{ui.pic(it)}{ui.card_status(d, it)}'
              f'</div><div class="cb"><h3>{ui.esc(it["name"])}</h3>'
              f'<p class="posted"><svg class="clock-icon" viewBox="0 0 24 24" aria-hidden="true">'
              f'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>'
              f'<span>{ui.esc(posted_label(it))}</span></p>{foot}</div></div>')
        if st.button(f"افتح {it['name']}", key=f"open-{prefix}-{it['id']}"):
            go("item", item=it["id"])


def grid(items, cols=4, prefix="g"):
    for i in range(0, len(items), cols):
        cs = st.columns(cols, gap="medium")
        for c, it in zip(cs, items[i:i + cols]):
            with c:
                item_card(it, prefix)
