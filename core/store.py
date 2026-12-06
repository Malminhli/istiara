"""قاعدة بيانات «استعارة»: ملف JSON واحد يتشاركه كل المستخدمين، مع البيانات التجريبية والحسابات ومنطق الطلبات."""
import hashlib
import json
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
    "tools": {"n": "عدة وأدوات", "co2": 25},
    "ladders": {"n": "سلالم", "co2": 35},
    "medical": {"n": "أغراض طبية", "co2": 40},
    "study": {"n": "مستلزمات دراسية", "co2": 15},
    "office": {"n": "أدوات مكتبية", "co2": 15},
    "books": {"n": "كتب", "co2": 10},
    "electronics": {"n": "أجهزة إلكترونية", "co2": 80},
    "kitchen": {"n": "أدوات المطبخ", "co2": 30},
    "events": {"n": "مناسبات وضيافة", "co2": 60},
    "camping": {"n": "كشتة ورحلات", "co2": 45},
    "travel": {"n": "سفر", "co2": 35},
    "kids": {"n": "أطفال", "co2": 70},
    "sports": {"n": "رياضة", "co2": 30},
    "garden": {"n": "الحديقة والزراعة", "co2": 20},
    "cleaning": {"n": "تنظيف", "co2": 20},
    "car": {"n": "السيارة", "co2": 30},
    "other": {"n": "أخرى", "co2": 20},
}
ANS = {"buy": "بشتري واحد", "rent": "بستأجر", "skip": "بستغني"}
COLL = {"held": "عند صاحب الغرض لين يرجع", "returned": "رجع للمستعير كامل", "transferred": "صار لصاحب الغرض"}
PLACES = {"door": "عند بيت المعير", "mosque": "مسجد الحي", "shop": "بقالة الحي", "pin": "نقطة على الخريطة"}
AUD = {"all": "للكل", "women": "للنساء فقط", "men": "للرجال فقط"}
STATUS = {
    "pending": "بانتظار الموافقة", "approved": "محجوز، ينتظر التسليم", "active": "تم التسليم",
    "returning": "بانتظار تأكيد الإرجاع", "returned": "رجع", "rejected": "اعتذار",
    "cancelled": "ملغي", "lost": "ما رجع",
}
CALL_NUM = "0500000000"
RADIUS = 3000  # المتر: تشوف أغراض وحاجات اللي ساكنين حولك بهالمسافة

# الجيران التجريبيين: مكانهم محسوب من مكانك أنت (كم متر شمال وشرق)، عشان يطلعون جيرانك وين ما كان بيتك.
# والزائر والحسابات التجريبية يشوفون الموقع من حي العزيزية.
DEMO_HOOD = "العزيزية"
DEMO_BASE = (24.41474, 39.50755)
GUEST = {"id": "", "name": "ضيف", "g": "x", "guest": True, "hood": DEMO_HOOD}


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
    return f"{n} أيام" if n <= 10 else f"{n} يوم"


def gen_code() -> str:
    return str(random.randint(1000, 9999))


def new_id(prefix: str) -> str:
    return prefix + uuid.uuid4().hex[:8]


