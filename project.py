# ============================================================
#  استعارة  Istiara
#  برنامج لإعارة الأغراض بين الجيران في المدينة المنورة
#  فريق SoildX: محمد، فارس، ساري، عماد
#
#  التشغيل:  python project.py
#  يشتغل لحاله في الترمنال، ويحفظ البيانات في ملف istiara_data.json
# ============================================================

import hashlib
import json
import math
import os
from getpass import getpass

DATA_FILE = "istiara_data.json"
RADIUS = 3000  # بالمتر: نعرض الأغراض اللي حولك بهالمسافة

CATEGORIES = ["عدة وأدوات", "أغراض طبية", "مستلزمات دراسية", "أجهزة إلكترونية",
              "أدوات المطبخ", "كشتة ورحلات", "رياضة", "أخرى"]

ACCOUNT_TYPES = ["فرد", "منشأة"]
ORG_TYPES = ["جمعية خيرية", "مؤسسة", "أخرى"]


# ============================================================
#  فارس: حفظ البيانات والحسابات ونوع الحساب
# ============================================================

def empty_data():
    """بيانات جديدة فاضية، مع جارين وجمعية وأغراضهم عشان نجرب البرنامج."""
    data = {"users": {}, "items": [], "saved": []}
    create_account(data, "fahad", "فهد", "123456", "قربان")
    create_account(data, "sara", "سارة", "123456", "بني ظفر")
    create_account(data, "albir", "جمعية البر", "123456", "الجمعة", "منشأة", "جمعية خيرية")
    add_item(data, "fahad", "دريل كهربائي", "عدة وأدوات", 300)
    add_item(data, "fahad", "خيمة 6 أشخاص", "كشتة ورحلات", 450)
    add_item(data, "sara", "كرسي متحرك", "أغراض طبية", 800)
    add_item(data, "sara", "آلة حاسبة علمية", "مستلزمات دراسية", 90)
    add_item(data, "albir", "سرير طبي", "أغراض طبية", 1500)
    add_item(data, "albir", "عكازات طبية", "أغراض طبية", 200)
    return data


def load_data():
    """يقرأ البيانات من الملف، وإذا ما فيه ملف يبدأ من جديد."""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    return empty_data()


