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


# ============================================================
#  فارس: حفظ البيانات والحسابات
# ============================================================

def empty_data():
    """بيانات جديدة فاضية، مع جارين وأغراضهم عشان نجرب البرنامج."""
    data = {"users": {}, "items": [], "saved": []}
    create_account(data, "fahad", "فهد", "123456", "قربان")
    create_account(data, "sara", "سارة", "123456", "بني ظفر")
    add_item(data, "fahad", "دريل كهربائي", "عدة وأدوات", 300)
    add_item(data, "fahad", "خيمة 6 أشخاص", "كشتة ورحلات", 450)
    add_item(data, "sara", "كرسي متحرك", "أغراض طبية", 800)
    add_item(data, "sara", "آلة حاسبة علمية", "مستلزمات دراسية", 90)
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


def create_account(data, username, name, password, hood):
    """ينشئ حساب جديد. يرجّع رسالة خطأ، أو None إذا نجح."""
    username = username.strip().lower()
    if len(username) < 3:
        return "اسم المستخدم لازم 3 حروف أو أكثر"
    if username in data["users"]:
        return "اسم المستخدم مأخوذ"
    if len(password) < 6:
        return "كلمة المرور لازم 6 خانات أو أكثر"
    salt = os.urandom(16).hex()
    data["users"][username] = {
        "name": name,
        "salt": salt,
        "password": hash_password(password, salt),
        "hood": hood,
    }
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


# ============================================================
#  ساري: الأحياء والمسافة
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


# ============================================================
#  عماد: الأغراض وقواعد الإعارة
# ============================================================

def deposit(value):
    """مبلغ الضمان: ربع قيمة الغرض، مقرّب لأقرب 50، وأقل شي 50 ريال."""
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
    """يرجّع الغرض لصاحبه، ويسجّل هل وفّر المستعير شراه."""
    data["saved"].append({"item": item["name"], "value": item["value"], "would_buy": would_buy})
    item["borrower"] = None


# ============================================================
#  محمد: القوائم والإدخال وعدّاد التوفير
# ============================================================

def ask_number(message, low, high):
    """يطلب رقم من المستخدم ويعيد السؤال لين يدخل رقم صحيح."""
    while True:
        text = input(message).strip()
        if text.isdigit() and low <= int(text) <= high:
            return int(text)
        print(f"  ⚠ اكتب رقم من {low} إلى {high}")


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


def show_items(pairs):
    for m, item in pairs:
        print(f"  [{item['id']}] {item['name']} ({item['category']})"
              f" | الضمان {item['deposit']} ريال | يبعد عنك: {distance_text(m)}")


def signup_screen(data):
    print("\n===== إنشاء حساب =====")
    name = input("اسمك: ").strip()
    username = input("اسم المستخدم: ")
    password = getpass("كلمة المرور: ")
    hood = choose_from("وين ساكن؟", list(HOODS))
    error = create_account(data, username, name, password, hood)
    if error:
        print("  ✗", error)
        return None
    save_data(data)
    print("  ✓ تم إنشاء الحساب، حيّاك!")
    return username.strip().lower()


def login_screen(data):
    print("\n===== تسجيل الدخول =====")
    username = login(data, input("اسم المستخدم: "), getpass("كلمة المرور: "))
    if username is None:
        print("  ✗ اسم المستخدم أو كلمة المرور غلط")
    else:
        print(f"  ✓ أهلاً {data['users'][username]['name']}")
    return username


def guest_screen(data):
    hood = choose_from("\nوين ساكن؟", list(HOODS))
    pairs = nearby_items(data, hood)
    print(f"\nالأغراض القريبة من {hood}:")
    if not pairs:
        print("  ما فيه أغراض قريبة حالياً")
    show_items(pairs)
    print("عشان تستعير لازم تسجّل دخول أو تنشئ حساب.")


def user_menu(data, username):
    """قائمة المستخدم بعد تسجيل الدخول. ترجّع None لما يسجّل خروج."""
    user = data["users"][username]
    print(f"\n===== {user['name']} | حي {user['hood']} =====")
    print("1) أضف غرض للإعارة")
    print("2) الأغراض القريبة مني")
    print("3) استعر غرض")
    print("4) أرجع غرض")
    print("5) عدّاد التوفير")
    print("6) تسجيل خروج")
    choice = ask_number("اختر: ", 1, 6)

    if choice == 1:
        name = input("اسم الغرض: ").strip()
        if not name:
            print("  ✗ لازم تكتب اسم الغرض")
            return username
        category = choose_from("التصنيف:", CATEGORIES)
        value = ask_number("قيمته التقريبية بالريال: ", 1, 100000)
        item = add_item(data, username, name, category, value)
        save_data(data)
        print(f"  ✓ انضاف «{item['name']}»، ومبلغ الضمان {item['deposit']} ريال")

    elif choice == 2:
        pairs = nearby_items(data, user["hood"], username)
        if not pairs:
            print("  ما فيه أغراض متاحة قريبة منك")
        show_items(pairs)

    elif choice == 3:
        show_items(nearby_items(data, user["hood"], username))
        item = find_item(data, ask_number("رقم الغرض: ", 1, 100000))
        reason = can_borrow(item, username)
        if reason:
            print("  ✗", reason)
        else:
            owner = data["users"][item["owner"]]
            borrow_item(item, username)
            save_data(data)
            print(f"  ✓ استعرت «{item['name']}» من {owner['name']} (حي {owner['hood']})")
            print(f"    سلّمه مبلغ الضمان {item['deposit']} ريال، ويرجع لك لما ترجّع الغرض")

    elif choice == 4:
        mine = [item for item in data["items"] if item["borrower"] == username]
        if not mine:
            print("  ما عندك أغراض مستعارة")
        else:
            names = [f"{item['name']} (رقم {item['id']})" for item in mine]
            picked = mine[names.index(choose_from("وش بترجّع؟", names))]
            answer = input("لو ما استعرته، كنت بتشتريه؟ (نعم/لا): ").strip()
            return_item(data, picked, answer == "نعم")
            save_data(data)
            print("  ✓ رجع الغرض لصاحبه، واسترجعت مبلغ الضمان")

    elif choice == 5:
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
        print("4) عدّاد التوفير")
        print("0) خروج")
        choice = ask_number("اختر: ", 0, 4)

        if choice == 1:
            current = signup_screen(data)
        elif choice == 2:
            current = login_screen(data)
        elif choice == 3:
            guest_screen(data)
        elif choice == 4:
            savings_report(data)
        else:
            save_data(data)
            print("مع السلامة 👋")
            break


if __name__ == "__main__":
    main()
