"""صور الحسابات (الأفتار): رسمة تلقائية لكل حساب (رجل بغترة، امرأة بشيلة، منشأة)، أو صورة يرفعها صاحب الحساب.

كل رسمة لها نسختين: فاتحة وغامقة. الاثنتين تنرسم في الصفحة، والـCSS يعرض وحدة حسب الوضع
(html[data-theme="dark"])، فتتبدل على طول مع الوضع بدون إعادة تحميل.

الاستخدام:
    avatars.inject()                 # مرة وحدة في الصفحة (CSS)
    avatars.html(user, size=40)      # دائرة الأفتار مع الحلقة اللامعة

الخصوصية: صورة المرأة المرفوعة تطلع للنساء ولها هي بس. الرجال والمنشآت والضيوف يشوفون أفتارها التلقائي.
صور الرجال والمنشآت تطلع للكل. القاعدة كلها في can_see_photo().

رسومات جاهزة (اختياري): لو حطيت صور في assets/avatars/ (man-light.png ... org-dark.png) تاخذ مكان
الرسمة المرسومة بالكود لنفس النوع والوضع. اللي ما له ملف يبقى على الرسمة الحالية. التفاصيل في assets/avatars/README.md.
"""
import base64
import html as _html
import io
from functools import lru_cache
from pathlib import Path

from core import store

MIN, MAX = 28, 120
MAX_BYTES = 3 * 1024 * 1024  # أكبر حجم للصورة المرفوعة
SIDE = 256  # مقاس الصورة بعد القص
TYPES = ["png", "jpg", "jpeg", "webp"]

# ---------- الألوان ----------
# light: ألوان النهار. dark: خلفية أغمق، والرسمة بحدود فيروزية تلمع.
PAL = {
    "l": {"skin": "#eab996", "skin2": "#d9a07b", "ink": "#2a1361", "cheek": "#f08d7e", "white": "#ffffff", "fold": "#e3ddf6",
          "agal": "#1d0d47", "beard": "#3b2a33", "thobe": "#ffffff", "thobe2": "#ddd6f3", "abaya": "#2a1361",
          "hijab": "#5d37c8", "hijab2": "#4a27ad", "trim": "#57e3d8", "line": "none", "lw": "0",
          "b1": "#4f29b7", "b2": "#3d1f99", "col": "#ffffff", "door": "#57e3d8", "step": "#d9d0f5", "win": "#ece7fc"},
    "d": {"skin": "#e2ae8b", "skin2": "#c78f6c", "ink": "#1a0b45", "cheek": "#e0786b", "white": "#efeafe", "fold": "#c9bff0",
          "agal": "#0e0630", "beard": "#2a1c26", "thobe": "#e9e4fb", "thobe2": "#b9addf", "abaya": "#120838",
          "hijab": "#6a45d6", "hijab2": "#5330bd", "trim": "#7df0e7", "line": "#57e3d8", "lw": "1.3",
          "b1": "#6a45d6", "b2": "#4f29b7", "col": "#efeafe", "door": "#57e3d8", "step": "#3a2490", "win": "#2a1361"},
}


def _o(p):
    """حدود الرسمة: في الوضع الغامق خط فيروزي رفيع (يلمع مع الظل في CSS)، وفي الفاتح بدون."""
    return f'stroke="{p["line"]}" stroke-width="{p["lw"]}" stroke-linejoin="round"'


def _face(p, y=52):
    return (f'<circle cx="43.5" cy="{y + 6}" r="3.2" fill="{p["cheek"]}" opacity=".35"/><circle cx="56.5" cy="{y + 6}" r="3.2" fill="{p["cheek"]}" opacity=".35"/>'
            f'<ellipse cx="45" cy="{y}" rx="1.9" ry="2.3" fill="{p["ink"]}"/><ellipse cx="55" cy="{y}" rx="1.9" ry="2.3" fill="{p["ink"]}"/>'
            f'<circle cx="45.6" cy="{y - .8}" r=".6" fill="#fff"/><circle cx="55.6" cy="{y - .8}" r=".6" fill="#fff"/>')