# ---------- البيانات التجريبية ----------
def seed() -> dict:
    users = [
        {"id": "u1", "name": "محمد", "g": "m", "home": "شارع 14، بيت 7", "off": (120, -80)},
        {"id": "u2", "name": "سعد العتيبي", "g": "m", "home": "شارع 12، بيت 3", "off": (-260, 310)},
        {"id": "u3", "name": "خالد الشمري", "g": "m", "home": "شارع 14، بيت 19", "off": (430, 150)},
        {"id": "u4", "name": "أبو ناصر", "g": "m", "home": "شارع 9، بيت 2", "simple": True, "off": (-150, -520)},
        {"id": "u5", "name": "نورة الحربي", "g": "f", "home": "شارع 11، بيت 5", "womenOnly": True, "off": (680, -300)},
        {"id": "u6", "name": "أم سلطان", "g": "f", "home": "شارع 9، بيت 8", "womenOnly": True, "off": (-610, 240)},
    ]
    users = [{"simple": False, "womenOnly": False, "hood": DEMO_HOOD, "loc": None, "verified": "demo", "demo": True, **u} for u in users]
    rows = [
        ("i1", "u2", "دريل بوش مع الشاحن", "tools", "دريل لاسلكي مع شاحن وعلبة رؤوس. البطارية تكفي شغل يوم كامل.", 450, True, 3),
        ("i2", "u3", "سلم ألمنيوم 3 متر", "ladders", "سلم قابل للطي، يوصل للسقف العادي. خفيف ويدخل في السيارة.", 380, False, 2),
        ("i3", "u4", "طقم كراسي مناسبات (20 كرسي)", "events", "كراسي بلاستيك قوية مع أغطية قماش بيضاء. تنفع للعزايم والعزاء.", 1400, True, 3),
        ("i4", "u2", "خيمة كشتة 6 أشخاص", "camping", "خيمة مع أوتادها وغطاء أرضي. تنركب في ربع ساعة.", 750, True, 5),
        ("i5", "u1", "طاولة قابلة للطي", "events", "طاولة 180 سم تنطوي لنصين. تشيل بوفيه عزيمة كامل.", 220, False, 4),
        ("i6", "u3", "عربية أطفال قابلة للطي", "kids", "عربية خفيفة تنطوي بيد وحدة. نظيفة ومغسول قماشها.", 900, True, 7),
        ("i7", "u4", "عدة مفكات ومفاتيح", "tools", "شنطة فيها مفكات بأحجام ومفاتيح ربط وزردية.", 180, False, 5),
        ("i8", "u1", "دلال وترامس ضيافة", "events", "دلتين وأربع ترامس وصينية فناجيل.", 300, False, 3),
        ("i9", "u3", "منفاخ هواء للكفرات", "tools", "منفاخ كهربائي يشتغل على ولاعة السيارة مع مقياس ضغط.", 160, False, 2),
        ("i10", "u5", "ماكينة خياطة", "other", "ماكينة خياطة منزلية مع خيوط وإبر وكتيب الاستخدام.", 650, True, 4),
        ("i11", "u6", "كرسي سيارة للأطفال", "kids", "كرسي من الولادة لين 4 سنوات، مع غطاء ينغسل.", 550, False, 7),
        ("i12", "u5", "طقم صحون ضيافة كبير", "kitchen", "صحون وصواني تكفي 30 شخص.", 400, False, 3),
        ("i13", "u4", "كرسي متحرك قابل للطي", "medical", "كرسي متحرك خفيف ينطوي ويدخل شنطة السيارة. مناسب للعمرة والمستشفى.", 1200, True, 14),
        ("i14", "u6", "جهاز قياس ضغط", "medical", "جهاز رقمي للزند مع البطاريات والشنطة.", 180, False, 7),
        ("i15", "u3", "آلة حاسبة علمية", "study", "كاسيو fx-991، تنفع للثانوي والجامعة.", 120, False, 10),
        ("i16", "u2", "طابعة ليزر", "office", "طابعة أبيض وأسود مع ورق A4. تنفع للبحوث والأوراق الرسمية.", 700, True, 3),
        ("i17", "u5", "شنطة سفر كبيرة", "travel", "شنطة 28 إنش بعجلات وقفل أرقام.", 350, False, 14),
        ("i18", "u1", "مكنسة بخار", "cleaning", "تنظّف السجاد والكنب بالبخار. معها رؤوس إضافية.", 600, True, 2),
    ]
    items = [{"id": i, "owner": o, "name": n, "cat": c, "desc": d, "value": v, "coll": co, "dep": deposit(v) if co else 0,
              "maxDays": m, "photo": None, "cleanedOn": None, "aud": "women" if i in ("i10", "i12", "i14") else "all"}
             for i, o, n, c, d, v, co, m in rows]
    by_id = {x["id"]: x for x in items}
    reqs = []
    hist = [("i1", "u3", -48, "buy", "ok"), ("i2", "u1", -44, "buy", "ok"), ("i3", "u2", -40, "skip", "ok"),
            ("i4", "u3", -35, "buy", "ok"), ("i6", "u4", -31, "rent", "ok"), ("i7", "u2", -27, "buy", "ok"),
            ("i5", "u4", -22, "skip", "ok"), ("i9", "u1", -19, "buy", "ok"), ("i3", "u1", -15, "rent", "ok"),
            ("i6", "u2", -12, "buy", "damaged"), ("i2", "u4", -10, "buy", "ok"), ("i10", "u6", -9, "skip", "ok"),
            ("i4", "u4", -8, "skip", "ok"), ("i11", "u5", -7, "buy", "ok"), ("i1", "u4", -6, "buy", "ok")]
    for k, (it, b, d, ans, cond) in enumerate(hist):
        i = by_id[it]
        reqs.append({
            "id": f"h{k}", "item": it, "borrower": b, "status": "returned", "from": add_days(d), "due": add_days(d + 2),
            "returnedOn": add_days(d + 2), "place": "mosque" if k % 3 == 0 else "door", "spot": None,
            "code": gen_code(), "retCode": gen_code(), "answer": ans, "cond": cond, "clean": cond == "ok",
            "cnote": "قماش المظلة فيه شق صغير." if cond == "damaged" else "",
            "out": [f"ph:{i['cat']}:وقت الاستلام:out"] * 2, "in": [f"ph:{i['cat']}:وقت الإرجاع:in"] * 2,
            "coll": ({"desc": f"مبلغ {i['dep']} ريال", "photo": None,
                      "status": "transferred" if cond == "damaged" else "returned"} if i["coll"] else None),
            "rb": True, "rl": True,
        })
        if cond == "ok":
            i["cleanedOn"] = add_days(d + 2)
    base = {"spot": None, "coll": None, "out": [], "in": [], "rb": False, "rl": False}
    reqs += [
        {**base, "id": "r1", "item": "i1", "borrower": "u1", "status": "active", "from": add_days(-4), "due": add_days(-1),
         "place": "door", "code": "6230", "out": ["ph:tools:وقت الاستلام:out"] * 2,
         "coll": {"desc": f"مبلغ {by_id['i1']['dep']} ريال", "photo": None, "status": "held"}},
        {**base, "id": "r2", "item": "i5", "borrower": "u3", "status": "pending", "from": add_days(1), "due": add_days(3), "place": "door"},
        {**base, "id": "r3", "item": "i2", "borrower": "u1", "status": "approved", "from": add_days(0), "due": add_days(1),
         "place": "mosque", "code": "4821"},
        {**base, "id": "r4", "item": "i8", "borrower": "u4", "status": "returning", "from": add_days(-3), "due": add_days(0),
         "place": "door", "code": "1175", "retCode": "3917", "answer": "buy", "clean": True,
         "out": ["ph:events:وقت الاستلام:out"] * 2, "in": ["ph:events:وقت الإرجاع:in"] * 2},
        {**base, "id": "r5", "item": "i3", "borrower": "u3", "status": "active", "from": add_days(-1), "due": add_days(1),
         "place": "mosque", "code": "5508", "out": ["ph:events:وقت الاستلام:out"] * 2,
         "coll": {"desc": f"مبلغ {by_id['i3']['dep']} ريال", "photo": None, "status": "held"}},
        {**base, "id": "r6", "item": "i12", "borrower": "u6", "status": "approved", "from": add_days(1), "due": add_days(3),
         "place": "shop", "code": "2290"},
    ]
    needs = [
        {"id": "n1", "by": "u2", "cat": "ladders", "name": "سلم 2 متر", "date": add_days(3), "note": "أركّب لمبة الحوش.", "offers": [], "status": "open", "women": False},
        {"id": "n2", "by": "u4", "cat": "events", "name": "طاولة قابلة للطي", "date": add_days(2), "note": "عندي عزيمة يوم الجمعة.", "offers": [], "status": "open", "women": False},
        {"id": "n3", "by": "u1", "cat": "camping", "name": "خيمة", "date": add_days(6), "note": "نبي نطلع كشتة الأسبوع الجاي.", "offers": [{"item": "i4", "by": "u2"}], "status": "open", "women": False},
        {"id": "n4", "by": "u6", "cat": "kids", "name": "عربية أطفال خفيفة", "date": add_days(5), "note": "مسافرين عمرة ونحتاجها أسبوع.", "offers": [], "status": "open", "women": True},
        {"id": "n5", "by": "u3", "cat": "study", "name": "لوحة رسم هندسي", "date": add_days(4), "note": "مشروع مادة الرسم الهندسي لولدي.", "offers": [], "status": "open", "women": False},
    ]
    ratings = [{"to": t, "from": f, "s": s} for t, f, s in [
        ("u2", "u1", 5), ("u2", "u3", 5), ("u2", "u4", 4), ("u3", "u1", 4), ("u3", "u2", 5), ("u4", "u3", 5),
        ("u4", "u2", 4), ("u1", "u2", 5), ("u1", "u3", 5), ("u1", "u4", 4), ("u5", "u6", 5), ("u6", "u5", 5)]]
    now, h = time.time(), 3600
    msgs = [
        ("i2-u1-u3", "u3", "حياك يا محمد، السلم جاهز. نتقابل عند مسجد الحي بعد العصر؟", now - 5 * h),
        ("i2-u1-u3", "u1", "تمام، بعد العصر مباشرة.", now - 4.6 * h),
        ("i2-u1-u3", "u3", "أبشر، ولا تنسى تصوّره وقت الاستلام.", now - 4.5 * h),
        ("i1-u1-u2", "u2", "هلا محمد، الدريل للحين عندك؟ أحتاجه بكرة الصبح.", now - 2 * h),
        ("i12-u5-u6", "u5", "الصحون جاهزة، أحطها لك في بقالة الحي بكرة؟", now - 3 * h),
        ("i12-u5-u6", "u6", "الله يجزاك خير، تمام.", now - 2.8 * h),
    ]
    msgs = [{"id": f"m{k}", "t": t, "from": f, "text": x, "item": None, "loc": None, "at": at} for k, (t, f, x, at) in enumerate(msgs)]
    read = {"u3": {"i2-u1-u3": now}, "u5": {"i12-u5-u6": now}, "u6": {"i12-u5-u6": now}}
    return {"v": 2, "users": users, "items": items, "reqs": reqs, "needs": needs, "ratings": ratings,
            "msgs": msgs, "read": read, "invites": [], "sessions": {}}


