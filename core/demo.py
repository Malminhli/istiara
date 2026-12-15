"""حسابات وأغراض العرض التجريبية: منشأة وهمية + حساب الموقع نفسه، بأغراض وصور مرسومة (assets/demo).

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
         ("dril", "دريل لاسلكي مع بطارية", "tools", 450, "drill.webp", "يثقب الخشب والجدران، معه بطاريتين وشاحن وشنطة ريش."),
         ("ladr", "سلم ألمنيوم 5 درجات", "ladders", 320, "ladder.webp", "خفيف وثابت، أرجله مطاط ما تخدش البلاط."),
         ("tbox", "صندوق عدة كامل", "tools", 280, "toolbox.webp", "مفكات ومفاتيح وكماشة ومتر، كل شي في مكانه."),
         ("tent", "خيمة قبة 4 أشخاص", "camping", 650, "tent.webp", "مقاومة للمطر والهواء، تنصب في عشر دقايق."),
         ("case", "شنطة سفر كبيرة", "travel", 380, "suitcase.webp", "صلبة بأربع عجلات وقفل أرقام."),
         ("bike", "دراجة هوائية مقاس 26", "sports", 900, "bicycle.webp", "مناسبة للكبار، فراملها جديدة."),
         ("proj", "بروجكتر صغير", "electronics", 750, "projector.webp", "HDMI ووايرلس، ينفع لسهرة أو عرض في مجلس."),
         ("vacu", "مكنسة كهربائية عمودية", "cleaning", 420, "vacuum.webp", "لاسلكية وخفيفة، للسجاد والكنب."),
     ]},
    {"user": "istiara_official", "name": "استعارة (تجريبي)", "kind": "org", "org_type": "أخرى", "off": (-300, 300),
     "items": [
         ("whch", "كرسي متحرك", "medical", 1200, "wheelchair.webp", "قابل للطي، لمن يحتاجه بعد عملية أو لزيارة كبير سن."),
         ("tabl", "طاولة قابلة للطي", "events", 350, "table.webp", "طول مترين، للمناسبات والعزايم."),
         ("fryr", "قلاية هوائية", "kitchen", 400, "airfryer.webp", "سعة 5 لتر، نظيفة ومجربة."),
         ("book", "كتب مدرسية للثانوي", "books", 120, "books.webp", "فيزياء وكيمياء وأحياء، نظيفة بدون كتابة."),
         ("strl", "عربة أطفال", "kids", 700, "stroller.webp", "تنطوي بيد وحدة، مناسبة من الولادة."),
     ]},
]


def ensure(db) -> bool:
    """يضيف حسابات العرض وأغراضها لو ناقصة. يرجّع True إذا تغيّر شي (يحتاج حفظ)."""
    changed = False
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
        have = {i["id"] for i in db["items"]}
        for k, (key, name, cat, value, photo, desc) in enumerate(acc["items"]):
            iid = f"idemo-{key}"
            if iid in have:
                continue
            db["items"].append({"id": iid, "owner": u["id"], "name": name, "cat": cat, "desc": desc, "value": value,
                                "coll": value >= 300, "dep": store.deposit(value), "maxDays": 3 + k % 5, "aud": "all",
                                "photo": f"demo:{photo}", "cleanedOn": store.today().isoformat()})
            changed = True
    return changed