def _man(p):
    o = _o(p)
    return (
        # الثوب
        f'<path d="M12 104C14 82 30 74 50 74S86 82 88 104Z" fill="{p["thobe"]}" {o}/>'
        f'<path d="M45 75.5 50 81.5 55 75.5" fill="none" stroke="{p["thobe2"]}" stroke-width="1.6" stroke-linecap="round"/>'
        f'<circle cx="50" cy="88" r="1.3" fill="{p["thobe2"]}"/>'
        # الغترة من ورا (تنسدل على الكتوف)
        f'<path d="M22 96C19 70 24 44 32 32 39 22 61 22 68 32 76 44 81 70 78 96 72 90 66 82 63 70H37C34 82 28 90 22 96Z" fill="{p["white"]}" {o}/>'
        f'<path d="M30 60C29 72 27 82 24 90M70 60C71 72 73 82 76 90" fill="none" stroke="{p["fold"]}" stroke-width="1.5" stroke-linecap="round"/>'
        # الرقبة والوجه
        f'<path d="M44.5 64h11v8a5.5 5.5 0 0 1-11 0Z" fill="{p["skin2"]}"/>'
        f'<ellipse cx="50" cy="53" rx="13" ry="15" fill="{p["skin"]}"/>'
        # اللحية والشنب
        f'<path d="M37.5 54C37.5 66 43.5 70.5 50 70.5S62.5 66 62.5 54C61 61 57 64.5 50 64.5S39 61 37.5 54Z" fill="{p["beard"]}"/>'
        f'<path d="M44 59.4C46.5 57.6 49 58.3 50 59 51 58.3 53.5 57.6 56 59.4 53.5 60.4 46.5 60.4 44 59.4Z" fill="{p["beard"]}"/>'
        f'<path d="M46.8 62.2Q50 64.2 53.2 62.2" fill="none" stroke="#fff" stroke-width="1.3" stroke-linecap="round" opacity=".9"/>'
        + _face(p, 51) +
        f'<path d="M42 46.6q3-1.6 6 0M52 46.6q3-1.6 6 0" fill="none" stroke="{p["beard"]}" stroke-width="1.4" stroke-linecap="round"/>'
        # طرف الغترة فوق الجبهة
        f'<path d="M34 49C33 35 41 28.5 50 28.5S67 35 66 49C63 42.5 57 40 50 40S37 42.5 34 49Z" fill="{p["white"]}" {o}/>'
        f'<path d="M40 41.5Q50 37 60 41.5" fill="none" stroke="{p["fold"]}" stroke-width="1.2" stroke-linecap="round"/>'
        # العقال
        f'<path d="M33.5 35.5C40 28 60 28 66.5 35.5" fill="none" stroke="{p["agal"]}" stroke-width="3.6" stroke-linecap="round"/>'
        f'<path d="M35.5 30.6C42 24 58 24 64.5 30.6" fill="none" stroke="{p["agal"]}" stroke-width="3.2" stroke-linecap="round"/>'
    )


def _woman(p):
    o = _o(p)
    return (
        # العباية
        f'<path d="M12 104C14 82 30 74 50 74S86 82 88 104Z" fill="{p["abaya"]}" {o}/>'
        # الشيلة من ورا
        f'<path d="M25 100C19 74 22 46 31 33 38 23 62 23 69 33 78 46 81 74 75 100 69 90 61 83 50 83S31 90 25 100Z" fill="{p["hijab"]}" {o}/>'
        # الوجه
        f'<ellipse cx="50" cy="53" rx="12.5" ry="14.5" fill="{p["skin"]}"/>'
        + _face(p, 51) +
        f'<path d="M42.5 46.4q3-1.4 5.6 0M51.9 46.4q3-1.4 5.6 0" fill="none" stroke="{p["ink"]}" stroke-width="1.2" stroke-linecap="round" opacity=".75"/>'
        f'<path d="M46.4 60.2Q50 63.2 53.6 60.2" fill="none" stroke="#b5475a" stroke-width="1.5" stroke-linecap="round"/>'
        # إطار الشيلة حول الوجه، واللفة تحت الذقن
        f'<path d="M50 35.5C40 35.5 35 43 35.5 54 36 64 42 70.5 50 70.5S64 64 64.5 54C65 43 60 35.5 50 35.5Z" fill="none" stroke="{p["trim"]}" stroke-width="1.6" opacity=".9"/>'
        f'<path d="M35.6 57C37 71 43 76 50 76S63 71 64.4 57C66 72 60 84 50 84S34 72 35.6 57Z" fill="{p["hijab"]}" {o}/>'
        f'<path d="M50 30C40.5 30 35 36 34 46 39 39 44 37 50 37S61 39 66 46C65 36 59.5 30 50 30Z" fill="{p["hijab2"]}"/>'
        f'<path d="M61 79C66 86 66 94 61 104" fill="none" stroke="{p["hijab2"]}" stroke-width="2" stroke-linecap="round"/>'
    )


