"""حسابات وأغراض العرض التجريبية: منشأة وهمية + حساب الموقع نفسه، بأغراض وصور مرسومة (static/demo).

- تنضاف مرة وحدة لو مو موجودة (ما تتكرر ولا تمسح شي).
- كلمة السر عشوائية وما تنحفظ في أي مكان، فما أحد يقدر يدخل هالحسابات.
- الاسم فيه «(تجريبي)» عشان ما أحد يحسبها منشأة حقيقية.
- الحساب الرسمي يطلع تحت «من استعارة» بس إذا اسم دخوله مضاف في أسرار Streamlit: OFFICIAL_USERS = "istiara_official".
- العلامة demo=True: تطلع قريبة من أي أحد يتصفح (store.loc_of) وما تدخل لوحة أفضل الجيران.
"""
import secrets

from core import store

CENTER = [24.4672, 39.6111]  # وسط المدينة المنورة

ACCOUNTS = [
    {"user": "demo_tools_lib", "name": "مكتبة أدوات الحي (تجريبي)", "kind": "org", "org_type": "مؤسسة", "off": (350, -250),
     "items": [
         ("dril", "مثقاب كهربائي لاسلكي (دريل)", "tools", 450, "drill.webp", "يثقب الخشب والجدران، ومعه بطاريتان وشاحن وحقيبة رؤوس."),
         ("ladr", "سلم ألمنيوم 5 درجات", "ladders", 320, "ladder.webp", "خفيف وثابت، وأرجله من المطاط فلا تخدش البلاط."),
         ("tbox", "صندوق عدة كامل", "tools", 280, "toolbox.webp", "مفكات ومفاتيح وكماشة وشريط قياس، وكل شيء في مكانه."),
         ("tent", "خيمة لأربعة أشخاص", "camping", 650, "tent.webp", "مقاومة للمطر والرياح، وتُنصب في عشر دقائق."),
         ("case", "حقيبة سفر كبيرة", "travel", 380, "suitcase.webp", "صلبة، بأربع عجلات وقفل بالأرقام."),
         ("bike", "دراجة هوائية مقاس 26", "sports", 900, "bicycle.webp", "مناسبة للكبار، ومكابحها جديدة."),
         ("proj", "جهاز عرض صغير (بروجكتر)", "electronics", 750, "projector.webp", "يتصل بسلك HDMI أو لاسلكياً، ويناسب سهرة أو عرضاً في مجلس."),
         ("vacu", "مكنسة كهربائية عمودية", "cleaning", 420, "vacuum.webp", "لاسلكية وخفيفة، تنظف السجاد والكنب."),
     ]},
    {"user": "istiara_official", "name": "استعارة (تجريبي)", "kind": "org", "org_type": "أخرى", "off": (-300, 300),
     "items": [
         ("whch", "كرسي متحرك", "medical", 1200, "wheelchair.webp", "قابل للطي، لمن يحتاجه بعد عملية جراحية أو لزيارة قريب كبير في السن."),
         ("tabl", "طاولة قابلة للطي", "events", 350, "table.webp", "طولها متران، للمناسبات والولائم."),
         ("fryr", "قلاية هوائية", "kitchen", 400, "airfryer.webp", "سعتها 5 لترات، نظيفة ومجرَّبة."),
         ("book", "كتب مدرسية للثانوي", "books", 120, "books.webp", "فيزياء وكيمياء وأحياء، نظيفة وليس فيها كتابة."),
         ("strl", "عربة أطفال", "kids", 700, "stroller.webp", "تُطوى بيد واحدة، ومناسبة منذ الولادة."),
     ]},
]


def ensure(db) -> bool:
    """يضيف حسابات العرض وأغراضها لو ناقصة. يرجّع True إذا تغيّر شي (يحتاج حفظ)."""
    changed = False
    deleted_demo_items = set(db.get("deleted_demo_items", []))
    for acc in ACCOUNTS:
        u = next((x for x in db["users"] if x.get("user") == acc["user"]), None)
        if u is None:
            uid, err = store.create_user(db, acc["name"], acc["user"], secrets.token_urlsafe(24), "m")
            if err:
                continue
            u = store.user(db, uid)
            u.update(kind=acc["kind"], org_type=acc["org_type"], g="o", home="", hood="المدينة المنورة",
                     loc=list(CENTER), verified="map", demo=True, demo_off=list(acc["off"]))
            changed = True
        elif not u.get("demo"):
            continue  # الاسم مأخوذ بحساب حقيقي: ما نلمسه
        have = {i["id"]: i for i in db["items"]}
        for k, (key, name, cat, value, photo, desc) in enumerate(acc["items"]):
            iid = f"idemo-{key}"
            if iid in deleted_demo_items:
                continue  # حذفها Admin عمدًا: لا نعيد المنتج تلقائيًا في الدورة التالية.
            if iid in have:
                old = have[iid]  # موجود من قبل: نحدّث الاسم والوصف لو تغيّروا هنا
                if old.get("owner") == u["id"] and (old.get("name"), old.get("desc")) != (name, desc):
                    old.update(name=name, desc=desc)
                    changed = True
                continue
            db["items"].append({"id": iid, "owner": u["id"], "name": name, "cat": cat, "desc": desc, "value": value,
                                "coll": value >= 300, "dep": store.deposit(value), "maxDays": 3 + k % 5, "aud": "all",
                                "photo": f"demo:{photo}", "cleanedOn": store.today().isoformat()})
            changed = True
    return changed
