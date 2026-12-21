"""قاعدة بيانات «استعارة»: الحسابات والمسافة ومنطق الطلبات.

البيانات تنحفظ في قاعدة بيانات Postgres إذا فيه رابط (DATABASE_URL في أسرار Streamlit)،
وإذا ما فيه (مثلاً وأنت تشغّله على جهازك) تنحفظ في ملف data/db.json.
"""
import functools
import hashlib
import json
import threading
import math
import os
import re
import secrets
import random
import tempfile
import time
import uuid
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA / "db.json"
UPLOADS = DATA / "uploads"
UPLOADS.mkdir(parents=True, exist_ok=True)

CATS = {
    "tools": {"n": "عدة وأدوات"},
    "ladders": {"n": "سلالم"},
    "medical": {"n": "أغراض طبية"},
    "study": {"n": "مستلزمات دراسية"},
    "office": {"n": "أدوات مكتبية"},
    "books": {"n": "كتب"},
    "electronics": {"n": "أجهزة إلكترونية"},
    "kitchen": {"n": "أدوات المطبخ"},
    "events": {"n": "مناسبات وضيافة"},
    "camping": {"n": "تخييم ورحلات"},
    "travel": {"n": "سفر"},
    "kids": {"n": "أطفال"},
    "sports": {"n": "رياضة"},
    "garden": {"n": "الحديقة والزراعة"},
    "cleaning": {"n": "تنظيف"},
    "car": {"n": "السيارة"},
    "other": {"n": "أخرى"},
}
ANS = {"buy": "سأشتري واحداً", "rent": "سأستأجره", "skip": "سأستغني عنه"}
# حالات قيمة الضمان: ما تندفع وقت الاستلام، تندفع بس لو الغرض ما رجع سليم (المفاتيح نفسها للبيانات القديمة)
COLL = {"held": "لا تُدفع إلا إذا لم يرجع الغرض سليماً", "returned": "لم تُدفع، رجع الغرض سليماً", "transferred": "مستحقة لصاحب الغرض"}
PLACES = {"door": "عند بيت المعير", "mosque": "مسجد الحي", "shop": "بقالة الحي", "pin": "نقطة على الخريطة"}
AUD = {"all": "للجميع", "women": "للنساء فقط", "men": "للرجال فقط"}
STATUS = {
    "pending": "بانتظار الموافقة", "approved": "محجوز، ينتظر التسليم", "active": "تم التسليم",
    "returning": "بانتظار تأكيد الإرجاع", "returned": "أُرجع", "rejected": "اعتذار",
    "cancelled": "ملغى", "lost": "لم يُرجع",
}
RADIUS = 3000  # قديم: كان الجار = اللي ساكن حولك 3 كم. الحين الجار = اللي ساكن في نفس حيّك بالضبط (same_hood)، والرقم باقي لملفات المراجعة
SESSION_DAYS = 30
GUEST = {"id": "", "name": "ضيف", "g": "x", "guest": True, "hood": None, "loc": None}


# ---------- التواريخ ----------
def today() -> date:
    return date.today()


def add_days(n: int, base: str | None = None) -> str:
    d = date.fromisoformat(base) if base else today()
    return (d + timedelta(days=n)).isoformat()


def diff(a: str, b: str) -> int:
    return (date.fromisoformat(a) - date.fromisoformat(b)).days


MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
DAYS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]


def fmt_short(s: str) -> str:
    d = date.fromisoformat(s)
    return f"{d.day} {MONTHS[d.month - 1]}"


def fmt_long(s: str) -> str:
    d = date.fromisoformat(s)
    return f"{DAYS[d.weekday()]} {d.day} {MONTHS[d.month - 1]}"


def day_txt(n: int) -> str:
    if n == 1:
        return "يوم واحد"
    if n == 2:
        return "يومين"
    return f"{n} أيام" if n <= 10 else f"{n} يوماً"


def gen_code() -> str:
    return str(random.randint(1000, 9999))


def new_id(prefix: str) -> str:
    return prefix + uuid.uuid4().hex[:8]


# ---------- قاعدة فاضية ----------
def empty() -> dict:
    return {"v": 3, "users": [], "items": [], "reqs": [], "needs": [], "ratings": [],
            "msgs": [], "read": {}, "invites": [], "sessions": {}}


