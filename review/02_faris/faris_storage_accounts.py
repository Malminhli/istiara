"""
فارس — الحفظ وقاعدة البيانات والحسابات وكلمات السر

كيف تنحفظ بيانات الموقع (Postgres أو ملف)، وكيف نمنع إن شخصين يمسحون تعديل بعض،
وكيف ننشئ الحسابات ونحفظ كلمات السر كبصمة، وكيف تبقى داخل حسابك بالجلسات.

⚠️ نسخة للمراجعة والفهم بس، لا تعدّل عليها.
الكود الحقيقي اللي يشتغل عليه الموقع في core/store.py و core/maps.py، وهذا نفس الكود حرف بحرف مع شرح.
"""

# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 19
# وين تنحفظ البيانات لو ما فيه قاعدة بيانات (وأنت تشغّل الموقع على جهازك):
# مجلد data جنب الكود. Path(__file__) = مكان هالملف، و .parent.parent = نطلع مجلدين لفوق.
# ──────────────────────────────────────────────────────────────────────
DATA = Path(__file__).resolve().parent.parent / "data"


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 20
# ملف البيانات: data/db.json
# ──────────────────────────────────────────────────────────────────────
DB_PATH = DATA / "db.json"


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 21
# مجلد الصور المرفوعة (للتشغيل على الجهاز بس).
# ──────────────────────────────────────────────────────────────────────
UPLOADS = DATA / "uploads"


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 22
# ننشئ المجلد إذا ما كان موجود. exist_ok=True: لا تطلع خطأ لو موجود.
# ──────────────────────────────────────────────────────────────────────
UPLOADS.mkdir(parents=True, exist_ok=True)


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 53
# كم يوم يبقى المستخدم داخل حسابه بدون ما يسجّل دخول مرة ثانية.
# ──────────────────────────────────────────────────────────────────────
SESSION_DAYS = 30


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 97
# يصنع رقم مميز لأي شي جديد (مستخدم، غرض، طلب...).
# uuid4 يعطي رقم عشوائي طويل، ناخذ أول 8 خانات منه ونحط قبلها حرف يبين النوع، مثل u3f9a1b2c للمستخدم.
# ──────────────────────────────────────────────────────────────────────
def new_id(prefix: str) -> str:
    return prefix + uuid.uuid4().hex[:8]


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 102
# شكل قاعدة البيانات وهي فاضية. كل البيانات قاموس (dict) واحد فيه قوائم:
# users المستخدمين، items الأغراض، reqs طلبات الاستعارة، needs «اطلب بدون حرج»،
# ratings التقييمات، msgs الرسائل، read آخر مرة قرأ فيها كل واحد، invites الدعوات، sessions الجلسات.
# v = رقم نسخة شكل البيانات (3)، عشان لو تغيّر الشكل مستقبلاً نعرف.
# ──────────────────────────────────────────────────────────────────────
def empty() -> dict:
    return {"v": 3, "users": [], "items": [], "reqs": [], "needs": [], "ratings": [],
            "msgs": [], "read": {}, "invites": [], "sessions": {}}


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 108
# خطأ خاص فينا. نرفعه (raise) لما شخصين يحفظون بنفس اللحظة، عشان ما يمسح واحد تعديل الثاني.
# class X(Exception) = نوع خطأ جديد مبني على Exception.
# ──────────────────────────────────────────────────────────────────────
class Conflict(Exception):
    """شخص ثاني حفظ تغييرات بنفس اللحظة. نعيد تحميل البيانات ونخلي المستخدم يحاول مرة ثانية بدل ما نمسح تعديله."""


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 112
# متغير عام نحفظ فيه رابط قاعدة البيانات والاتصال، عشان ما نفتح اتصال جديد كل مرة.
# الشرطة _ في أول الاسم تعني: «داخلي، لا تستخدمه من برا الملف».
# ──────────────────────────────────────────────────────────────────────
_DB = {"url": None, "engine": None, "tables": None}


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 115
# يحدد وين نحفظ: Postgres (لو فيه رابط) أو الملف (لو الرابط None).
# ──────────────────────────────────────────────────────────────────────
def configure(url: str | None):
    """يحدد وين تنحفظ البيانات: رابط Postgres، أو None للملف."""
    # ← Neon يعطي رابط يبدأ بـ postgresql://، ومكتبة SQLAlchemy تحتاج نقول لها أي «سواقة» تستخدم،
    # ← فنبدّل البداية إلى postgresql+psycopg:// (psycopg = المكتبة اللي تكلّم Postgres).
    if url and url.startswith(("postgres://", "postgresql://")):
        url = "postgresql+psycopg://" + url.split("://", 1)[1]
    # ← لو تغيّر الرابط، نصفّر الاتصال القديم عشان ينفتح جديد.
    if url != _DB["url"]:
        _DB.update(url=url, engine=None, tables=None)


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 123
# يفتح الاتصال بـ Postgres أول مرة بس، وينشئ الجدولين لو ما كانوا موجودين، ويرجّعهم.
# ──────────────────────────────────────────────────────────────────────
def _sql():
    """يفتح الاتصال بقاعدة البيانات مرة وحدة، وينشئ الجداول إذا ما كانت موجودة."""
    if _DB["engine"] is None:
        # ← نستورد المكتبة هنا (مو فوق) عشان لو ما فيه قاعدة بيانات ما نحتاجها أصلاً.
        import sqlalchemy as sa
        # prepare_threshold=None: يخلي الاتصال يشتغل مع Connection pooling حق Neon
        # ← engine = «المحرك» اللي يدير الاتصالات.
        # ← pool_pre_ping: يتأكد إن الاتصال حي قبل ما يستخدمه (Neon ينام بعد 5 دقايق).
        # ← pool_recycle=240: يجدد الاتصال كل 4 دقايق.
        eng = sa.create_engine(_DB["url"], pool_pre_ping=True, pool_recycle=240, connect_args={"prepare_threshold": None})
        md = sa.MetaData()
        # ← الجدول الأول istiara_state: صف واحد فيه كل البيانات كنص JSON (data)، ومعه رقم نسخة (version).
        state = sa.Table("istiara_state", md, sa.Column("id", sa.Integer, primary_key=True),
                         sa.Column("data", sa.Text, nullable=False), sa.Column("version", sa.Integer, nullable=False))
        # ← الجدول الثاني istiara_photos: كل صورة بصف، اسمها (name) وبياناتها كبايتات (LargeBinary).
        photos = sa.Table("istiara_photos", md, sa.Column("name", sa.String(64), primary_key=True),
                          sa.Column("data", sa.LargeBinary, nullable=False))
        # ← ينشئ الجدولين في قاعدة البيانات إذا ما كانوا موجودين، ولو موجودين ما يسوي شي.
        md.create_all(eng)
        _DB.update(engine=eng, tables=(state, photos))
    return _DB["engine"], _DB["tables"]


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 139
# يقرا كل البيانات. ينادونه كل مرة الصفحة تتحدّث، عشان الكل يشوف آخر نسخة.
# ──────────────────────────────────────────────────────────────────────
def load() -> dict:
    # ← الطريق الأول: عندنا قاعدة بيانات Postgres.
    if _DB["url"]:
        import sqlalchemy as sa
        eng, (state, _) = _sql()
        # ← with = يفتح «معاملة» (transaction) ويقفلها لحاله بعد ما نخلص، حتى لو صار خطأ.
        with eng.begin() as c:
            # ← SELECT data, version FROM istiara_state WHERE id = 1
            row = c.execute(sa.select(state.c.data, state.c.version).where(state.c.id == 1)).first()
            # ← أول مرة على الإطلاق: الجدول فاضي، فنحط قاعدة فاضية برقم نسخة 1.
            if row is None:
                c.execute(sa.insert(state).values(id=1, data=json.dumps(empty(), ensure_ascii=False), version=1))
                row = (json.dumps(empty()), 1)
        # ← json.loads يحوّل النص إلى قاموس بايثون.
        data = json.loads(row[0])
        # ← نحفظ رقم النسخة مع البيانات عشان save() تعرف هل أحد غيّرها بعدنا.
        data["_ver"] = row[1]
        return data
    # ← الطريق الثاني: ما فيه قاعدة بيانات، نقرا الملف db.json لو موجود.
    if DB_PATH.exists():
        try:
            data = json.loads(DB_PATH.read_text(encoding="utf-8"))
            if data.get("v") == 3:
                return data
        # ← لو الملف خربان أو ما ينقرا، نتجاهله ونبدأ بقاعدة فاضية بدل ما يطيح الموقع.
        except (OSError, json.JSONDecodeError):
            pass
    data = empty()
    save(data)
    return data


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 163
# يحفظ كل البيانات، مع حماية من «اثنين حفظوا بنفس اللحظة».
# ──────────────────────────────────────────────────────────────────────
def save(db: dict) -> None:
    # ← ننسخ البيانات بدون _ver لأنه مو جزء من البيانات، هو بس رقم للمقارنة.
    payload = {k: v for k, v in db.items() if k != "_ver"}
    if _DB["url"]:
        import sqlalchemy as sa
        eng, (state, _) = _sql()
        ver = db.get("_ver", 0)
        with eng.begin() as c:
            # ← UPDATE ... SET data=?, version=ver+1 WHERE id=1 AND version=ver
            # ← الشرط version == ver هو السر: لو أحد حفظ قبلنا، رقم النسخة تغيّر والتحديث ما يلقى صف.
            res = c.execute(sa.update(state).where(state.c.id == 1, state.c.version == ver)
                            .values(data=json.dumps(payload, ensure_ascii=False), version=ver + 1))
        # ← rowcount = كم صف تحدّث. لو صفر: أحد سبقنا، فنرفع Conflict بدل ما نمسح شغله.
        if res.rowcount != 1:
            raise Conflict()
        db["_ver"] = ver + 1
        return
    # ← طريق الملف: نكتب في ملف مؤقت أول...
    fd, tmp = tempfile.mkstemp(dir=DATA, suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    # ← ...وبعدين نبدّله بالملف الأصلي مرة وحدة. كذا لو انطفى الجهاز بالنص ما يخرب الملف.
    os.replace(tmp, DB_PATH)


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 182
# يحفظ صورة: في جدول الصور لو فيه Postgres، أو كملف في data/uploads.
# ──────────────────────────────────────────────────────────────────────
def put_photo(name: str, data: bytes) -> None:
    if _DB["url"]:
        import sqlalchemy as sa
        eng, (_, photos) = _sql()
        with eng.begin() as c:
            c.execute(sa.insert(photos).values(name=name, data=data))
        return
    (UPLOADS / name).write_bytes(data)


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 192
# يجيب صورة باسمها. يرجّع البايتات، أو None لو ما لقاها.
# ──────────────────────────────────────────────────────────────────────
def get_photo(name: str) -> bytes | None:
    if _DB["url"]:
        import sqlalchemy as sa
        eng, (_, photos) = _sql()
        with eng.connect() as c:
            # ← .scalar() = أول قيمة من أول صف، أو None.
            return c.execute(sa.select(photos.c.data).where(photos.c.name == name)).scalar()
    p = UPLOADS / name
    return p.read_bytes() if p.exists() else None


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 208
# بصمة كلمة السر (Hashing) — مو تشفير، ما تقدر ترجعها لكلمة السر.
# PBKDF2-HMAC-SHA256: يمرر كلمة السر مع الملح (salt) على SHA256، ويكررها 120,000 مرة عشان يبطّئ اللي يحاول يخمّن.
# bytes.fromhex(salt): الملح محفوظ كنص hex، نرجّعه بايتات. وفي الآخر .hex() يحوّل البصمة لنص.
# ──────────────────────────────────────────────────────────────────────
def _hash(pw: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 120_000).hex()


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 212
# يوحّد اسم الدخول: يشيل المسافات من الطرفين ويصغّر الحروف، فـ FAHAD و fahad نفس الشي.
# ──────────────────────────────────────────────────────────────────────
def norm_username(x: str) -> str:
    return x.strip().lower()


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 216
# ينشئ حساب جديد بعد ما يتأكد من كل شي. يرجّع (رقم المستخدم، None) أو (None، رسالة الخطأ).
# ──────────────────────────────────────────────────────────────────────
def create_user(db, name: str, username: str, pw: str, g: str):
    """ينشئ حساب جديد. يرجّع (رقم المستخدم، None) أو (None، سبب الخطأ)."""
    name, uname = name.strip(), norm_username(username)
    if len(name) < 2:
        return None, "اكتب اسمك."
    # ← re.fullmatch = تعبير نمطي (Regex): الاسم كله لازم يكون من a-z أو 0-9 أو _ أو . وطوله 3 إلى 20.
    if not re.fullmatch(r"[a-z0-9_.]{3,20}", uname):
        return None, "اسم الدخول من 3 إلى 20 حرف إنجليزي أو رقم، بدون مسافات."
    # ← any = هل فيه ولو مستخدم واحد بنفس الاسم؟
    if any(u.get("user") == uname for u in db["users"]):
        return None, "اسم الدخول مستخدم. اختر اسم ثاني."
    if len(pw) < 6:
        return None, "كلمة السر لازم تكون 6 خانات أو أكثر."
    if g not in ("m", "f"):
        return None, "اختر رجل أو امرأة."
    # ← ملح عشوائي 16 بايت لكل حساب. secrets أقوى من random لأنه مخصص للأمان.
    # ← فايدة الملح: لو شخصين كلمة سرهم نفس الشي، بصمتهم تطلع مختلفة.
    salt = secrets.token_hex(16)
    uid = new_id("u")
    # ← نحفظ البصمة pw والملح salt بس، كلمة السر نفسها ما تنحفظ أبداً.
    db["users"].append({"id": uid, "name": name, "g": g, "user": uname, "salt": salt, "pw": _hash(pw, salt),
                        "home": "", "hood": None, "loc": None, "verified": None, "simple": False,
                        "womenOnly": False, "joined": today().isoformat()})
    return uid, None


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 237
# تسجيل الدخول: يحسب بصمة كلمة السر اللي كتبها ويقارنها بالمحفوظة.
# ──────────────────────────────────────────────────────────────────────
def check_login(db, username: str, pw: str):
    uname = norm_username(username)
    # ← next(... , None) = أول مستخدم اسمه يطابق، أو None لو ما فيه.
    u = next((x for x in db["users"] if x.get("user") == uname), None)
    # ← compare_digest يقارن بوقت ثابت، عشان المهاجم ما يقدر يخمّن البصمة من سرعة الرد.
    if u and secrets.compare_digest(u["pw"], _hash(pw, u["salt"])):
        return u["id"]
    return None


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 245
# جلسة جديدة بعد الدخول: رمز عشوائي طويل يرتبط برقم المستخدم، وينتهي بعد 30 يوم.
# time.time() = الوقت الحين بالثواني، و 86400 = عدد ثواني اليوم.
# الرمز ينحفظ في كوكي بالمتصفح، فلو حدّثت الصفحة تبقى داخل حسابك.
# ──────────────────────────────────────────────────────────────────────
def new_session(db, uid: str) -> str:
    token = secrets.token_urlsafe(24)
    db.setdefault("sessions", {})[token] = {"uid": uid, "exp": time.time() + SESSION_DAYS * 86400}
    return token


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 251
# يعطيه الرمز اللي في الكوكي، يرجّع رقم المستخدم لو الرمز موجود وما انتهى، وإلا None.
# ──────────────────────────────────────────────────────────────────────
def session_uid(db, token):
    """مين صاحب رمز الجلسة، إذا الرمز صحيح وما انتهى."""
    s = db.get("sessions", {}).get(token) if token else None
    if isinstance(s, dict) and s.get("exp", 0) > time.time():
        return s["uid"]
    return None


# ──────────────────────────────────────────────────────────────────────
# 📍 من الملف: core/store.py · السطر 259
# تسجيل الخروج: يحذف الرمز، فالكوكي القديم ما عاد يدخّل أحد. .pop(token, None) ما يطلع خطأ لو الرمز مو موجود.
# ──────────────────────────────────────────────────────────────────────
def end_session(db, token):
    db.get("sessions", {}).pop(token, None)


# ══════════════════════════════════════════════════════════════════════
# ✍️ اختبر نفسك (جاوب بدون ما تشوف الشرح):
#   1. وش الفرق بين التشفير والتجزئة (Hashing)؟ وأي واحد نستخدم لكلمات السر وليش؟
#   2. وش فايدة الملح (salt)؟ وش يصير لو ما استخدمناه؟
#   3. لو فهد وسالم حفظوا بنفس اللحظة، وش يصير لتعديل سالم؟ وأي سطر يمنع المشكلة؟
#   4. ليش نكتب في ملف مؤقت وبعدين نبدّله، بدل ما نكتب على db.json مباشرة؟
#   5. وش يرجّع create_user لو اسم الدخول فيه مسافة؟
#   6. ليش رموز الجلسة تنتهي بعد 30 يوم؟
# ══════════════════════════════════════════════════════════════════════
