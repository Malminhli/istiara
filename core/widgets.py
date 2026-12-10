"""أزرار التنقل والتبديل: سريعة وخفيفة، بأزرار Streamlit العادية وشكل فخم من CSS (core/ui.py).

- seg():   مفتاح تبديل (مثل «الأغراض / لوحة الحالة»).
- chips(): أنواع الأغراض، كل نوع بأيقونته ولونه، وتنسحب يمين ويسار في الجوال.
- nav():   شريط الصفحات فوق، بأيقونات وعدد غير المقروء.

ليش أزرار عادية؟ المكوّنات الجاهزة تنرسم في iframe وتعيد تشغيل الصفحة مرة زيادة مع كل ضغطة، فالموقع يثقل.
هنا الضغطة تغيّر الاختيار في on_click قبل ما تنرسم الصفحة، فتنرسم الصفحة الجديدة مرة وحدة بس.
"""
import streamlit as st

# الاختيار ينحفظ في هالمفتاح من session_state (نفس اللي تقراه الصفحات)
STATE = {"period": "period", "auth": "auth_tab", "mine": "mine_tab", "view": "view", "cat": "cat"}

# أيقونات Material (مدمجة في Streamlit، فما تحتاج تحميل شي زيادة)
CAT_ICON = {
    "all": "grid_view", "tools": "handyman", "ladders": "stairs", "medical": "medical_services", "study": "backpack",
    "office": "print", "books": "menu_book", "electronics": "laptop", "kitchen": "soup_kitchen", "events": "celebration",
    "camping": "camping", "travel": "luggage", "kids": "toys", "sports": "sports_soccer", "garden": "yard",
    "cleaning": "cleaning_services", "car": "directions_car", "other": "inventory_2",
}

NAV_ICON = {
    "items": "grid_view", "needs": "campaign", "mine": "sync_alt", "chats": "forum",
    "mizan": "savings", "alerts": "notifications", "me": "account_circle",
}


def _icon(name):
    return f":material/{name}:" if name else None


# ---------- حفظ الاختيار في الرابط ----------
def _url(key, keys, current):
    """الاختيار ينحفظ في الرابط (?cat=tools)، فلو حدّث الصفحة يرجع نفس الفلتر.
    يرجع القيمة من الرابط مرة وحدة بس: أول ما ينرسم الزر في الصفحة اللي انفتح عليها الموقع."""
    done = st.session_state.setdefault("_wg_url", set())
    q = st.query_params.get(key)
    if key not in done:
        done.add(key)
        boot = st.session_state.get("_boot_page")
        if boot and boot == st.session_state.get("page") and q in keys and q != current:
            return q
    default = keys[0] if keys else None
    if current == default or current not in keys:
        if q is not None and current == default:
            del st.query_params[key]
    elif q != current:
        st.query_params[key] = current
    return None


def _pick(key, val, default):
    """on_click: نغيّر الاختيار قبل ما تنرسم الصفحة، فما نحتاج إعادة تشغيل ثانية."""
    st.session_state[STATE.get(key, key)] = val
    if val == default:
        st.query_params.pop(key, None)
    else:
        st.query_params[key] = val


def _buttons(prefix, key, options, current, icons=None):
    keys = [v for v, _ in options]
    restored = _url(key, keys, current)
    if restored:
        st.session_state[STATE.get(key, key)] = restored
        current = restored
    for val, label in options:
        st.button(label, key=f"{prefix}{key}-{val}", type="primary" if val == current else "secondary",
                  icon=_icon((icons or {}).get(val)), on_click=_pick, args=(key, val, keys[0]))
    return restored


# ---------- مفتاح التبديل ----------
def seg(options, current, key):
    """يرجّع المفتاح اللي رجع من الرابط أول مرة (إن وجد)، وغير كذا None: الضغطة نفسها تغيّر الاختيار في on_click."""
    with st.container(key=f"seg{key}", horizontal=True):
        return _buttons("seg", key, options, current)


# ---------- الأنواع ----------
def chips(options, current, key):
    with st.container(key=f"chips{key}", horizontal=True):
        return _buttons("chip", key, options, current, CAT_ICON)


# ---------- الشريط العلوي ----------
def _go(page):
    st.session_state.page = page
    st.query_params["p"] = page


def nav(tabs, current, badges=None):
    """الشريط العلوي. tabs = [(key, label)]، badges = {key: عدد}. الضغطة تنقلك في on_click، فيرجّع None دايم."""
    badges = badges or {}
    for k, lab in tabs:
        n = badges.get(k) or 0
        label = f"{lab} ({n if n < 100 else '99+'})" if n else lab
        st.button(label, key=("navon-" if k == current else "nav-") + k, type="tertiary",
                  icon=_icon(NAV_ICON.get(k)), on_click=_go, args=(k,))
    return None
