"""الحوافز (النقاط والأوسمة وأفضل الجيران) والاقتراحات الخاصة «مقترح لك».

النقاط والأوسمة تنحسب كل مرة من البيانات نفسها (الأغراض والطلبات والتقييمات)،
فما فيه عدّاد محفوظ ممكن يختلف عن الواقع.
الاهتمامات تنحفظ في حساب المستخدم بس (user["interests"])، وما تطلع لأحد غيره.
"""
from core import store

# ---------- النقاط ----------
OFFER_PTS = 10    # لكل غرض تعرضه لجيرانك
LEND_PTS = 20     # لكل استعارة كاملة: سلّفت الغرض ورجع لك
ONTIME_PTS = 10   # للمستعير: لكل غرض رجّعه في وقته
RATING_PTS = 5    # لكل تقييم 4 أو 5 وصلك
GOOD_RATING = 4   # أقل تقييم ينحسب «تقييم حلو»
GRACE_DAYS = 1    # يوم سماح: المعير ممكن يأكد الإرجاع بعد الموعد بيوم
TOP_N = 5         # كم جار يطلع في «أفضل الجيران»

# ---------- الأوسمة ----------
# مرتبة من الأعلى للأقل، وأول وسام محقق هو «أعلى وسام» اللي يطلع في القائمة.
BADGES = [
    {"key": "gold", "name": "جار ذهبي", "need": ("lends", 10), "desc": "أعار أغراضه 10 مرات ورجعت إليه",
     "how": "أعِر أغراضك 10 مرات وتعود إليك"},
    {"key": "kind", "name": "جار كريم", "need": ("lends", 3), "desc": "أعار أغراضه 3 مرات ورجعت إليه",
     "how": "أعِر أغراضك 3 مرات وتعود إليك"},
    {"key": "loyal", "name": "مستعير ملتزم", "need": ("ontime", 3), "desc": "أرجع 3 أغراض في موعدها",
     "how": "أرجع 3 أغراض استعرتها في موعدها"},
    {"key": "first", "name": "أول عرض", "need": ("offers", 1), "desc": "عرض أول غرض لجيرانه",
     "how": "أضف أول غرض تعيره"},
    {"key": "new", "name": "جار جديد", "need": None, "desc": "انضم إلى استعارة", "how": "أنشئ حساباً"},
]

# ---------- الاهتمامات ----------
NEED_WEIGHT = 3        # طلبك في «اطلب بدون حرج» يحسب كأنك تصفحت التصنيف 3 مرات
MAX_INTEREST_CATS = 8  # أقصى عدد تصنيفات نحفظها
MAX_VIEWS_PER_CAT = 30  # سقف لكل تصنيف عشان ما يطغى تصنيف واحد


def _blank():
    return {"offers": 0, "lends": 0, "ontime": 0, "good": 0}


def all_stats(db) -> dict:
    """إحصائيات كل المستخدمين بمرور واحد على البيانات: {uid: {offers, lends, ontime, good, points}}."""
    s = {u["id"]: _blank() for u in db["users"]}
    owner_of = {}
    for it in db["items"]:
        owner_of[it["id"]] = it["owner"]
        if it["owner"] in s:
            s[it["owner"]]["offers"] += 1
    for r in db["reqs"]:
        if r.get("status") != "returned":
            continue
        lender = owner_of.get(r["item"])
        if lender in s:
            s[lender]["lends"] += 1
        if r["borrower"] in s and on_time(r):
            s[r["borrower"]]["ontime"] += 1
    for x in db.get("ratings", []):
        if x.get("to") in s and x.get("s", 0) >= GOOD_RATING:
            s[x["to"]]["good"] += 1
    for v in s.values():
        v["points"] = points_of(v)
    return s


def on_time(r) -> bool:
    """رجع الغرض في موعده (مع يوم سماح لتأكيد المعير)."""
    if r.get("status") != "returned" or not r.get("returnedOn") or not r.get("due"):
        return False
    return store.diff(r["returnedOn"], r["due"]) <= GRACE_DAYS


def points_of(st) -> int:
    return st["offers"] * OFFER_PTS + st["lends"] * LEND_PTS + st["ontime"] * ONTIME_PTS + st["good"] * RATING_PTS


def stats(db, uid) -> dict:
    return all_stats(db).get(uid) or {**_blank(), "points": 0}


def points(db, uid) -> int:
    return stats(db, uid)["points"]


