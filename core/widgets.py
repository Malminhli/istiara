"""أزرار التنقل والتبديل: سريعة وخفيفة، بأزرار Streamlit العادية وشكل فخم من CSS (core/ui.py).

- seg():   مفتاح تبديل (مثل «الأغراض / لوحة الحالة»).
- chips(): أنواع الأغراض، كل نوع بأيقونته ولونه، وتنسحب يمين ويسار في الجوال.
- nav():   شريط الصفحات القديم فوق (ما عاد مستخدم: التنقل صار في القائمة الجانبية core/sidebar.py).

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
    "items": "grid_view", "needs": "volunteer_activism", "mine": "sync_alt", "chats": "forum",
    "mizan": "savings", "alerts": "notifications", "me": "account_circle",
}


def _icon(name):
    return f":material/{name}:" if name else None


# ---------- الاختيار والرابط ----------
# الاختيار ينحفظ في session_state بس. الرابط (?cat=tools) يكتبه core.session.sync_url() في آخر الدورة،
# ويرجع منه core.session.from_url() أول ما ينفتح الموقع ومع زر الرجوع في المتصفح.
def _pick(key, val, default):
    """on_click: نغيّر الاختيار قبل ما تنرسم الصفحة، فما نحتاج إعادة تشغيل ثانية."""
    st.session_state[STATE.get(key, key)] = val


def _buttons(prefix, key, options, current, icons=None):
    keys = [v for v, _ in options]
    for val, label in options:
        st.button(label, key=f"{prefix}{key}-{val}", type="primary" if val == current else "secondary",
                  icon=_icon((icons or {}).get(val)), on_click=_pick, args=(key, val, keys[0]))
    return None


# ---------- مفتاح التبديل ----------
def seg(options, current, key):
    """يرجّع None دايم: الضغطة نفسها تغيّر الاختيار في on_click (الصفحات القديمة تتعامل مع القيمة لو رجعت شي)."""
    with st.container(key=f"seg{key}", horizontal=True):
        return _buttons("seg", key, options, current)


# ---------- الأنواع ----------
def chips(options, current, key):
    with st.container(key=f"chips{key}", horizontal=True):
        return _buttons("chip", key, options, current, CAT_ICON)


# ---------- الشريط العلوي ----------
def _go(page):
    """on_click للتبويب: الرابط الجديد ينكتب في آخر الدورة، فيصير خطوة في تاريخ المتصفح."""
    st.session_state.page = page


def nav(tabs, current, badges=None):
    """الشريط العلوي. tabs = [(key, label)]، badges = {key: عدد}. الضغطة تنقلك في on_click، فيرجّع None دايم."""
    badges = badges or {}
    for k, lab in tabs:
        n = badges.get(k) or 0
        label = f"{lab} ({n if n < 100 else '99+'})" if n else lab
        st.button(label, key=("navon-" if k == current else "nav-") + k, type="tertiary",
                  icon=_icon(NAV_ICON.get(k)), on_click=_go, args=(k,))
    return None