# ---------- القراءة والكتابة ----------
def load() -> dict:
    if DB_PATH.exists():
        try:
            data = json.loads(DB_PATH.read_text(encoding="utf-8"))
            if data.get("v") == 2:
                return data
        except (OSError, json.JSONDecodeError):
            pass
    data = seed()
    save(data)
    return data


def save(db: dict) -> None:
    fd, tmp = tempfile.mkstemp(dir=DATA, suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=1)
    os.replace(tmp, DB_PATH)


def reset(db: dict | None = None) -> dict:
    """يرجّع البيانات التجريبية، ويخلّي الحسابات الحقيقية (بدون أغراضها وطلباتها)."""
    data = seed()
    if db:
        data["users"] += [u for u in db["users"] if not u.get("demo")]
        data["sessions"] = db.get("sessions", {})
    save(data)
    return data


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
        return None, "اسم الدخول من 3 إلى 20 حرف إنجليزي أو رقم، بدون مسافات."
    if any(u.get("user") == uname for u in db["users"]):
        return None, "اسم الدخول مستخدم. اختر اسم ثاني."
    if len(pw) < 6:
        return None, "كلمة السر لازم تكون 6 خانات أو أكثر."
    if g not in ("m", "f"):
        return None, "اختر رجل أو امرأة."
    salt = secrets.token_hex(16)
    uid = new_id("u")
    db["users"].append({"id": uid, "name": name, "g": g, "user": uname, "salt": salt, "pw": _hash(pw, salt),
                        "home": "", "hood": None, "loc": None, "verified": None, "simple": False,
                        "womenOnly": False, "demo": False, "joined": today().isoformat()})
    return uid, None