# ---------- القراءة والكتابة ----------
class Conflict(Exception):
    """شخص ثاني حفظ تغييرات بنفس اللحظة. نعيد تحميل البيانات ونخلي المستخدم يحاول مرة ثانية بدل ما نمسح تعديله."""


_DB = {"url": None, "engine": None, "tables": None}


def configure(url: str | None):
    """يحدد وين تنحفظ البيانات: رابط Postgres، أو None للملف."""
    if url and url.startswith(("postgres://", "postgresql://")):
        url = "postgresql+psycopg://" + url.split("://", 1)[1]
    if url != _DB["url"]:
        _DB.update(url=url, engine=None, tables=None)


def _sql():
    """يفتح الاتصال بقاعدة البيانات مرة وحدة، وينشئ الجداول إذا ما كانت موجودة."""
    if _DB["engine"] is None:
        import sqlalchemy as sa
        # prepare_threshold=None: يخلي الاتصال يشتغل مع Connection pooling حق Neon
        eng = sa.create_engine(_DB["url"], pool_pre_ping=True, pool_recycle=240, connect_args={"prepare_threshold": None})
        md = sa.MetaData()
        state = sa.Table("istiara_state", md, sa.Column("id", sa.Integer, primary_key=True),
                         sa.Column("data", sa.Text, nullable=False), sa.Column("version", sa.Integer, nullable=False))
        photos = sa.Table("istiara_photos", md, sa.Column("name", sa.String(64), primary_key=True),
                          sa.Column("data", sa.LargeBinary, nullable=False))
        md.create_all(eng)
        _DB.update(engine=eng, tables=(state, photos))
    return _DB["engine"], _DB["tables"]


# نسخة من البيانات في ذاكرة السيرفر: كل الحفظ يمر من هنا، فما نحتاج نجيبها من قاعدة البيانات مع كل ضغطة.
# نتأكد منها من القاعدة كل CACHE_SECONDS ثانية (لو أحد عدّل من مكان ثاني)، والحفظ نفسه محمي برقم النسخة (Conflict).
# نتحقق من نسخة Postgres بسرعة حتى تظهر إضافات المستخدمين والمنتجات في Admin
# خلال دورة التحديث الحي (كل 4 ثوانٍ) بدل الانتظار لعشرين ثانية.
CACHE_SECONDS = 3
_CACHE = {"ver": None, "text": None, "at": 0.0}
_LOCK = threading.Lock()


def _remember(text, ver):
    with _LOCK:
        _CACHE.update(ver=ver, text=text, at=time.monotonic())


def forget_cache():
    with _LOCK:
        _CACHE.update(ver=None, text=None, at=0.0)


def load() -> dict:
    if _DB["url"]:
        with _LOCK:
            text, ver, at = _CACHE["text"], _CACHE["ver"], _CACHE["at"]
        if text is None or time.monotonic() - at > CACHE_SECONDS:
            import sqlalchemy as sa
            eng, (state, _) = _sql()
            with eng.begin() as c:
                row = c.execute(sa.select(state.c.data, state.c.version).where(state.c.id == 1)).first()
                if row is None:
                    c.execute(sa.insert(state).values(id=1, data=json.dumps(empty(), ensure_ascii=False), version=1))
                    row = (json.dumps(empty()), 1)
            text, ver = row[0], row[1]
            _remember(text, ver)
        data = json.loads(text)  # نسخة جديدة لكل تشغيل، فالتعديلات اللي ما انحفظت ما تأثر على غيرها
        data["_ver"] = ver
        return data
    if DB_PATH.exists():
        try:
            data = json.loads(DB_PATH.read_text(encoding="utf-8"))
            if data.get("v") == 3:
                return data
        except (OSError, json.JSONDecodeError):
            pass
    data = empty()
    save(data)
    return data


