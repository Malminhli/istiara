# توزيع مهام مشروع «استعارة» — فريق SoildX

> آخر تحديث: 6 ديسمبر 2026 · موعد التسليم: 24 ديسمبر 2026
> الموقع: https://istiara.streamlit.app · الكود: https://github.com/Malminhli/istiara

المشروع خلص، والمطلوب الحين **مراجعة وفهم كود البايثون** بدون تعديل.
واجهة Streamlit مو مطلوبة منكم (بتوجيه الأستاذ)، فالتقسيم على منطق البايثون بس:
`core/store.py` و`core/maps.py`.

ملفات المراجعة والتجربة لكل واحد في مجلد [`review/`](review/README.md)، ومخطط الموقع كامل في [`review/flowchart.png`](review/flowchart.png).

| العضو | المجلد | الجزء |
|---|---|---|
| **محمد** (القائد) | `review/01_mohammed/` | المحادثات، وعدّاد التوفير، والتنبيهات + الـ Flowchart والبوستر والعرض |
| **فارس** | `review/02_faris/` | الحفظ وقاعدة البيانات، والحسابات وكلمات السر، والجلسات |
| **ساري** | `review/03_sari/` | الخرائط والأحياء، والمسافة، ومين جارك |
| **عماد** | `review/04_imad/` | التصنيفات، ومراحل الطلب، والتواريخ والضمان، ومين يشوف الغرض |

## الدوال لكل واحد

**محمد:** `tkey` · `tparse` · `my_threads` · `unread_in` · `unread_all` · `mark_read` · `send_msg` · `mizan` · `notes`

**فارس:** `new_id` · `empty` · `Conflict` · `configure` · `_sql` · `load` · `save` · `put_photo` · `get_photo` · `_hash` · `norm_username` · `create_user` · `check_login` · `new_session` · `session_uid` · `end_session`

**ساري:** من `maps.py`: `districts` · `names` · `_inside` · `which_hood` · `get` · `_base` · `spot_map` · `gmaps` — ومن `store.py`: `loc_of` · `hood_of` · `my_loc` · `meters` · `dist` · `far` · `dist_txt` · `same_hood`

**عماد:** `today` · `add_days` · `diff` · `fmt_short` · `fmt_long` · `day_txt` · `gen_code` · `deposit` · `user` · `item` · `req` · `avg_rating` · `rate_txt` · `ongoing` · `busy` · `late` · `can_see` · `can_see_need` · `status_of` + الثوابت `CATS` · `ANS` · `COLL` · `PLACES` · `AUD` · `STATUS`

## لازم الكل يفهمه: مسار الإعارة كامل

1. الضيف يفتح الموقع ← يختار حيّه ← يشوف الأغراض حوله (ساري: المسافة · عماد: مين يشوف).
2. ينشئ حساب ← كلمة السر تنحفظ بصمة (فارس) ← يحط الدبوس على بيته (ساري).
3. يفتح غرض ← يطلبه بالمدة ومكان التسليم ويوافق على الضمان (عماد).
4. صاحب الغرض يوافق ← يطلع رمز التسليم (عماد: `gen_code`) ← يوصله تنبيه (محمد).
5. المستعير يكتب الرمز ويرفع صورتين ← الطلب يصير «تم التسليم» (فارس: الحفظ والصور).
6. وقت الإرجاع: صور وسؤال «لو ما لقيته هنا، وش كنت بتسوي؟» ← رمز الإرجاع.
7. صاحب الغرض يكتب رمز الإرجاع ويحدد الحالة ← الضمان يرجع أو يصير له (عماد: `COLL`).
8. الطرفين يقيّمون بعض ← يتحدث عدّاد التوفير (محمد: `mizan`).

وطول الوقت: المحادثة بين الطرفين (محمد)، و«اطلب بدون حرج» مع «كم يبعد عني» (ساري + عماد).