def _org(p):
    o = _o(p)
    cols = "".join(f'<rect x="{x}" y="50" width="6" height="24" rx="1.5" fill="{p["col"]}" {o}/>' for x in (29, 39.5, 54.5, 65))
    return (
        f'<path d="M24 46 50 28 76 46Z" fill="{p["b1"]}" {o}/>'
        f'<circle cx="50" cy="40" r="3.6" fill="{p["door"]}"/>'
        f'<rect x="24" y="45.5" width="52" height="5.5" rx="1.2" fill="{p["b2"]}" {o}/>'
        + cols +
        f'<path d="M45.5 74V61a4.5 4.5 0 0 1 9 0v13Z" fill="{p["door"]}"/>'
        f'<rect x="21" y="74" width="58" height="5" rx="1.2" fill="{p["b2"]}" {o}/>'
        f'<rect x="17" y="79" width="66" height="5" rx="1.2" fill="{p["step"]}" {o}/>'
        # مربع فيروزي صغير مثل شعار «استعارة»
        f'<rect x="70" y="24" width="8" height="8" rx="1.6" fill="{p["door"]}"/><rect x="80" y="32" width="5" height="5" rx="1" fill="{p["b1"]}"/>'
    )


DRAW = {"m": _man, "f": _woman, "o": _org}
# تكبير الرسمة داخل الدائرة: الوجه يكون أوضح في المقاسات الصغيرة
ZOOM = {"m": "translate(50 62) scale(1.2) translate(-50 -58)", "f": "translate(50 62) scale(1.2) translate(-50 -58)",
        "o": "translate(50 52) scale(1.08) translate(-50 -54)"}


def kind(user) -> str:
    """نوع الرسمة: o للمنشأة (والحساب الرسمي)، f للمرأة، m لغيرهم."""
    u = user or {}
    if u.get("kind") == "org" or u.get("g") == "o":
        return "o"
    try:
        from core import orgs
        if orgs.is_official(u):
            return "o"
    except Exception:  # ما نخلي الأفتار يطيّح الصفحة
        pass
    return "f" if u.get("g") == "f" else "m"


@lru_cache(maxsize=8)
def svg(k: str, mode: str) -> str:
    """رسمة جاهزة (k: m/f/o، mode: l/d)."""
    p = PAL[mode]
    return (f'<svg class="ava-{mode}" viewBox="0 0 100 100" aria-hidden="true" focusable="false" '
            f'xmlns="http://www.w3.org/2000/svg"><g transform="{ZOOM.get(k, "")}">{DRAW.get(k, _man)(p)}</g></svg>')


@lru_cache(maxsize=256)
def _photo_uri(name):
    data = store.get_photo(name)
    return "data:image/jpeg;base64," + base64.b64encode(data).decode() if data else None


def _viewer():
    """اللي يشوف الصفحة الحين (أو ضيف لو ما فيه جلسة، مثلاً في سكربت)."""
    try:
        from core.session import me
        return me()
    except Exception:
        return dict(store.GUEST)


def can_see_photo(owner, viewer) -> bool:
    """هل يشوف viewer صورة owner المرفوعة؟
    صورة المرأة (مو منشأة) تطلع لها هي وللنساء بس. صور الرجال والمنشآت تطلع للكل."""
    o, v = owner or {}, viewer or {}
    if not o.get("avatar"):
        return False
    if o.get("g") != "f" or kind(o) == "o":
        return True
    if o.get("id") and v.get("id") == o.get("id"):
        return True
    return v.get("g") == "f" and not v.get("guest") and kind(v) != "o"


def photo_uri(user, viewer=None):
    """رابط الصورة المرفوعة، أو None إذا ما فيه صورة (أو انحذف ملفها، أو ما يحق لـviewer يشوفها).
    viewer=None: المستخدم الحالي (session.me())."""
    if not can_see_photo(user, _viewer() if viewer is None else viewer):
        return None
    name = (user or {}).get("avatar")
    if not name or not isinstance(name, str):
        return None
    try:
        return _photo_uri(name)
    except Exception:
        return None


# ---------- رسومات جاهزة من assets/avatars ----------
ART_DIR = Path(__file__).resolve().parent.parent / "assets" / "avatars"
ART_NAMES = {"m": "man", "f": "woman", "o": "org"}
ART_MODES = {"l": "light", "d": "dark"}
ART_SIDE = 240  # نصغّر الملف لهذا المقاس (أكبر أفتار 120، والجوال يعرضه بدقة مضاعفة)