def save_data(data):
    """يحفظ البيانات في الملف عشان ما تضيع لما نقفل البرنامج."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def hash_password(password, salt):
    """يشفّر كلمة المرور (PBKDF2). ما نحفظ كلمة المرور نفسها أبداً."""
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 120_000).hex()


def create_account(data, username, name, password, hood, kind="فرد", org_type=None):
    """ينشئ حساب جديد (فرد أو منشأة). يرجّع رسالة خطأ، أو None إذا نجح."""
    username = username.strip().lower()
    if len(username) < 3:
        return "اسم المستخدم لازم 3 حروف أو أكثر"
    if username in data["users"]:
        return "اسم المستخدم مأخوذ"
    if len(password) < 6:
        return "كلمة المرور لازم 6 خانات أو أكثر"
    if kind not in ACCOUNT_TYPES:
        return "نوع الحساب غلط"
    if kind == "منشأة" and org_type not in ORG_TYPES:
        return "اختر نوع المنشأة"
    salt = os.urandom(16).hex()
    data["users"][username] = {
        "name": name,
        "salt": salt,
        "password": hash_password(password, salt),
        "hood": hood,
        "type": kind,
    }
    if kind == "منشأة":
        data["users"][username]["org_type"] = org_type
    return None


def login(data, username, password):
    """يرجّع اسم المستخدم إذا البيانات صحيحة، وإلا None."""
    username = username.strip().lower()
    user = data["users"].get(username)
    if user is None:
        return None
    if hash_password(password, user["salt"]) == user["password"]:
        return username
    return None


def is_org(user):
    """هل الحساب منشأة؟ الحسابات القديمة بدون نوع نعتبرها أفراد."""
    return user.get("type", "فرد") == "منشأة"


def display_name(user):
    """اسم صاحب الحساب، ونكتب «(منشأة)» جنب أسماء الجمعيات والمؤسسات."""
    if is_org(user):
        return f"{user['name']} (منشأة)"
    return user["name"]


def ask_account_type():
    """يسأل عن نوع الحساب، ولو منشأة يسأل عن نوعها. يرجّع (النوع، نوع المنشأة)."""
    kind = choose_from("نوع الحساب:", ACCOUNT_TYPES)
    if kind == "منشأة":
        return kind, choose_from("نوع المنشأة:", ORG_TYPES)
    return kind, None


# ============================================================
#  ساري: الأحياء والمسافة، والجمعيات، والاقتراحات
# ============================================================

# إحداثيات وسط كل حي (خط العرض، خط الطول)
HOODS = {
    "قربان": (24.4477, 39.6266),
    "الجمعة": (24.4448, 39.6193),
    "بني ظفر": (24.4621, 39.6301),
    "السد": (24.4152, 39.6289),
    "الروابي": (24.4141, 39.6485),
    "الخالدية": (24.4657, 39.6578),
    "العريض": (24.4798, 39.6414),
    "العزيزية": (24.4147, 39.5076),
}


def meters(a, b):
    """المسافة بالمتر بين نقطتين على الأرض (معادلة هافرساين)."""
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (math.sin((lat2 - lat1) / 2) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2)
    return 6371000 * 2 * math.asin(math.sqrt(h))


def distance_text(m):
    """يحوّل المتر لنص مفهوم."""
    if m < 50:
        return "في حيّك"
    if m < 1000:
        return f"{round(m / 10) * 10} متر"
    return f"{m / 1000:.1f} كم"


def nearby_items(data, hood, username=None):
    """الأغراض المتاحة اللي تبعد أقل من RADIUS عن حيّك، مرتبة من الأقرب."""
    result = []
    for item in data["items"]:
        if item["owner"] == username or item["borrower"] is not None:
            continue
        owner_hood = data["users"][item["owner"]]["hood"]
        m = meters(HOODS[hood], HOODS[owner_hood])
        if m <= RADIUS:
            result.append((m, item))
    result.sort(key=lambda pair: pair[0])
    return result


def items_in_category(pairs, category):
    """من الأغراض القريبة، ياخذ اللي في تصنيف واحد بس (للبحث)."""
    return [(m, item) for m, item in pairs if item["category"] == category]


def org_accounts(data):
    """أسماء مستخدمي الجمعيات والمؤسسات."""
    return [username for username, user in data["users"].items() if is_org(user)]


def available_items_of(data, username):
    """أغراض الحساب اللي محد مستعيرها الحين."""
    return [item for item in data["items"] if item["owner"] == username and item["borrower"] is None]


def record_interest(user, category):
    """نزيد عدّاد التصنيف عند المستخدم لما يبحث فيه أو يستعير منه (عشان «مقترح لك»)."""
    interests = user.setdefault("interests", {})
    interests[category] = interests.get(category, 0) + 1


def suggestions(data, username, limit=5):
    """«مقترح لك»: أغراض متاحة قريبة من التصنيفات اللي بحثت فيها أو استعرت منها قبل.
    الأكثر اهتمام أول، وبعدين الأقرب."""
    user = data["users"][username]
    interests = user.get("interests", {})
    pairs = [(m, item) for m, item in nearby_items(data, user["hood"], username)
             if interests.get(item["category"], 0) > 0]
    pairs.sort(key=lambda pair: (-interests[pair[1]["category"]], pair[0]))
    return pairs[:limit]


# ============================================================
#  عماد: الأغراض وقواعد الإعارة والنقاط والشارات
# ============================================================

POINTS_PER_ITEM = 10     # لكل غرض تعرضه
POINTS_LENDER = 20       # لصاحب الغرض لكل إعارة رجعت
POINTS_BORROWER = 10     # للمستعير لكل غرض رجّعه


def deposit(value):
    """قيمة الضمان: ربع قيمة الغرض، مقرّبة لأقرب 50، وأقلها 50 ريال. ما تندفع إلا إذا الغرض ما رجع سليم."""
    return max(50, round(value * 0.25 / 50) * 50)


def add_item(data, owner, name, category, value):
    """يضيف غرض جديد للمعير."""
    item = {
        "id": len(data["items"]) + 1,
        "name": name,
        "category": category,
        "value": value,
        "deposit": deposit(value),
        "owner": owner,
        "borrower": None,
    }
    data["items"].append(item)
    return item


def find_item(data, item_id):
    for item in data["items"]:
        if item["id"] == item_id:
            return item
    return None


def can_borrow(item, username):
    """يرجّع سبب المنع، أو None إذا تقدر تستعير."""
    if item is None:
        return "ما فيه غرض بهالرقم"
    if item["owner"] == username:
        return "هذا غرضك أنت"
    if item["borrower"] is not None:
        return "الغرض مستعار حالياً"
    return None


def borrow_item(item, username):
    item["borrower"] = username


def return_item(data, item, would_buy):
    """يرجّع الغرض لصاحبه، ويسجّل هل وفّر المستعير شراه، ومين المعير ومين المستعير (للنقاط)."""
    data["saved"].append({"item": item["name"], "value": item["value"], "would_buy": would_buy,
                          "lender": item["owner"], "borrower": item["borrower"]})
    item["borrower"] = None


def count_items_offered(data, username):
    return len([item for item in data["items"] if item["owner"] == username])


def count_loans_given(data, username):
    """كم إعارة رجعت لصاحبها وهو المعير. السجلات القديمة بدون اسم المعير ما تنحسب."""
    return len([r for r in data["saved"] if r.get("lender") == username])


def count_returns(data, username):
    """كم غرض استعاره ورجّعه."""
    return len([r for r in data["saved"] if r.get("borrower") == username])


def points(data, username):
    """النقاط تنحسب من البيانات كل مرة (ما نخزنها): العرض والإعارة والإرجاع."""
    return (count_items_offered(data, username) * POINTS_PER_ITEM
            + count_loans_given(data, username) * POINTS_LENDER
            + count_returns(data, username) * POINTS_BORROWER)


def badges(data, username):
    """الشارات: «جار جديد» لكل حساب، و«جار كريم» من 3 إعارات، و«مستعير ملتزم» من 3 إرجاعات."""
    result = ["جار جديد"]
    if count_loans_given(data, username) >= 3:
        result.append("جار كريم")
    if count_returns(data, username) >= 3:
        result.append("مستعير ملتزم")
    return result


# ============================================================
#  محمد: القوائم والإدخال وعدّاد التوفير وأفضل الجيران
# ============================================================

def ask_number(message, low, high):
    """يطلب رقم من المستخدم ويعيد السؤال لين يدخل رقم صحيح."""
    while True:
        text = input(message).strip()
        if text.isdigit() and low <= int(text) <= high:
            return int(text)
        print(f"  اكتب رقم من {low} إلى {high}")


def choose_from(title, options):
    """يعرض قائمة مرقّمة ويرجّع الخيار اللي اختاره المستخدم."""
    print(title)
    for i, option in enumerate(options, start=1):
        print(f"  {i}) {option}")
    return options[ask_number("اختر رقم: ", 1, len(options)) - 1]


def savings_report(data):
    """عدّاد التوفير: كم ريال وفّر الحي لأنهم استعاروا بدل ما يشترون."""
    total = 0
    count = 0
    for record in data["saved"]:
        if record["would_buy"]:
            total += record["value"]
            count += 1
    print("\n===== عدّاد التوفير =====")
    print(f"عدد الإعارات اللي رجعت: {len(data['saved'])}")
    print(f"منها {count} كان صاحبها بيشتري الغرض لو ما استعاره")
    print(f"وفّر الحي: {total} ريال")


def top_neighbors(data, limit=5):
    """أفضل الجيران: أعلى 5 بالنقاط (وإذا تساوت النقاط نرتب بالاسم)."""
    ranked = sorted(data["users"], key=lambda username: (-points(data, username), data["users"][username]["name"]))
    return ranked[:limit]


def leaderboard_screen(data):
    print("\n===== أفضل الجيران =====")
    for rank, username in enumerate(top_neighbors(data), start=1):
        user = data["users"][username]
        print(f"  {rank}) {display_name(user)} | {points(data, username)} نقطة | {'، '.join(badges(data, username))}")


def points_screen(data, username):
    print("\n===== نقاطي وشاراتي =====")
    print(f"  الأغراض اللي عرضتها: {count_items_offered(data, username)} (+{POINTS_PER_ITEM} لكل غرض)")
    print(f"  إعاراتك اللي رجعت لك: {count_loans_given(data, username)} (+{POINTS_LENDER} لكل إعارة)")
    print(f"  الأغراض اللي استعرتها ورجّعتها: {count_returns(data, username)} (+{POINTS_BORROWER} لكل إرجاع)")
    print(f"  مجموع نقاطك: {points(data, username)}")
    print(f"  شاراتك: {'، '.join(badges(data, username))}")


def show_items(data, pairs):
    for m, item in pairs:
        owner = data["users"][item["owner"]]
        print(f"  [{item['id']}] {item['name']} ({item['category']}) | من {display_name(owner)}"
              f" | قيمة الضمان {item['deposit']} ريال | يبعد عنك: {distance_text(m)}")


def orgs_screen(data):
    """الجمعيات والمؤسسات وأغراضها المتاحة."""
    print("\n===== الجمعيات والمؤسسات =====")
    orgs = org_accounts(data)
    if not orgs:
        print("  ما فيه جمعيات أو مؤسسات مسجلة لين الحين")
    for username in orgs:
        user = data["users"][username]
        print(f"{display_name(user)} | {user.get('org_type', 'أخرى')} | حي {user['hood']}")
        items = available_items_of(data, username)
        if not items:
            print("  ما عندها أغراض متاحة الحين")
        for item in items:
            print(f"  [{item['id']}] {item['name']} ({item['category']}) | قيمة الضمان {item['deposit']} ريال")


def search_screen(data, username):
    """تبحث في الأغراض القريبة بالتصنيف، ونحفظ التصنيف عشان نقترح لك بعدين."""
    user = data["users"][username]
    category = choose_from("وش تدور؟", CATEGORIES)
    record_interest(user, category)
    save_data(data)
    pairs = items_in_category(nearby_items(data, user["hood"], username), category)
    if not pairs:
        print(f"  ما فيه أغراض متاحة قريبة في «{category}»")
    show_items(data, pairs)


def suggestions_screen(data, username):
    print("\n===== مقترح لك =====")
    print("(هالاقتراحات تطلع لك أنت بس، ومحد يشوف وش بحثت عنه أو وش استعرت)")
    if not data["users"][username].get("interests"):
        print("  ابحث عن غرض أو استعر أول، وبعدها نقترح لك أغراض تناسبك")
        return
    pairs = suggestions(data, username)
    if not pairs:
        print("  ما فيه أغراض متاحة قريبة من اللي يهمك الحين")
    show_items(data, pairs)


def signup_screen(data):
    print("\n===== إنشاء حساب =====")
    kind, org_type = ask_account_type()
    name = input("اسم المنشأة: " if kind == "منشأة" else "اسمك: ").strip()
    username = input("اسم المستخدم: ")
    password = getpass("كلمة المرور: ")
    hood = choose_from("وين ساكن؟" if kind == "فرد" else "وين مكان المنشأة؟", list(HOODS))
    error = create_account(data, username, name, password, hood, kind, org_type)
    if error:
        print("  " + error)
        return None
    save_data(data)
    print("  تم إنشاء الحساب، حيّاك!")
    return username.strip().lower()


def login_screen(data):
    print("\n===== تسجيل الدخول =====")
    username = login(data, input("اسم المستخدم: "), getpass("كلمة المرور: "))
    if username is None:
        print("  اسم المستخدم أو كلمة المرور غلط")
    else:
        print(f"  أهلاً {data['users'][username]['name']}")
    return username


def guest_screen(data):
    hood = choose_from("\nوين ساكن؟", list(HOODS))
    pairs = nearby_items(data, hood)
    print(f"\nالأغراض القريبة من {hood}:")
    if not pairs:
        print("  ما فيه أغراض قريبة حالياً")
    show_items(data, pairs)
    print("عشان تستعير لازم تسجّل دخول أو تنشئ حساب.")


def user_menu(data, username):
    """قائمة المستخدم بعد تسجيل الدخول. ترجّع None لما يسجّل خروج."""
    user = data["users"][username]
    print(f"\n===== {display_name(user)} | حي {user['hood']} | {points(data, username)} نقطة =====")
    print("1) أضف غرض للإعارة")
    print("2) الأغراض القريبة مني")
    print("3) ابحث بالتصنيف")
    print("4) استعر غرض")
    print("5) أرجع غرض")
    print("6) مقترح لك")
    print("7) الجمعيات والمؤسسات")
    print("8) نقاطي وشاراتي")
    print("9) أفضل الجيران")
    print("10) عدّاد التوفير")
    print("0) تسجيل خروج")
    choice = ask_number("اختر: ", 0, 10)

    if choice == 1:
        name = input("اسم الغرض: ").strip()
        if not name:
            print("  لازم تكتب اسم الغرض")
            return username
        category = choose_from("التصنيف:", CATEGORIES)
        value = ask_number("قيمته التقريبية بالريال: ", 1, 100000)
        item = add_item(data, username, name, category, value)
        save_data(data)
        print(f"  انضاف «{item['name']}»، وقيمة الضمان {item['deposit']} ريال")
        print(f"  كسبت {POINTS_PER_ITEM} نقاط")

    elif choice == 2:
        pairs = nearby_items(data, user["hood"], username)
        if not pairs:
            print("  ما فيه أغراض متاحة قريبة منك")
        show_items(data, pairs)

    elif choice == 3:
        search_screen(data, username)

    elif choice == 4:
        show_items(data, nearby_items(data, user["hood"], username))
        item = find_item(data, ask_number("رقم الغرض: ", 1, 100000))
        reason = can_borrow(item, username)
        if reason:
            print("  " + reason)
        else:
            owner = data["users"][item["owner"]]
            borrow_item(item, username)
            record_interest(user, item["category"])
            save_data(data)
            print(f"  استعرت «{item['name']}» من {display_name(owner)} (حي {owner['hood']})")
            print(f"    قيمة الضمان {item['deposit']} ريال: ما تدفع شي الحين، وتدفعها بس إذا الغرض ما رجع سليم")

    elif choice == 5:
        mine = [item for item in data["items"] if item["borrower"] == username]
        if not mine:
            print("  ما عندك أغراض مستعارة")
        else:
            names = [f"{item['name']} (رقم {item['id']})" for item in mine]
            picked = mine[names.index(choose_from("وش بترجّع؟", names))]
            answer = input("لو ما استعرته، كنت بتشتريه؟ (نعم/لا): ").strip()
            return_item(data, picked, answer == "نعم")
            save_data(data)
            print("  رجع الغرض لصاحبه سليم، وما عليك شي")
            print(f"  كسبت {POINTS_BORROWER} نقاط، وصاحب الغرض كسب {POINTS_LENDER}")

    elif choice == 6:
        suggestions_screen(data, username)

    elif choice == 7:
        orgs_screen(data)

    elif choice == 8:
        points_screen(data, username)

    elif choice == 9:
        leaderboard_screen(data)

    elif choice == 10:
        savings_report(data)

    else:
        print("  تم تسجيل الخروج")
        return None
    return username


def main():
    data = load_data()
    current = None
    print("أهلاً بك في «استعارة»: استعر من جارك بدل ما تشتري")

    while True:
        if current is not None:
            current = user_menu(data, current)
            continue

        print("\n===== القائمة الرئيسية =====")
        print("1) إنشاء حساب")
        print("2) تسجيل الدخول")
        print("3) تصفّح كضيف")
        print("4) الجمعيات والمؤسسات")
        print("5) أفضل الجيران")
        print("6) عدّاد التوفير")
        print("0) خروج")
        choice = ask_number("اختر: ", 0, 6)

        if choice == 1:
            current = signup_screen(data)
        elif choice == 2:
            current = login_screen(data)
        elif choice == 3:
            guest_screen(data)
        elif choice == 4:
            orgs_screen(data)
        elif choice == 5:
            leaderboard_screen(data)
        elif choice == 6:
            savings_report(data)
        else:
            save_data(data)
            print("مع السلامة")
            break


if __name__ == "__main__":
    main()