def badge_list(st) -> list:
    """كل الأوسمة مع: محقق ولا لا، وكم باقي. st من stats()."""
    out = []
    for b in BADGES:
        if b["need"] is None:
            have, goal = 1, 1
        else:
            field, goal = b["need"]
            have = min(st[field], goal)
        out.append({**b, "earned": have >= goal, "have": have, "goal": goal})
    return out


def badges(db, uid) -> list:
    """الأوسمة اللي حققها المستخدم: [(الاسم، الوصف)]."""
    return [(b["name"], b["desc"]) for b in badge_list(stats(db, uid)) if b["earned"]]


def top_badge(st):
    return next((b["name"] for b in badge_list(st) if b["earned"]), None)


def _shown_to(db, viewer, u) -> bool:
    """مين يطلع في قائمة أفضل الجيران: جار حولك، ما أخفى نفسه، والجارة اللي مفعّلة «نساء فقط» ما تطلع إلا للنساء."""
    if u.get("noRank"):
        return False
    if u["id"] != viewer.get("id"):
        if not store.same_hood(db, viewer, u["id"]):
            return False
        if u.get("g") == "f" and u.get("womenOnly") and (viewer.get("guest") or viewer.get("g") != "f"):
            return False
    return bool(u.get("loc"))


def ranking(db, viewer) -> list:
    """كل جيران المشاهد مرتبين بالنقاط: [{"id", "name", "points", "badge", "rank"}]. بالاسم بس، بدون موقع أو رقم بيت."""
    s = all_stats(db)
    rows = [{"id": u["id"], "name": u["name"], "points": s[u["id"]]["points"], "badge": top_badge(s[u["id"]])}
            for u in db["users"] if not u.get("demo") and _shown_to(db, viewer, u) and s[u["id"]]["points"] > 0]
    rows.sort(key=lambda r: (-r["points"], r["name"]))
    for n, r in enumerate(rows, 1):
        r["rank"] = n
    return rows


def leaderboard(db, viewer, n=TOP_N) -> list:
    return ranking(db, viewer)[:n]


# ---------- الاقتراحات الخاصة ----------
def _real(db, uid):
    return next((u for u in db["users"] if u["id"] == uid), None) if uid else None


def record_view(db, uid, cat) -> bool:
    """يزيد اهتمام المستخدم بالتصنيف لما يفتح غرض منه. يرجّع True إذا تغيّر شي (يحتاج حفظ)."""
    u = _real(db, uid)
    if not u or u.get("noRecs") or cat not in store.CATS:
        return False
    ints = u.get("interests") if isinstance(u.get("interests"), dict) else {}
    ints[cat] = min(MAX_VIEWS_PER_CAT, ints.get(cat, 0) + 1)
    if len(ints) > MAX_INTEREST_CATS:  # نشيل الأقل اهتماماً (غير اللي توه فتحه)
        drop = min((k for k in ints if k != cat), key=lambda k: ints[k])
        ints.pop(drop)
    u["interests"] = ints
    return True


def clear_interests(db, uid):
    u = _real(db, uid)
    if u:
        u["interests"] = {}


def interest_scores(db, uid) -> dict:
    """درجة الاهتمام لكل تصنيف: من التصفح + طلباتك في «اطلب بدون حرج»."""
    u = _real(db, uid)
    if not u or u.get("noRecs"):
        return {}
    sc = {k: v for k, v in (u.get("interests") or {}).items() if k in store.CATS and v > 0}
    for nd in db.get("needs", []):
        if nd.get("by") == uid and nd.get("cat") in store.CATS:
            sc[nd["cat"]] = sc.get(nd["cat"], 0) + NEED_WEIGHT
    return sc


def recommend(db, viewer, k=6) -> list:
    """أغراض متاحة يشوفها المشاهد، مو له، وحوله، مرتبة بالاهتمام ثم الأقرب. للضيف أو بدون اهتمامات: فاضية."""
    if not viewer or viewer.get("guest"):
        return []
    sc = interest_scores(db, viewer["id"])
    if not sc:
        return []
    mine_open = {r["item"] for r in db["reqs"] if r["borrower"] == viewer["id"] and store.ongoing(r)}
    cands = [it for it in db["items"] if it["owner"] != viewer["id"] and sc.get(it["cat"])
             and it["id"] not in mine_open and not store.busy(db, it["id"]) and store.can_see(db, viewer, it)]
    cands.sort(key=lambda it: (-sc[it["cat"]], store.dist(db, viewer, it["owner"]) or 0))
    return cands[:k]