@lru_cache(maxsize=1)
def art() -> dict:
    """الملفات الموجودة في assets/avatars، تنقرا مرة وحدة وتنحفظ data URI صغير: {(k, mode): uri}.
    ملف ناقص أو خربان ينتجاهل وتبقى الرسمة الحالية."""
    out = {}
    for k, kn in ART_NAMES.items():
        for m, mn in ART_MODES.items():
            f = ART_DIR / f"{kn}-{mn}.png"
            if not f.is_file():
                continue
            try:
                from PIL import Image, ImageOps
                im = Image.open(f)
                im = im.convert("RGBA")
                im = ImageOps.fit(im, (ART_SIDE, ART_SIDE), Image.Resampling.LANCZOS, centering=(0.5, 0.5))
                buf = io.BytesIO()
                try:
                    im.save(buf, "WEBP", quality=88, method=6)
                    mime = "image/webp"
                except Exception:  # Pillow بدون WEBP
                    buf = io.BytesIO()
                    im.save(buf, "PNG", optimize=True)
                    mime = "image/png"
                out[(k, m)] = f"data:{mime};base64," + base64.b64encode(buf.getvalue()).decode()
            except Exception:
                continue
    return out


def _art_css() -> str:
    """الصور الجاهزة تنكتب مرة وحدة في الـCSS (خلفية لكلاس)، فما تتكرر في كل أفتار بالصفحة."""
    return "".join(f'.ava-in .ava-art-{k}{m}{{background-image:url("{uri}")}}' for (k, m), uri in art().items())


def _default(k: str) -> str:
    """الأفتار التلقائي بنسختيه: صورة جاهزة لو موجودة، وإلا الرسمة."""
    a = art()
    return "".join(f'<i class="ava-{m} ava-art ava-art-{k}{m}"></i>' if (k, m) in a else svg(k, m) for m in ("l", "d"))


def html(user, size=40, ring=True, label=None, src=None, viewer=None) -> str:
    """دائرة الأفتار: صورة الحساب إذا رفع وحدة (ويحق لـviewer يشوفها)، وإلا الأفتار التلقائي (فاتح وغامق).
    ring: الحلقة اللامعة اللي تدور. src: لعرض صورة معيّنة (مثلاً معاينة قبل الحفظ لصاحب الحساب).
    viewer: اللي يشوف الصفحة؛ None يعني المستخدم الحالي (session.me())."""
    u = user or {}
    s = max(MIN, min(MAX, int(size or 40)))
    rw = 2 if s < 44 else 3 if s < 80 else 4
    name = label if label is not None else u.get("name") or ""
    uri = src or photo_uri(u, viewer)
    if uri:
        inner = f'<img src="{uri}" alt="" loading="lazy" decoding="async">'
        cls = "ava-ph"
    else:
        k = kind(u)
        inner = _default(k)
        cls = f"ava-{k}"
    aria = f' role="img" aria-label="{_html.escape(str(name))}"' if name else ' aria-hidden="true"'
    ring_html = '<i class="ava-ring"></i>' if ring else ""
    if s < 44:
        cls += " sm"  # المقاسات الصغيرة: نقرّب الرسمة الجاهزة عشان الوجه يبان
    return (f'<span class="ava {cls}{"" if ring else " noring"}" style="--s:{s}px;--rw:{rw}px"{aria}>'
            f'<span class="ava-clip">{ring_html}<span class="ava-in">{inner}</span></span></span>')


# ---------- رفع الصورة ----------
def process(data: bytes) -> bytes:
    """يقص الصورة مربع من النص، ويصغّرها لـ256، ويضغطها JPEG. يرمي ValueError بسبب واضح لو فيها مشكلة."""
    if not data:
        raise ValueError("ما وصلت الصورة. جرّب مرة ثانية.")
    if len(data) > MAX_BYTES:
        raise ValueError("الصورة كبيرة. اختر صورة أقل من 3 ميقا.")
    from PIL import Image, ImageOps
    try:
        im = Image.open(io.BytesIO(data))
        if im.format not in ("PNG", "JPEG", "WEBP", "MPO"):
            raise ValueError("الصيغة مو مدعومة. ارفع صورة PNG أو JPG أو WEBP.")
        im = ImageOps.exif_transpose(im)  # صور الجوال تنعرض بنفس اتجاهها
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, "#ffffff")
            bg.paste(im, mask=im.getchannel("A"))
            im = bg
        else:
            im = im.convert("RGB")
    except ValueError:
        raise
    except Exception:
        raise ValueError("ما قدرنا نفتح الصورة. جرّب صورة ثانية.")
    w, h = im.size
    if min(w, h) < 32:
        raise ValueError("الصورة صغيرة مرة. اختر صورة أوضح.")
    im = ImageOps.fit(im, (SIDE, SIDE), Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=84, optimize=True, progressive=True)
    return buf.getvalue()