def check_login(db, username: str, pw: str):
    uname = norm_username(username)
    u = next((x for x in db["users"] if x.get("user") == uname), None)
    if u and secrets.compare_digest(u["pw"], _hash(pw, u["salt"])):
        return u["id"]
    return None


def new_session(db, uid: str) -> str:
    token = secrets.token_urlsafe(18)
    db.setdefault("sessions", {})[token] = uid
    return token


def session_uid(db, token):
    return db.get("sessions", {}).get(token) if token else None


def end_session(db, token):
    db.get("sessions", {}).pop(token, None)


# ---------- المسافة والمكان ----------
def _offset(base, off):
    n, e = off
    lat = base[0] + n / 110570
    return (lat, base[1] + e / (111320 * math.cos(math.radians(base[0]))))


def base_of(viewer):
    """المكان اللي نحسب منه: بيتك أنت، أو حي العزيزية للزائر والحسابات التجريبية."""
    if viewer and not viewer.get("demo") and not viewer.get("guest") and viewer.get("loc"):
        return tuple(viewer["loc"]), viewer.get("hood") or ""
    return DEMO_BASE, DEMO_HOOD


def loc_of(db, viewer, uid):
    u = user(db, uid)
    if u.get("demo"):
        return _offset(base_of(viewer)[0], u["off"])
    return tuple(u["loc"]) if u.get("loc") else None


def hood_of(db, viewer, uid=None):
    """اسم الحي اللي يطلع: الجيران التجريبيين ياخذون اسم حيّك."""
    if uid is None or uid == (viewer or {}).get("id"):
        return base_of(viewer)[1] if not (viewer or {}).get("loc") else viewer.get("hood") or ""
    u = user(db, uid)
    return base_of(viewer)[1] if u.get("demo") else (u.get("hood") or "")


def my_loc(db, viewer):
    if viewer.get("guest"):
        return DEMO_BASE
    return loc_of(db, viewer, viewer["id"]) or base_of(viewer)[0]