def version():
    """رقم نسخة البيانات، رخيص: من ذاكرة السيرفر إذا جديدة، وإلا سؤال صغير لقاعدة البيانات (الرقم بس، مو البيانات).
    نستخدمه عشان الصفحة تتحدث لحالها لما أحد يضيف غرض أو يرسل طلب."""
    if _DB["url"]:
        with _LOCK:
            ver, at = _CACHE["ver"], _CACHE["at"]
        if ver is not None and time.monotonic() - at <= CACHE_SECONDS:
            return ver
        import sqlalchemy as sa
        eng, (state, _) = _sql()
        with eng.begin() as c:
            v = c.execute(sa.select(state.c.version).where(state.c.id == 1)).scalar()
        if v != ver:
            forget_cache()  # تغيّرت من مكان ثاني: التحميل الجاي يجيب الجديد
        else:
            with _LOCK:
                _CACHE["at"] = time.monotonic()
        return v
    try:
        return DB_PATH.stat().st_mtime_ns
    except OSError:
        return 0


def save(db: dict) -> None:
    payload = {k: v for k, v in db.items() if k != "_ver"}
    if _DB["url"]:
        import sqlalchemy as sa
        eng, (state, _) = _sql()
        ver = db.get("_ver", 0)
        text = json.dumps(payload, ensure_ascii=False)
        with eng.begin() as c:
            res = c.execute(sa.update(state).where(state.c.id == 1, state.c.version == ver)
                            .values(data=text, version=ver + 1))
        if res.rowcount != 1:
            forget_cache()  # أحد ثاني حفظ قبلنا: المرة الجاية نجيب الجديد من القاعدة
            raise Conflict()
        db["_ver"] = ver + 1
        _remember(text, ver + 1)
        return
    fd, tmp = tempfile.mkstemp(dir=DATA, suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    os.replace(tmp, DB_PATH)


def put_photo(name: str, data: bytes) -> None:
    if _DB["url"]:
        import sqlalchemy as sa
        eng, (_, photos) = _sql()
        with eng.begin() as c:
            c.execute(sa.insert(photos).values(name=name, data=data))
        return
    (UPLOADS / name).write_bytes(data)


def get_photo(name: str) -> bytes | None:
    if _DB["url"]:
        import sqlalchemy as sa
        eng, (_, photos) = _sql()
        with eng.connect() as c:
            return c.execute(sa.select(photos.c.data).where(photos.c.name == name)).scalar()
    p = UPLOADS / name
    return p.read_bytes() if p.exists() else None


# ---------- الحسابات ----------
def deposit(value: int) -> int:
    """مبلغ الضمان المقترح: ربع قيمة الغرض تقريباً، مقرّب لأقرب 50 ريال."""
    return max(50, int(round(value * 0.25 / 50.0)) * 50)


def _hash(pw: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 120_000).hex()


def norm_username(x: str) -> str:
    return x.strip().lower()


def create_user(db, name: str, username: str, pw: str, g: str):
    """ينشئ حساب جديد. يرجّع (رقم المستخدم، None) أو (None، سبب الخطأ)."""
    name, uname = name.strip(), norm_username(username)
    if len(name) < 2:
        return None, "اكتب اسمك."
    if not re.fullmatch(r"[a-z0-9_.]{3,20}", uname):
        return None, "اسم الدخول من 3 إلى 20 حرفاً إنجليزياً أو رقماً، بدون مسافات."
    if any(u.get("user") == uname for u in db["users"]):
        return None, "اسم الدخول مستخدم. اختر اسماً آخر."
    if len(pw) < 6:
        return None, "يجب أن تكون كلمة السر 6 خانات أو أكثر."
    if g not in ("m", "f"):
        return None, "اختر: رجل أو امرأة."
    salt = secrets.token_hex(16)
    uid = new_id("u")
    db["users"].append({"id": uid, "name": name, "g": g, "user": uname, "salt": salt, "pw": _hash(pw, salt),
                        "home": "", "hood": None, "loc": None, "verified": None, "simple": False,
                        "womenOnly": False, "joined": today().isoformat()})
    return uid, None


def check_login(db, username: str, pw: str):
    uname = norm_username(username)
    u = next((x for x in db["users"] if x.get("user") == uname), None)
    if u and secrets.compare_digest(u["pw"], _hash(pw, u["salt"])):
        return u["id"]
    return None


def new_session(db, uid: str) -> str:
    token = secrets.token_urlsafe(24)
    db.setdefault("sessions", {})[token] = {"uid": uid, "exp": time.time() + SESSION_DAYS * 86400}
    return token


def session_uid(db, token):
    """مين صاحب رمز الجلسة، إذا الرمز صحيح وما انتهى."""
    s = db.get("sessions", {}).get(token) if token else None
    if isinstance(s, dict) and s.get("exp", 0) > time.time():
        return s["uid"]
    return None


def end_session(db, token):
    db.get("sessions", {}).pop(token, None)


# ---------- المسافة والمكان ----------
def loc_of(db, viewer, uid):
    u = user(db, uid)
    if u.get("demo") and viewer and viewer.get("loc") and viewer.get("id") != uid:
        # حسابات العرض التجريبية (core/demo.py): تطلع قريبة من أي أحد يتصفح، عشان الكل يشوف أغراضها
        dn, de = u.get("demo_off", (300, 200))
        la, lo = viewer["loc"]
        return la + dn / 111320, lo + de / (111320 * math.cos(math.radians(la)))
    return tuple(u["loc"]) if u.get("loc") else None


def hood_of(db, viewer, uid=None):
    """اسم حي المستخدم (أو الشخص اللي رقمه uid): نفس الحي اللي نفرز عليه الأغراض، عشان المعروض والفرز ما يختلفون."""
    u = viewer if uid is None else user(db, uid)
    if (u or {}).get("demo"):
        return (u or {}).get("hood") or ""
    return area_name(u)


def my_loc(db, viewer):
    return tuple(viewer["loc"]) if viewer.get("loc") else None


def meters(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(h))


def dist(db, viewer, uid):
    """كم متر بينك وبين بيت الشخص."""
    a, b = my_loc(db, viewer), loc_of(db, viewer, uid)
    return meters(a, b) if a and b else None


def far(db, viewer, uid):
    """نص «كم يبعد» جاهز للعرض، أو None إذا ما نعرف. للضيف تقريبي لأنه من وسط الحي مو من بيته."""
    m = dist(db, viewer, uid)
    if m is None:
        return None
    return ("تقريباً " if viewer.get("guest") else "") + dist_txt(m)


def dist_txt(m) -> str:
    if m is None:
        return "غير معروف"
    if m < 1000:
        return f"{max(10, int(round(m / 10.0)) * 10)} متر"
    return f"{m / 1000:.1f} كم".replace(".0 ", " ")


# ---------- الوصول ----------
def user(db, uid):
    return next((u for u in db["users"] if u["id"] == uid), {"id": "", "name": "جار", "g": "m", "hood": None, "loc": None})


def item(db, iid):
    return next((x for x in db["items"] if x["id"] == iid), None)


def req(db, rid):
    return next((x for x in db["reqs"] if x["id"] == rid), None)


def avg_rating(db, uid):
    a = [r["s"] for r in db["ratings"] if r["to"] == uid]
    return round(sum(a) / len(a), 1) if a else None


def rate_txt(db, uid):
    a = avg_rating(db, uid)
    return f"تقييمه {a} من 5" if a else "بدون تقييم"


def ongoing(r):
    return r["status"] in ("pending", "approved", "active", "returning")


def busy(db, iid):
    return next((r for r in db["reqs"] if r["item"] == iid and r["status"] in ("approved", "active", "returning")), None)


def late(r) -> int:
    return diff(today().isoformat(), r["due"]) if r["status"] == "active" else 0


def _norm_hood(h) -> str:
    """نوحّد كتابة اسم الحي: بدون «حي» في أوله، والهمزات والتاء المربوطة والألف المقصورة بشكل واحد."""
    h = re.sub(r"\s+", " ", str(h or "")).strip()
    h = re.sub(r"^حي\s+", "", h)
    return h.translate(str.maketrans("أإآةى", "اااهي"))


@functools.lru_cache(maxsize=4096)
def _hood_at(lat, lon):
    """اسم الحي الرسمي للنقطة: الحي اللي داخل حدوده، وإذا النقطة برا كل الحدود فأقرب حي لها (لين 4 كم)."""
    from core import maps  # هنا مو فوق: maps يستورد folium، وما نحتاجه إلا هنا
    h = maps.which_hood(lat, lon)
    if h:
        return h
    best, bm = None, 4000
    for dd in maps.districts():
        if dd["name"] == maps.HARAM:
            continue
        m = meters((lat, lon), dd["label"])
        if m < bm:
            best, bm = dd["name"], m
    return best


@functools.lru_cache(maxsize=1)
def _official_names():
    from core import maps
    return {_norm_hood(n): n for n in maps.names()}


def area_name(u) -> str:
    """اسم حي الشخص الرسمي (للعرض والمقارنة). الضيف: الحي اللي اختاره من القائمة.
    المسجّل: من حدود الأحياء حسب موقع بيته. وإذا ما فيه موقع: الاسم اللي كتبه."""
    u = u or {}
    if u.get("guest") and _norm_hood(u.get("hood")) in _official_names():
        return _official_names()[_norm_hood(u.get("hood"))]
    loc = u.get("loc")
    if loc:
        h = _hood_at(round(loc[0], 5), round(loc[1], 5))
        if h:
            return h
    return str(u.get("hood") or "").strip()


def area_of(db, u) -> str:
    return _norm_hood(area_name(u))


def same_hood(db, me, other_id):
    """جارك = ساكن في نفس حيّك بالضبط (حسب حدود الأحياء). حسابات العرض التجريبية تظهر للكل.
    إذا ما قدرنا نعرف حي أحد الطرفين، ما نعرض (بدل ما نعرض أغراض من أحياء ثانية)."""
    if other_id == me.get("id"):
        return True
    o = user(db, other_id)
    if o.get("demo"):
        return True
    a, b = area_of(db, me), area_of(db, o)
    return bool(a) and a == b


def can_see(db, me, it) -> bool:
    """مين يشوف الغرض: صاحبه يحدد (للكل، للنساء، للرجال)، والمرأة اللي مفعّلة «نساء فقط» تشوف أغراض النساء بس."""
    # الأرشفة/الحذف الإداري يخفي الغرض من القوائم ومن الرابط المباشر فورًا.
    if it.get("archived"):
        return False
    if it["owner"] == me["id"]:
        return True
    if not same_hood(db, me, it["owner"]):
        return False
    owner, aud = user(db, it["owner"]), it.get("aud", "all")
    if me.get("guest"):
        return aud == "all"
    if aud == "women" and me["g"] != "f":
        return False
    if aud == "men" and me["g"] != "m":
        return False
    if me["g"] == "f" and me.get("womenOnly") and owner["g"] not in ("f", "o"):
        return False
    return True


def can_see_need(db, me, n) -> bool:
    if n["by"] == me["id"]:
        return True
    if not same_hood(db, me, n["by"]):
        return False
    by = user(db, n["by"])
    if me.get("guest"):
        return not n.get("women")
    if n.get("women") and me["g"] != "f":
        return False
    if me["g"] == "f" and me.get("womenOnly") and by["g"] not in ("f", "o"):
        return False
    return True


def status_of(db, iid) -> str:
    b = busy(db, iid)
    if not b:
        return "free"
    return "reserved" if b["status"] == "approved" else "out"


# ---------- المحادثة ----------
def tkey(iid, a, b):
    x, y = sorted([a, b])
    return f"{iid}-{x}-{y}"


def tparse(k):
    i, a, b = k.split("-")
    return i, a, b


def my_threads(db, uid):
    ks = []
    for m in db["msgs"]:
        _, a, b = tparse(m["t"])
        if uid in (a, b) and m["t"] not in ks:
            ks.append(m["t"])
    return ks


def unread_in(db, k, uid):
    seen = db["read"].get(uid, {}).get(k, 0)
    return sum(1 for m in db["msgs"] if m["t"] == k and m["from"] != uid and m["at"] > seen)


def unread_all(db, uid):
    return sum(unread_in(db, k, uid) for k in my_threads(db, uid))


def mark_read(db, k, uid):
    db["read"].setdefault(uid, {})[k] = time.time()


def send_msg(db, k, uid, text="", item_id=None, loc=None):
    db["msgs"].append({"id": new_id("m"), "t": k, "from": uid, "text": text, "item": item_id, "loc": loc, "at": time.time()})
    mark_read(db, k, uid)


# ---------- الميزان ----------
def worth(i) -> int:
    """قيمة الغرض للميزان: القيمة التقريبية في الأغراض القديمة، وإلا قيمة الضمان (أقرب رقم لسعر الغرض)، وإلا صفر."""
    return int(i.get("value") or i.get("dep") or 0)


def mizan(db, period="all"):
    """عدّاد التوفير: نحسب قيمة الغرض (worth) بس لو المستعير قال إنه كان بيشتريه."""
    t = today().isoformat()
    rs = [r for r in db["reqs"] if r["status"] == "returned" and r.get("answer")
          and (period == "all" or diff(t, r["returnedOn"]) <= 30)]
    c = {"buy": 0, "rent": 0, "skip": 0}
    by, sar, fsar = {}, 0, 0
    for r in rs:
        i = item(db, r["item"])
        if not i:
            continue
        c[r["answer"]] += 1
        b = by.setdefault(i["cat"], {"n": 0, "buy": 0, "sar": 0})
        b["n"] += 1
        w = worth(i)
        fsar += w
        if r["answer"] == "buy":
            b["buy"] += 1
            b["sar"] += w
            sar += w
    return {"total": len(rs), **c, "sar": sar, "fsar": fsar, "by": by}


# ---------- التنبيهات ----------
def notes(db, me):
    uid, out = me["id"], []
    for k in my_threads(db, uid):
        n = unread_in(db, k, uid)
        if n:
            i, a, b = tparse(k)
            o = user(db, b if a == uid else a)
            it = item(db, i)
            word = "رسالة جديدة" if n == 1 else "رسالتان جديدتان" if n == 2 else f"{n} رسائل جديدة"
            out.append(("info", f"{word} من {o['name']} عن {it['name'] if it else ''}.", ("chat", k)))
    for r in db["reqs"]:
        i = item(db, r["item"])
        if not i:
            continue
        lend, bor = i["owner"] == uid, r["borrower"] == uid
        if not (lend or bor):
            continue
        o = user(db, r["borrower"] if lend else i["owner"])["name"]
        n, L, dest = i["name"], late(r), ("mine", "b" if bor else "l")
        if r["status"] == "pending" and lend:
            out.append(("info", f"طلب جديد من {o} على {n}.", dest))
        if r["status"] == "approved" and lend:
            out.append(("info", f"رمز تسليم {n} هو {r['code']}. أخبر {o} به عند التسليم.", dest))
        if r["status"] == "approved" and bor:
            out.append(("info", f"{n} جاهز للاستلام من {o} في {PLACES[r['place']]}.", dest))
        if r["status"] == "active" and L > 0:
            out.append(("bad", f"تأخرت {day_txt(L)} في إرجاع {n} إلى {o}." if bor else f"{o} متأخر {day_txt(L)} في إرجاع {n}.", dest))
        if r["status"] == "active" and bor and L == 0:
            out.append(("info", f"موعد إرجاع {n} اليوم.", dest))
        if r["status"] == "active" and bor and L == -1:
            out.append(("info", f"موعد إرجاع {n} غداً.", dest))
        if r["status"] == "returning" and lend:
            out.append(("info", f"{o} يريد إرجاع {n}. أكّد الإرجاع بالرمز.", dest))
        if r["status"] == "returned" and ((bor and not r.get("rb")) or (lend and not r.get("rl"))):
            out.append(("info", f"قيّم {o} على استعارة {n}.", dest))
    my_cats = {i["cat"] for i in db["items"] if i["owner"] == uid}
    for nd in db["needs"]:
        if nd["status"] != "open":
            continue
        if nd["by"] == uid and nd["offers"]:
            out.append(("info", f"وصلتك عروض على حاجتك ({nd.get('name') or CATS[nd['cat']]['n']}): {len(nd['offers'])}.", ("needs", None)))
        if nd["by"] != uid and can_see_need(db, me, nd) and nd["cat"] in my_cats and not any(f["by"] == uid for f in nd["offers"]):
            who = "جارة تحتاج" if user(db, nd["by"])["g"] == "f" else "جار يحتاج"
            out.append(("info", f"{who} {nd.get('name') or CATS[nd['cat']]['n']} {fmt_long(nd['date'])}، وعندك غرض مناسب.", ("needs", None)))
    out.sort(key=lambda x: x[0] != "bad")
    return out