def set_photo(db, uid, data: bytes):
    """يحفظ صورة جديدة للحساب. يرجّع سبب الخطأ أو None. (الحفظ في القاعدة على اللي يناديها: store.save أو commit)."""
    u = next((x for x in db["users"] if x["id"] == uid), None)
    if not u:
        return "الحساب مو موجود."
    try:
        out = process(data)
    except ValueError as e:
        return str(e)
    name = store.new_id("a") + ".jpg"
    store.put_photo(name, out)
    u["avatar"] = name
    return None


def clear_photo(db, uid) -> bool:
    """يرجّع الحساب للأفتار التلقائي. يرجّع True إذا تغيّر شي."""
    u = next((x for x in db["users"] if x["id"] == uid), None)
    if not u or not u.get("avatar"):
        return False
    u.pop("avatar", None)
    return True


def preview_uri(data: bytes) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(data).decode()


# ---------- CSS ----------
DARK = ':is(html[data-theme="dark"],html.ist-dark)'

CSS = """
.ava{--s:40px;--rw:2px;position:relative;display:inline-block;flex:none;width:var(--s);height:var(--s);border-radius:50%;vertical-align:middle;
 box-shadow:0 0 0 1px rgba(79,41,183,.08),0 6px 16px -7px rgba(79,41,183,.6),0 0 14px -5px rgba(87,227,216,.65);
 transition:transform .28s cubic-bezier(.2,.8,.2,1.2);-webkit-tap-highlight-color:transparent;line-height:0}
.ava-clip{position:absolute;inset:0;border-radius:50%;overflow:hidden;clip-path:circle(50% at 50% 50%);padding:var(--rw);isolation:isolate;background:#fff}
.ava-ring{position:absolute;inset:-30%;z-index:0;display:block;will-change:transform;
 background:conic-gradient(from 0deg,#4f29b7 0deg,#7b5ae0 70deg,#57e3d8 140deg,#ffffff 175deg,#57e3d8 205deg,#7b5ae0 270deg,#4f29b7 360deg);
 animation:ava-spin 7s linear infinite}
.ava-in{position:relative;z-index:1;display:block;width:100%;height:100%;border-radius:50%;overflow:hidden;
 background:radial-gradient(circle at 32% 24%,#ffffff 0%,#f1edff 38%,#dcd3f7 100%)}
.ava-o .ava-in{background:radial-gradient(circle at 32% 24%,#ffffff 0%,#e9fbf9 40%,#cdeeea 100%)}
.ava-in svg,.ava-in img{display:block;width:100%;height:100%;object-fit:cover}
.ava-in .ava-art{display:block;width:100%;height:100%;background:center/cover no-repeat}
.ava.sm .ava-in .ava-art{background-size:135%;background-position:50% 28%}
.ava-in .ava-d{display:none}
.ava.noring{box-shadow:0 0 0 1.5px var(--l200,#d9d0f5),0 3px 10px -6px rgba(79,41,183,.5)}
.ava.noring .ava-clip{padding:0}
@keyframes ava-spin{to{transform:rotate(360deg)}}
@media (hover:hover){.ava:hover{transform:scale(1.07)}.ava:hover .ava-ring{animation-duration:1.6s}}
.ava:active,[class*="st-key-bc-"]:active .ava,.st-key-topme:active .ava{transform:scale(1.07)}
.ava:active .ava-ring,[class*="st-key-bc-"]:active .ava-ring,.st-key-topme:active .ava-ring{animation-duration:1.6s}
DARK .ava{box-shadow:0 0 0 1px rgba(87,227,216,.22),0 8px 20px -8px rgba(0,0,0,.8),0 0 18px -4px rgba(87,227,216,.55)}
DARK .ava-clip{background:#160935}
DARK .ava-in{background:radial-gradient(circle at 32% 24%,#4a2aa6 0%,#2a1361 52%,#140733 100%)}
DARK .ava-o .ava-in{background:radial-gradient(circle at 32% 24%,#1f5f6a 0%,#1a2a5c 50%,#120836 100%)}
DARK .ava-in .ava-l{display:none}
DARK .ava-in .ava-d{display:block;filter:drop-shadow(0 0 1.5px rgba(87,227,216,.85))}
DARK .ava-in .ava-art.ava-d{filter:none}
DARK .ava-ring{background:conic-gradient(from 0deg,#6a45d6 0deg,#9b7cf2 70deg,#57e3d8 140deg,#e9fffd 175deg,#57e3d8 205deg,#9b7cf2 270deg,#6a45d6 360deg)}
DARK .ava.noring{box-shadow:0 0 0 1.5px rgba(87,227,216,.35)}
@media (prefers-reduced-motion:reduce){.ava,.ava *{animation:none!important;transition:none!important}.ava:hover,.ava:active{transform:none!important}}

/* رأس صفحة «حسابي» */
.prof .ava{margin-inline-end:4px}
/* المحادثات: الأفتار وصورة الغرض الصغيرة فوقه */
.avstack{position:relative;width:52px;height:52px;display:grid;place-items:center}
.avstack .avit{position:absolute;inset-inline-start:-4px;bottom:-4px;width:24px;height:24px;border-radius:7px;overflow:hidden;background:var(--tint,#ece7fc);
 box-shadow:0 0 0 2px #fff;display:grid;place-items:center;z-index:2}
.avstack .avit img{width:100%;height:100%;object-fit:cover}.avstack .avit svg{width:70%;height:auto}
DARK .avstack .avit{box-shadow:0 0 0 2px #1a0b45}
.bc.thc{grid-template-columns:52px minmax(0,1fr) auto;background:#fff;border-radius:12px;box-shadow:var(--sh);padding:12px 14px;align-items:center}
DARK .bc.thc{background:rgba(255,255,255,.05);box-shadow:0 0 0 1px rgba(255,255,255,.08)}
.ava-msg{display:flex;align-items:flex-end;gap:8px;align-self:flex-end;max-width:86%}
.ava-msg .msg{max-width:none;align-self:auto;min-width:0}
.ava-msg .ava-gap{width:28px;flex:none}
@media(max-width:640px){.ava-msg{max-width:94%}}
/* صاحب الغرض في صفحة الغرض */
.ownerb{display:flex;align-items:center;gap:12px;padding:12px 14px;border-radius:16px;background:var(--l50,#f6f3ff);box-shadow:0 0 0 1px var(--hair,rgba(42,19,97,.08))}
.ownerb b{display:block;color:var(--ink);font-size:16px;line-height:1.3}
.ownerb .meta{font-size:13px}
DARK .ownerb{background:rgba(255,255,255,.04);box-shadow:0 0 0 1px rgba(255,255,255,.08)}
/* أفضل الجيران */
.lname{display:inline-flex;align-items:center;gap:10px;vertical-align:middle}
/* إعدادات الحساب */
.avprev{display:flex;align-items:center;gap:16px;flex-wrap:wrap}
.avprev .hint{margin:0}
/* الشريط العلوي: الأفتار والاسم، والضغط يفتح «حسابي» */
.st-key-topme{position:relative;width:auto!important;flex:none!important;gap:0!important;border-radius:999px;padding:3px 4px 3px 12px;
 transition:background .2s ease}
.st-key-topme .topme{display:flex;align-items:center;gap:8px;color:var(--l100,#ece7fc);font-size:14px;font-weight:700;white-space:nowrap}
.st-key-topme .topme-n{max-width:16ch;overflow:hidden;text-overflow:ellipsis}
.st-key-topme [data-testid="stElementContainer"]{width:auto!important}
@media (hover:hover){.st-key-topme:hover{background:rgba(255,255,255,.1)}}
.st-key-topme [data-testid="stElementContainer"]:has(.stButton){position:absolute!important;inset:0;z-index:3;width:100%!important;height:100%}
.st-key-topme .stButton,.st-key-topme .stButton button{width:100%!important;height:100%!important;min-height:0!important;opacity:0}
@media(max-width:640px){.st-key-topme .topme-n{display:none}.st-key-topme{padding:2px}}
""".replace("DARK", DARK)


def inject():
    """CSS الأفتار (style واحد). ينادى مرة وحدة مع ui.inject()."""
    import streamlit as st
    css = "\n".join(line for line in CSS.splitlines() if line.strip())  # سطر فاضي يقطع الـstyle في Markdown
    css += "\n" + _art_css()
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