def meters(a, b) -> float:
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371000 * 2 * math.asin(math.sqrt(h))


def dist(db, viewer, uid):
    """كم متر بينك وبين بيت الشخص."""
    other = loc_of(db, viewer, uid)
    return meters(my_loc(db, viewer), other) if other else None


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


def same_hood(db, me, other_id):
    """جارك = ساكن حولك بمسافة RADIUS أو أقل."""
    if other_id == me.get("id"):
        return True
    m = dist(db, me, other_id)
    return m is not None and m <= RADIUS


def can_see(db, me, it) -> bool:
    """مين يشوف الغرض: صاحبه يحدد (للكل، للنساء، للرجال)، والمرأة اللي مفعّلة «نساء فقط» تشوف أغراض النساء بس."""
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
    if me["g"] == "f" and me.get("womenOnly") and owner["g"] != "f":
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
    if me["g"] == "f" and me.get("womenOnly") and by["g"] != "f":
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
def mizan(db, period="all"):
    t = today().isoformat()
    rs = [r for r in db["reqs"] if r["status"] == "returned" and r.get("answer")
          and (period == "all" or diff(t, r["returnedOn"]) <= 30)]
    c = {"buy": 0, "rent": 0, "skip": 0}
    by, sar, co2, fsar, fco2 = {}, 0, 0, 0, 0
    for r in rs:
        i = item(db, r["item"])
        if not i:
            continue
        k = i["cat"]
        c[r["answer"]] += 1
        b = by.setdefault(k, {"n": 0, "buy": 0, "sar": 0, "co2": 0})
        b["n"] += 1
        fsar += i["value"]
        fco2 += CATS[k]["co2"]
        if r["answer"] == "buy":
            b["buy"] += 1
            b["sar"] += i["value"]
            b["co2"] += CATS[k]["co2"]
            sar += i["value"]
            co2 += CATS[k]["co2"]
    return {"total": len(rs), **c, "sar": sar, "co2": co2, "fsar": fsar, "fco2": fco2, "by": by}


# ---------- التنبيهات ----------
def notes(db, me):
    uid, out = me["id"], []
    for k in my_threads(db, uid):
        n = unread_in(db, k, uid)
        if n:
            i, a, b = tparse(k)
            o = user(db, b if a == uid else a)
            it = item(db, i)
            word = "رسالة جديدة" if n == 1 else "رسالتين جديدتين" if n == 2 else f"{n} رسائل جديدة"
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
            out.append(("info", f"رمز تسليم {n} هو {r['code']}. قله لـ{o} وقت التسليم.", dest))
        if r["status"] == "approved" and bor:
            out.append(("info", f"{n} جاهز للاستلام من {o} في {PLACES[r['place']]}.", dest))
        if r["status"] == "active" and L > 0:
            out.append(("bad", f"متأخر {day_txt(L)} على إرجاع {n} لـ{o}." if bor else f"{o} متأخر {day_txt(L)} في إرجاع {n}.", dest))
        if r["status"] == "active" and bor and L == 0:
            out.append(("info", f"موعد إرجاع {n} اليوم.", dest))
        if r["status"] == "active" and bor and L == -1:
            out.append(("info", f"موعد إرجاع {n} بكرة.", dest))
        if r["status"] == "returning" and lend:
            out.append(("info", f"{o} يبي يرجّع {n}. أكّد الإرجاع بالرمز.", dest))
        if r["status"] == "returned" and ((bor and not r.get("rb")) or (lend and not r.get("rl"))):
            out.append(("info", f"قيّم {o} على استعارة {n}.", dest))
    my_cats = {i["cat"] for i in db["items"] if i["owner"] == uid}
    for nd in db["needs"]:
        if nd["status"] != "open":
            continue
        if nd["by"] == uid and nd["offers"]:
            out.append(("info", f"وصلك {len(nd['offers'])} عرض على حاجتك ({nd.get('name') or CATS[nd['cat']]['n']}).", ("needs", None)))
        if nd["by"] != uid and can_see_need(db, me, nd) and nd["cat"] in my_cats and not any(f["by"] == uid for f in nd["offers"]):
            who = "جارة تحتاج" if user(db, nd["by"])["g"] == "f" else "جار يحتاج"
            out.append(("info", f"{who} {nd.get('name') or CATS[nd['cat']]['n']} {fmt_long(nd['date'])}، وعندك غرض مناسب.", ("needs", None)))
    out.sort(key=lambda x: x[0] != "bad")
    return out
