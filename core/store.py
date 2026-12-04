"""قاعدة بيانات «سلّفني»: ملف JSON واحد يتشاركه كل المستخدمين، مع البيانات التجريبية ومنطق الطلبات."""
import json
import os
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
    "events": {"n": "مناسبات وضيافة", "co2": 60},
    "camping": {"n": "كشتة", "co2": 45},
    "kids": {"n": "أطفال", "co2": 70},
    "other": {"n": "أخرى", "co2": 20},
}
ANS = {"buy": "بشتري واحد", "rent": "بستأجر", "skip": "بستغني"}
COLL = {"held": "محجوز عند المعير", "returned": "رجع لصاحبه", "transferred": "انتقل للمعير"}
PLACES = {"door": "عند بيت المعير", "mosque": "مسجد الحي", "shop": "بقالة الحي", "pin": "نقطة على الخريطة"}
AUD = {"all": "للكل", "women": "للنساء فقط", "men": "للرجال فقط"}
STATUS = {
    "pending": "بانتظار الموافقة", "approved": "محجوز، ينتظر التسليم", "active": "تم التسليم",
    "returning": "بانتظار تأكيد الإرجاع", "returned": "رجع", "rejected": "اعتذار",
    "cancelled": "ملغي", "lost": "ما رجع",
}
CALL_NUM = "0500000000"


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
        {"id": "u1", "name": "محمد", "g": "m", "home": "شارع 14، بيت 7"},
        {"id": "u2", "name": "سعد العتيبي", "g": "m", "home": "شارع 12، بيت 3"},
        {"id": "u3", "name": "خالد الشمري", "g": "m", "home": "شارع 14، بيت 19"},
        {"id": "u4", "name": "أبو ناصر", "g": "m", "home": "شارع 9، بيت 2", "simple": True},
        {"id": "u5", "name": "نورة الحربي", "g": "f", "home": "شارع 11، بيت 5", "womenOnly": True},
        {"id": "u6", "name": "أم سلطان", "g": "f", "home": "شارع 9، بيت 8", "womenOnly": True},
    ]
    users = [{"simple": False, "womenOnly": False, "hood": None, "verified": None, **u} for u in users]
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
        ("i12", "u5", "طقم صحون ضيافة كبير", "events", "صحون وصواني تكفي 30 شخص.", 400, False, 3),
    ]
    items = [{"id": i, "owner": o, "name": n, "cat": c, "desc": d, "value": v, "coll": co, "maxDays": m,
              "photo": None, "cleanedOn": None, "aud": "women" if i in ("i10", "i12") else "all"}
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
            "coll": ({"desc": "مبلغ 200 ريال", "photo": "ph:other:صورة الرهن:out",
                      "status": "transferred" if cond == "damaged" else "returned"} if i["coll"] else None),
            "rb": True, "rl": True,
        })
        if cond == "ok":
            i["cleanedOn"] = add_days(d + 2)
    base = {"spot": None, "coll": None, "out": [], "in": [], "rb": False, "rl": False}
    reqs += [
        {**base, "id": "r1", "item": "i1", "borrower": "u1", "status": "active", "from": add_days(-4), "due": add_days(-1),
         "place": "door", "code": "6230", "out": ["ph:tools:وقت الاستلام:out"] * 2,
         "coll": {"desc": "عدة مفكات", "photo": "ph:tools:صورة الرهن:out", "status": "held"}},
        {**base, "id": "r2", "item": "i5", "borrower": "u3", "status": "pending", "from": add_days(1), "due": add_days(3), "place": "door"},
        {**base, "id": "r3", "item": "i2", "borrower": "u1", "status": "approved", "from": add_days(0), "due": add_days(1),
         "place": "mosque", "code": "4821"},
        {**base, "id": "r4", "item": "i8", "borrower": "u4", "status": "returning", "from": add_days(-3), "due": add_days(0),
         "place": "door", "code": "1175", "retCode": "3917", "answer": "buy", "clean": True,
         "out": ["ph:events:وقت الاستلام:out"] * 2, "in": ["ph:events:وقت الإرجاع:in"] * 2},
        {**base, "id": "r5", "item": "i3", "borrower": "u3", "status": "active", "from": add_days(-1), "due": add_days(1),
         "place": "mosque", "code": "5508", "out": ["ph:events:وقت الاستلام:out"] * 2,
         "coll": {"desc": "مبلغ 300 ريال", "photo": "ph:other:صورة الرهن:out", "status": "held"}},
        {**base, "id": "r6", "item": "i12", "borrower": "u6", "status": "approved", "from": add_days(1), "due": add_days(3),
         "place": "shop", "code": "2290"},
    ]
    needs = [
        {"id": "n1", "by": "u2", "cat": "ladders", "date": add_days(3), "note": "أبي سلم أركّب فيه لمبة الحوش.", "offers": [], "status": "open", "women": False},
        {"id": "n2", "by": "u4", "cat": "events", "date": add_days(2), "note": "عندي عزيمة الجمعة وأحتاج طاولة قابلة للطي.", "offers": [], "status": "open", "women": False},
        {"id": "n3", "by": "u1", "cat": "camping", "date": add_days(6), "note": "نبي نطلع كشتة الأسبوع الجاي.", "offers": [{"item": "i4", "by": "u2"}], "status": "open", "women": False},
        {"id": "n4", "by": "u6", "cat": "kids", "date": add_days(5), "note": "أحتاج عربية أطفال خفيفة للعمرة.", "offers": [], "status": "open", "women": True},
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
    return {"v": 1, "users": users, "items": items, "reqs": reqs, "needs": needs, "ratings": ratings,
            "msgs": msgs, "read": read, "invites": []}


# ---------- القراءة والكتابة ----------
def load() -> dict:
    if DB_PATH.exists():
        try:
            data = json.loads(DB_PATH.read_text(encoding="utf-8"))
            if data.get("v") == 1:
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


def reset() -> dict:
    data = seed()
    save(data)
    return data


# ---------- الوصول ----------
def user(db, uid):
    return next((u for u in db["users"] if u["id"] == uid), {"id": "", "name": "جار", "g": "m", "hood": None})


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
    return user(db, other_id).get("hood") == me.get("hood")


def can_see(db, me, it) -> bool:
    """مين يشوف الغرض: صاحبه يحدد (للكل، للنساء، للرجال)، والمرأة اللي مفعّلة «نساء فقط» تشوف أغراض النساء بس."""
    if it["owner"] == me["id"]:
        return True
    if not same_hood(db, me, it["owner"]):
        return False
    owner, aud = user(db, it["owner"]), it.get("aud", "all")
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
            out.append(("info", f"وصلك {len(nd['offers'])} عرض على حاجتك ({CATS[nd['cat']]['n']}).", ("needs", None)))
        if nd["by"] != uid and can_see_need(db, me, nd) and nd["cat"] in my_cats and not any(f["by"] == uid for f in nd["offers"]):
            who = "جارة تحتاج" if user(db, nd["by"])["g"] == "f" else "جار يحتاج"
            out.append(("info", f"{who} {CATS[nd['cat']]['n']} {fmt_long(nd['date'])}، وعندك غرض مناسب.", ("needs", None)))
    out.sort(key=lambda x: x[0] != "bad")
    return out
