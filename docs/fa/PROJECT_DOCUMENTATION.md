# مستندات کامل پروژهٔ مدیریت ساختمان

نسخه: ۱٫۰ · آخرین به‌روزرسانی: ۱۴۰۵/۰۹/۱۵ · نگه‌دارنده: HadiJad

این سند همهٔ بخش‌های پروژه را توضیح می‌دهد تا کسی که آن را ننوشته هم بتواند
نگهداری، توسعه و راه‌اندازی کند. نسخهٔ انگلیسی در
[docs/en/PROJECT_DOCUMENTATION.md](../en/PROJECT_DOCUMENTATION.md) است.

---

## فهرست

۱. [هدف و دامنه](#۱-هدف-و-دامنه)
۲. [نمای کلی امکانات](#۲-نمای-کلی-امکانات)
۳. [نقش‌ها و دسترسی‌ها](#۳-نقشها-و-دسترسیها)
۴. [پشتهٔ فناوری](#۴-پشتهٔ-فناوری)
۵. [ساختار مخزن](#۵-ساختار-مخزن)
۶. [چرخهٔ یک درخواست](#۶-چرخهٔ-یک-درخواست)
۷. [مدل داده](#۷-مدل-داده)
۸. [منطق کاری](#۸-منطق-کاری)
۹. [نقشهٔ URL و Viewها](#۹-نقشهٔ-url-و-viewها)
۱۰. [قالب‌ها و فرانت‌اند](#۱۰-قالبها-و-فرانتاند)
۱۱. [فایل‌های استاتیک](#۱۱-فایلهای-استاتیک)
۱۲. [پنل ادمین جنگو](#۱۲-پنل-ادمین-جنگو)
۱۳. [مرجع تنظیمات](#۱۳-مرجع-تنظیمات)
۱۴. [مایگریشن‌های دیتابیس](#۱۴-مایگریشنهای-دیتابیس)
۱۵. [تست‌ها](#۱۵-تستها)
۱۶. [توسعهٔ محلی](#۱۶-توسعهٔ-محلی)
۱۷. [راه‌اندازی عملیاتی](#۱۷-راهاندازی-عملیاتی)
۱۸. [بهره‌برداری: به‌روزرسانی، پشتیبان، بازیابی](#۱۸-بهرهبرداری-بهروزرسانی-پشتیبان-بازیابی)
۱۹. [امنیت و حریم خصوصی](#۱۹-امنیت-و-حریم-خصوصی)
۲۰. [رفع اشکال](#۲۰-رفع-اشکال)
۲۱. [محدودیت‌ها و نقشهٔ راه](#۲۱-محدودیتها-و-نقشهٔ-راه)
۲۲. [مشارکت و مجوز](#۲۲-مشارکت-و-مجوز)

---

## ۱. هدف و دامنه

این سامانه امور مالی یک ساختمان مسکونی را مدیریت می‌کند:

- چه کسی در هر واحد زندگی می‌کند؛
- شارژ ماهانهٔ هر واحد چقدر است؛
- هزینه‌های مشترک ساختمان چیست و چگونه تقسیم می‌شود؛
- هر پرداخت بابت کدام بدهی انجام شده است؛
- کدام بدهی‌ها هنوز پرداخت نشده‌اند.

برنامه عمداً **تک‌ساختمان** است؛ لایهٔ چندسازمانی ندارد. هر نصب به یک ساختمان
(یک دیتابیس SQLite) خدمت می‌کند. مبالغ به‌صورت عدد صحیح و به **ریال** ذخیره
می‌شوند.

## ۲. نمای کلی امکانات

| حوزه | امکان |
|---|---|
| واحدها | ثبت/ویرایش/حذف واحد، مالک/مستاجر/خالی، متراژ، تعداد نفرات، موبایل، کارت بانکی و اتصال به حساب کاربری |
| شارژ ماهانه | یک شارژ برای هر واحد در هر ماه شمسی، ذخیرهٔ مبلغ همان زمان، محدودهٔ تاریخ شروع |
| هزینه‌های ساختمان | ۷ عنوان/نوع، پیوست تصویری اختیاری، ویرایش و حذف |
| تقسیم هزینه | مساوی، متراژ، تعداد نفرات (در همان هزینه) یا پرداخت مستقیم از صندوق |
| پرداخت‌ها | تصویر رسید، شماره کارت، شماره پیگیری، متن پیامک، تاریخ و ساعت شمسی |
| کنترل بدهی | اتصال به بدهی مشخص، جلوگیری از بیش‌پرداخت و ثبت تکراری |
| گزارش‌ها | جدول پرداخت‌نشده‌ها به تفکیک واحد/هزینه و جزئیات AJAX |
| پشتیبانی قدیمی | تخصیص دستی پرداخت‌های بدون اتصال |
| حساب‌ها | نقش مدیر/کارمند و ساکن، تغییر رمز، خروج خودکار پس از ۱۵ دقیقه |
| حریم خصوصی | ارائهٔ رسیدها با کنترل ورود، اسرار در محیط، پاک‌سازی داده با یک فرمان |

## ۳. نقش‌ها و دسترسی‌ها

| قابلیت | ساکن | مدیر/کارمند |
|---|---|---|
| ورود، خروج، تغییر رمز خود | ✅ | ✅ |
| صفحهٔ خانه | قوانین ساختمان | کارت‌های آماری |
| فهرست/ایجاد/ویرایش/حذف واحد | ❌ | ✅ |
| تراکنش‌های واحد خود | ✅ | ✅ (همهٔ واحدها) |
| ثبت پرداخت برای واحد خود | ✅ | ✅ (هر واحد) |
| ویرایش/حذف پرداخت خود | ✅ | ✅ (همه) |
| فهرست/ایجاد/ویرایش/حذف هزینه | ❌ | ✅ |
| ریز تقسیم هزینه | ❌ | ✅ |
| فهرست/ایجاد/حذف شارژ ماهانه | ❌ | ✅ |
| گزارش پرداخت‌نشده | فقط واحد خود | همهٔ واحدها |
| تخصیص دستی | ❌ | ✅ |
| API شماره کارت | فقط واحد خود | هر واحد |
| فایل رسید/پیوست | رسیدهای خود + پیوست هزینه‌ها | همه |
| ادمین جنگو | ❌ | فقط کارکنان |

جزئیات پیاده‌سازی:

- `Unit.user` از نوع `OneToOneField` است؛ هر حساب ساکن حداکثر به یک واحد وصل
  می‌شود و Viewها واحد او را با `request.user.unit` پیدا می‌کنند.
- صفحات مدیریتی با `@staff_member_required` محافظت می‌شوند؛ کاربر غیرمجاز به
  ورود هدایت یا با خطای ۴۰۳ رد می‌شود.
- محدودسازی ساکن در سطح Query انجام می‌شود، نه فقط در قالب.
- `protected_media` ورود، مسیر فایل و مالکیت را بررسی می‌کند. پیوست هزینه‌ها
  برای همهٔ کاربران واردشده و رسیدها فقط برای واحد مالک و کارکنان قابل مشاهده
  است.

## ۴. پشتهٔ فناوری

| جزء | نسخه / توضیح |
|---|---|
| پایتون | ۳٫۱۲ به بالا (تست‌شده با ۳٫۱۴) |
| جنگو | 6.0.6 |
| دیتابیس | SQLite 3 (پیش‌فرض) |
| سرور WSGI | Gunicorn 27 |
| پروکسی معکوس | Nginx |
| تصاویر | Pillow 13 |
| تاریخ شمسی | jdatetime 6.1 |
| تاریخ نسبی | python-dateutil 4 |
| فرانت‌اند | Bootstrap 5، Font Awesome Free 5.15.4، jQuery، تاریخ‌گزین و ساعت‌گزین فارسی |
| سیستم‌عامل هدف | Ubuntu 24.04 LTS |

وابستگی‌ها در `requirements.txt` با نسخهٔ ثابت آمده‌اند.

## ۵. ساختار مخزن

```text
apartment-management/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── LICENSE
├── README.md / README.fa.md
├── Project_apartment_management/      # بستهٔ پروژهٔ جنگو
│   ├── settings.py                    # تنظیمات مبتنی بر محیط
│   ├── urls.py                        # ادمین، مدیای محافظت‌شده، URLهای اپ
│   ├── asgi.py / wsgi.py
├── apartment/                         # تنها اپ جنگو
│   ├── models.py                      # ۵ مدل دامنه
│   ├── views.py                       # صفحات، APIها، مدیای محافظت‌شده
│   ├── urls.py                        # نقشهٔ URL اپ
│   ├── admin.py                       # ادمین Unit و Transaction
│   ├── debt_calculator.py             # محاسبهٔ مرکزی بدهی
│   ├── widgets.py                     # ویجت ساعت فارسی
│   ├── context_processors.py          # نام و کارت ساختمان
│   ├── tests.py                       # ۲۰ تست خودکار
│   ├── migrations/                    # ۲۲ مایگریشن
│   ├── management/commands/reset_data.py
│   ├── templatetags/jalali_tags.py
│   ├── templates/
│   │   ├── base.html
│   │   └── apartment/*.html
│   └── static/
│       ├── apartment/                 # بوت‌استرپ، جی‌کوئری، تاریخ‌گزین، فونت
│       └── persian-timepicker/
├── deploy/
│   ├── install_ubuntu.sh
│   ├── apartment.service.template
│   ├── nginx.conf.template
│   ├── gunicorn.conf.py
│   ├── backup.sh
│   └── restore.sh
├── docs/en/ , docs/fa/
├── media/                             # آپلودها (در Git نیست)
├── staticfiles/                       # خروجی collectstatic (در Git نیست)
└── db.sqlite3                         # دیتابیس محلی (در Git نیست)
```

## ۶. چرخهٔ یک درخواست

```text
مرورگر
  │ HTTPS
  ▼
Nginx (TLS، فایل استاتیک، پروکسی معکوس)
  │ http://127.0.0.1:8000
  ▼
Gunicorn (چند Worker)
  │ WSGI
  ▼
Django
  ├── URL resolver (project → apartment)
  ├── میدل‌ورهای احراز هویت / CSRF / نشست
  ├── View (بررسی ورود/کارمند، Query، منطق کاری)
  ├── قالب (HTML راست‌به‌چپ)
  └── SQLite (db.sqlite3)        media/ (آپلودهای خصوصی)
```

Nginx فقط `/static/` را مستقیم سرو می‌کند. همهٔ مسیرها از جمله `/media/` به
جنگو می‌روند تا دسترسی به رسیدها کنترل شود.

## ۷. مدل داده

همهٔ جدول‌ها با مایگریشن‌های اپ `apartment` ساخته می‌شوند.

### ۷.۱ Unit (جدول `apartment_unit`)

| فیلد | نوع | توضیح |
|---|---|---|
| `unit_number` | عدد صحیح مثبت، یکتا | کلید مرتب‌سازی |
| `first_name`، `last_name` | متن ۱۰۰ | نام ساکن |
| `mobile` | متن ۱۵ | آزاد |
| `resident_type` | متن ۱۰ | `owner` / `tenant` / `vacant` |
| `family_members_count` | عدد کوچک مثبت | مقدار پیش‌فرض تقسیم «نفرات»؛ مقدار هر هزینه اولویت دارد |
| `area` | اعشاری(۶٬۲) | متر مربع |
| `bank_card_number` | متن ۱۹ | کارت ساکن |
| `monthly_charge` | عدد بزرگ مثبت، پیش‌فرض ۱٬۰۰۰٬۰۰۰ | مبلغ پیش‌فرض شارژهای جدید |
| `charge_start_date` | تاریخ، اختیاری | قبل از آن شارژی محاسبه نمی‌شود |
| `user` | OneToOne به User، اختیاری | حساب ساکن |
| `created_at`، `updated_at` | تاریخ‌وزمان | خودکار |

### ۷.۲ UnitMonthlyCharge (جدول `apartment_unitmonthlycharge`)

| فیلد | نوع | توضیح |
|---|---|---|
| `unit` | FK به Unit، آبشاری | |
| `jalali_year`، `jalali_month` | عدد کوچک مثبت | ماه ۱ تا ۱۲ |
| `charge_date` | تاریخ میلادی | اولین روز ماه شمسی |
| `amount` | عدد بزرگ مثبت | مبلغ همان زمان |
| `created_at`، `updated_at` | تاریخ‌وزمان | |

قید: `unique(unit, jalali_year, jalali_month)`.
خصوصیات محاسباتی: `calculated_paid_amount`، `remaining_debt`، `is_paid`،
`payment_status` (پرداخت‌نشده/ناقص/تسویه/بیش‌پرداخت)، `title`.

### ۷.۳ BuildingExpense (جدول `apartment_buildingexpense`)

| فیلد | نوع | توضیح |
|---|---|---|
| `title` | متن ۲۰۰ با گزینه | یکی از ۷ عنوان فارسی |
| `amount` | عدد بزرگ ≥ ۰ | مبلغ کل ریال |
| `expense_type` | متن ۲۰ | آب، برق، گاز، موتورخانه، نظافت، شارژ، متفرقه |
| `description` | متن، اختیاری | |
| `attachment` | تصویر در `media/expenses/` | اختیاری |
| `date` | تاریخ میلادی | |
| `time` | زمان، اختیاری | |
| `split_method` | متن ۲۰ | مساوی، متراژ، نفرات، مستقیم |
| `created_at`، `updated_at` | تاریخ‌وزمان | |

### ۷.۴ UnitExpenseShare (جدول `apartment_unitexpenseshare`)

| فیلد | نوع | توضیح |
|---|---|---|
| `expense` | FK به BuildingExpense، آبشاری | |
| `unit` | FK به Unit، آبشاری | |
| `share_amount` | عدد بزرگ مثبت | بدهی این واحد به ریال |
| `members_count` | عدد صحیح مثبت، اختیاری | مقدار زمان تقسیم «نفرات» |
| `created_at`، `updated_at` | تاریخ‌وزمان | |

قید: `unique(expense, unit)`. خصوصیات محاسباتی مشابه شارژ ماهانه.

### ۷.۵ Transaction (جدول `apartment_transaction`)

| فیلد | نوع | توضیح |
|---|---|---|
| `unit` | FK به Unit، آبشاری | واحد پرداخت‌کننده |
| `expense_share` | FK به UnitExpenseShare با `PROTECT`، اختیاری | یک نوع بدهی |
| `monthly_charge` | FK به UnitMonthlyCharge با `PROTECT`، اختیاری | نوع دیگر بدهی |
| `amount` | عدد بزرگ مثبت | مبلغ پرداخت ریال |
| `transaction_type` | متن ۲۰ | همان گزینه‌های نوع هزینه |
| `card_number` | متن ۱۶ | کارت پرداخت‌کننده |
| `transaction_date` | تاریخ میلادی | در UI شمسی |
| `transaction_time` | زمان | |
| `receipt_image` | تصویر در `media/transactions/` | در فرم الزامی |
| `tracking_code` | عدد بزرگ، اختیاری | مرجع بانکی |
| `sms_text` | متن، اختیاری | پیامک بانکی |
| `created_at` | تاریخ‌وزمان | |

`clean()` مدل این قواعد را اعمال می‌کند:

۱. دقیقاً یکی از `expense_share` یا `monthly_charge` مقدار داشته باشد؛
۲. واحد تراکنش با واحد بدهی یکی باشد؛
۳. `transaction_type` با `expense_type` هزینه یکی باشد؛
۴. پرداخت متصل به شارژ ماهانه حتماً نوع `charge` داشته باشد.

### ۷.۶ روابط

```text
auth.User 1 ──── 0..1 Unit
Unit 1 ──── * UnitMonthlyCharge 1 ──── * Transaction
Unit 1 ──── * UnitExpenseShare  * ──── 1 BuildingExpense
Unit 1 ──── * Transaction
Transaction * ──── 0..1 UnitExpenseShare
Transaction * ──── 0..1 UnitMonthlyCharge
```

`PROTECT` روی کلیدهای پرداخت دلیل آن است که حذف واحد یا هزینه ابتدا باید
تراکنش‌های مرتبط را حذف کند (Viewها این کار را انجام می‌دهند).

### ۷.۷ جدول قدیمی

نسخه‌های قدیمی جدول تخت `unit_share_details` داشتند. این جدول جزو ساختار فعلی
نیست. فرمان `reset_data` در صورت وجود آن را حذف می‌کند تا دادهٔ شخصی باقی
نماند.

## ۸. منطق کاری

### ۸.۱ ساخت شارژ ماهانه

View: `create_monthly_charges` (فقط کارکنان).

۱. سال و ماه شمسی و مبلغ ثابت اختیاری خوانده می‌شود.
۲. اولین روز ماه شمسی به میلادی تبدیل و در `charge_date` ذخیره می‌شود.
۳. برای هر واحد:
   - اگر `charge_start_date` واحد بعد از این ماه باشد، رد می‌شود؛
   - اگر مبلغ وارد شده باشد همان، وگرنه `unit.monthly_charge` استفاده می‌شود؛
   - با `get_or_create(unit, jalali_year, jalali_month)` ساخته می‌شود.
۴. شارژهای موجود تغییر نمی‌کنند و فقط ماه‌های جدید ساخته می‌شوند.

چون مبلغ در `UnitMonthlyCharge.amount` کپی می‌شود، تغییر بعدی
`Unit.monthly_charge` ماه‌های گذشته را عوض نمی‌کند.

### ۸.۲ تقسیم هزینهٔ ساختمان

Viewهای `add_building_expense` و `expense_edit` یک الگوریتم دارند.

| روش | فرمول |
|---|---|
| `equal` | `مبلغ ÷ تعداد واحدها` |
| `area` | `مبلغ ÷ مجموع متراژ × متراژ واحد` |
| `members` | `مبلغ ÷ مجموع نفرات واردشده × نفرات واحد` |
| `direct` | `۰` برای همه (از صندوق پرداخت شده و بدهی نیست) |

هر سهم به عدد صحیح ریال گرد و در `UnitExpenseShare` ذخیره می‌شود. در روش
`members` فرم مقادیر `members_<unit_id>` را می‌فرستد و همان مقدار در
`UnitExpenseShare.members_count` ذخیره می‌شود؛ `family_members_count` واحد
برای آن هزینه استفاده نمی‌شود.

ویرایش هزینه، سهم **همهٔ** واحدها را دوباره حساب می‌کند و اتصال پرداخت‌ها را
حفظ می‌کند. اگر سهم جدید از مبلغ پرداخت‌شده کمتر شود، `remaining_debt` صفر
می‌شود (بازپرداخت خودکار وجود ندارد).

### ۸.۳ محاسبهٔ بدهی

تابع مرکزی: `apartment/debt_calculator.py::calculate_unit_debts`.

ورودی: `unit` و بازهٔ اختیاری `start_date`/`end_date` (شمسی یا میلادی).

۱. همهٔ `UnitMonthlyCharge`های واحد به ترتیب تاریخ خوانده می‌شوند.
۲. پرداخت‌های متصل با یک Query تجمیع می‌شوند (`Transaction.monthly_charge_id`).
۳. شارژهای قبل از `charge_start_date` یا خارج از بازه حذف می‌شوند.
۴. `remaining = max(0, amount − paid)`.
۵. `UnitExpenseShare`ها با هزینه‌شان خوانده می‌شوند؛ هزینه‌های `direct`، سهم
   صفر و خارج از بازه رد می‌شوند.
۶. پرداخت‌های متصل تجمیع می‌شوند (`Transaction.expense_share_id`).
۷. خروجی: `debts`، `status`، `has_any_debt`، `total_debt`.

**قاعدهٔ استقلال:** هر پرداخت فقط برای همان بدهی‌ای شمرده می‌شود که به آن
وصل است. هیچ منطق FIFO، انتقال بین ماه‌ها یا «قدیمی‌ترین بدهی اول» وجود ندارد.

### ۸.۴ ثبت پرداخت

View: `transaction_create`.

۱. تعیین واحد: کارمند از فرم، ساکن از `request.user.unit`.
۲. ساخت فهرست بدهی‌های باز (مانده > ۰).
۳. بررسی تعلق بدهی به واحد و اینکه هزینهٔ `direct` نباشد.
۴. تبدیل ارقام فارسی/عربی و جداکنندهٔ هزارگان مبلغ.
۵. رد مبلغ ≤ ۰ و مبلغ > مانده بدهی.
۶. تبدیل تاریخ شمسی به میلادی.
۷. رد ثبت تکراری: واحد، مبلغ، تاریخ، ساعت، بدهی (و شماره پیگیری در صورت وجود).
۸. اجرای `Transaction.full_clean()` و `save()`.
۹. نمایش پیام با ماندهٔ جدید.

### ۸.۵ تخصیص دستی پرداخت‌های قدیمی

View: `transaction_allocation_view` (فقط کارکنان).

- پرداخت‌هایی که هر دو فیلد `expense_share` و `monthly_charge` آن‌ها خالی است
  نمایش داده می‌شوند.
- تراکنش انتخاب‌شده باید هنوز بدون اتصال باشد.
- برای سهم هزینه، نوع تراکنش باید با نوع هزینه یکی باشد.
- برای شارژ ماهانه، نوع تراکنش باید `charge` باشد.
- مبلغ نباید از مانده بدهی بیشتر باشد.
- یک FK تنظیم و دیگری خالی می‌شود، سپس `full_clean()` اجرا می‌شود.

### ۸.۶ قواعد حذف

| عمل | نتیجه |
|---|---|
| حذف تراکنش | پرداخت حذف و بدهی دوباره باز می‌شود |
| حذف شارژ ماهانه | ابتدا پرداخت‌های متصل و سپس شارژ حذف می‌شوند |
| حذف هزینه | پرداخت‌های سهم‌ها حذف، سهم‌ها آبشاری و هزینه پاک می‌شوند |
| حذف واحد | تراکنش‌های واحد حذف و سپس سهم‌ها/شارژها/واحد پاک می‌شوند |

### ۸.۷ تاریخ، عدد و زمان

- همهٔ تاریخ‌های دیتابیس میلادی‌اند (`DateField`) و UI با `jdatetime` شمسی
  نمایش می‌دهد.
- `clean_persian_numbers()` ارقام `۰۱۲۳۴۵۶۷۸۹` و `٠١٢٣٤٥٦٧٨٩` را به ASCII
  تبدیل می‌کند.
- مبالغ `,` و `٬` را می‌پذیرند.
- فیلتر شمسی قالب `to_jalali` است (`{% load jalali_tags %}`).
- زمان به‌صورت `TimeField` ساده ذخیره می‌شود؛ ساعت‌گزین فارسی `HH:MM` می‌فرستد.
- نشست پس از ۱۵ دقیقه بی‌فعالیتی و با بستن مرورگر منقضی می‌شود.

## ۹. نقشهٔ URL و Viewها

| URL | نام | View | دسترسی |
|---|---|---|---|
| `/login/` | `login` | `login_view` | عمومی |
| `/logout/` | `logout` | `logout_view` | همه (بهتر است POST) |
| `/` | `home` | `home` | واردشده |
| `/units/` | `unit_list` | `unit_list_view` | کارکنان |
| `/units/create/` | `unit_create` | `unit_create_view` | کارکنان |
| `/units/<pk>/edit/` | `unit_update` | `unit_update_view` | کارکنان |
| `/units/<pk>/delete/` | `unit_delete` | `unit_delete_view` | کارکنان، POST |
| `/transactions/` | `transaction_list` | `transaction_list` | واردشده + محدوده |
| `/transactions/create/` | `transaction_create` | `transaction_create` | واردشده + محدوده |
| `/transactions/<pk>/edit/` | `transaction_update` | `transaction_update` | واردشده + مالک |
| `/transactions/<pk>/delete/` | `transaction_delete` | `transaction_delete` | واردشده + مالک |
| `/transactions/api/card-numbers/` | `transaction_card_numbers_api` | JSON | واردشده + محدوده |
| `/ajax/unit-card/<unit_id>/` | `get_unit_card` | JSON | واردشده + مالک |
| `/transaction-debts/` | `transaction_debts_api` | JSON بدهی‌ها | واردشده + محدوده |
| `/api/debts/` | `transaction_debts_api` | همان JSON | واردشده + محدوده |
| `/expenses/` | `expense_list` | `expense_list` | کارکنان |
| `/expenses/create/` | `expense_create` | `add_building_expense` | کارکنان |
| `/expenses/edit/<pk>/` | `expense_edit` | `expense_edit` | کارکنان |
| `/expenses/delete/<pk>/` | `expense_delete` | `expense_delete` | کارکنان |
| `/expenses/<expense_id>/distribution/` | `expense_distribution` | `expense_distribution_detail` | کارکنان |
| `/reports/unpaid/` | `unpaid_report` | `unpaid_reports_view` | واردشده + محدوده |
| `/ajax/unpaid-detail/` | `unpaid_detail_api` | JSON | واردشده + محدوده |
| `/transaction-allocation/` | `transaction_allocation` | `transaction_allocation_view` | کارکنان |
| `/monthly-charges/` | `monthly_charge_list` | `monthly_charge_list` | کارکنان |
| `/monthly-charges/create/` | `create_monthly_charges` | `create_monthly_charges` | کارکنان |
| `/monthly-charges/delete/<pk>/` | `monthly_charge_delete` | `monthly_charge_delete` | کارکنان، POST |
| `/password-change/` | `password_change` | `PasswordChangeView` | واردشده |
| `/password-change/done/` | `password_change_done` | صفحهٔ موفقیت | واردشده |
| `/media/<path>` | `protected_media` | `protected_media` | واردشده + مالکیت |
| `/admin/` | — | ادمین جنگو | کارکنان |

ساختار پاسخ APIها:

- `transaction_debts_api`: `unit_id`، `unit_number`،
  `building_expenses[]`، `building_expenses_summary{share,paid,remaining}`،
  `charge{share,paid,remaining,debts[]}`، `has_*_debt`، `total_debt`.
- `unpaid_detail_api`: `unit_number`،
  `unpaid_items[{title,date,total_amount,share_amount,remaining_debt}]`،
  `grand_total_debt` (رشتهٔ قالب‌بندی‌شده).
- `transaction_card_numbers_api`: `{card_numbers: [...]}` یکتا و جدیدترین اول.

## ۱۰. قالب‌ها و فرانت‌اند

| قالب | کاربرد |
|---|---|
| `base.html` | پوستهٔ RTL، تم تیره، سایدبار، ساعت شمسی زنده، پیام‌ها |
| `apartment/home.html` | کارت‌های داشبورد مدیر / قوانین ساکن |
| `apartment/rules_list.html` | قوانین ساختمان + کارت صندوق (از محیط) |
| `apartment/login.html` | صفحهٔ ورود مستقل |
| `apartment/unit_list.html` | فهرست واحدها و تأیید حذف |
| `apartment/unit_create.html`، `unit_update.html` | فرم واحد |
| `apartment/transaction_list.html` | جدول فیلترشدنی پرداخت‌ها |
| `apartment/transaction_create.html` | انتخاب بدهی، مبلغ، کارت، تاریخ/ساعت، رسید، پیامک |
| `apartment/transaction_edit.html` | ویرایش پرداخت و پیش‌نمایش رسید |
| `apartment/transaction_allocation.html` | اتصال پرداخت‌های قدیمی به بدهی |
| `apartment/expense_list.html` | جدول هزینه‌ها + لینک پیوست |
| `apartment/expense_create.html`، `expense_edit.html` | فرم هزینه، روش تقسیم، نفرات هر واحد |
| `apartment/expense_distribution.html` | ریز سهم واحدها |
| `apartment/expense_confirm_delete.html` | تأیید حذف |
| `apartment/monthly_charge_list.html` | جدول شارژها + حذف |
| `apartment/create_monthly_charges.html` | فرم سال/ماه/مبلغ |
| `apartment/unpaid_report.html` | جدول خانه‌های پرداخت‌نشده + مودال AJAX |
| `apartment/password_change.html`، `password_change_done.html` | رابط احراز هویت |

رفتار فرانت‌اند:

- `base.html` سایدبار را باز/بسته می‌کند و تاریخ/ساعت شمسی را هر ثانیه با
  `Intl.DateTimeFormat('fa-IR', {calendar:'persian'})` به‌روز می‌کند.
- `transaction_create.html` با انتخاب واحد، `/transaction-debts/` را صدا
  می‌زند، بدهی‌های باز را نشان می‌دهد، پیشنهاد شماره کارت را پر می‌کند و
  شناسهٔ بدهی را در فیلد مخفی می‌گذارد.
- `transaction_list.html` از تاریخ‌گزین شمسی استفاده می‌کند و تاریخ شمسی
  می‌فرستد؛ سرور تبدیل می‌کند.
- `money.js`، `unit.js`، `transaction-filter.js` کمک‌کننده‌های قالب‌بندی و AJAX
  هستند.
- `persian-timepicker/` ساعت‌گزین ۲۴ساعتهٔ سبک برای فرم‌ها و ادمین است.

## ۱۱. فایل‌های استاتیک

| مسیر | محتوا | مجوز |
|---|---|---|
| `css/bootstrap.min.css`، `js/bootstrap.bundle.min.js` | Bootstrap 5 | MIT |
| `css/fontawesome.min.css`، `webfonts/` | Font Awesome Free 5.15.4 | CC BY 4.0 / OFL / MIT |
| `js/jquery.min.js` | jQuery | MIT |
| `js/persian-date.min.js`، `js/persian-datepicker.min.js` و CSS | تاریخ‌گزین فارسی | مطابق پروژهٔ اصلی |
| `persian-timepicker/` | ساعت‌گزین و فونت وزیرمتن | مطابق مجوز فونت |
| `js/jalali.js`، `jalali2.js`، `money.js`، `unit.js`، `unit1.js`، `transaction-filter.js` | کمک‌کننده‌های برنامه | پروژه |

فایل‌های **Font Awesome Pro** قبلی به دلیل مجوز تجاری حذف و نسخهٔ رایگان
جایگزین شدند. در محیط عملیاتی `collectstatic` را اجرا کنید.

## ۱۲. پنل ادمین جنگو

`apartment/admin.py` ثبت می‌کند:

- **Unit**: نمایش شماره/نام/نوع/موبایل/متراژ، فیلتر نوع، جستجو بر
  شماره/نام/موبایل.
- **Transaction**: نمایش واحد/نوع/مبلغ/تاریخ، فیلتر نوع/تاریخ، جستجوی شماره
  واحد/کارت و ویجت ساعت فارسی.

ادمین برای ورود دسته‌ای داده و اتصال `Unit.user` مناسب است. BuildingExpense،
UnitExpenseShare و UnitMonthlyCharge در ادمین ثبت نشده‌اند و از UI برنامه (یا
Shell) مدیریت می‌شوند. این کار در آینده قابل گسترش است.

## ۱۳. مرجع تنظیمات

تنظیمات از متغیرهای محیطی و در صورت وجود، فایل `.env` در ریشهٔ پروژه خوانده
می‌شوند. نمونه در `.env.example` است.

| متغیر | پیش‌فرض | معنا |
|---|---|---|
| `DJANGO_SECRET_KEY` | در `DEBUG=False` الزامی | کلید امنیتی |
| `DJANGO_DEBUG` | `False` | حالت اشکال‌زدایی؛ در عملیاتی هرگز True نباشد |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,[::1]` | میزبان‌های مجاز با کاما |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | خالی | مبدأهای کامل HTTPS |
| `DJANGO_DB_PATH` | `<project>/db.sqlite3` | فایل SQLite |
| `DJANGO_DB_TIMEOUT` | `20` | مهلت قفل SQLite (ثانیه) |
| `DJANGO_LANGUAGE_CODE` | `fa-ir` | زبان جنگو |
| `DJANGO_TIME_ZONE` | `Asia/Tehran` | منطقهٔ زمانی |
| `DJANGO_SESSION_COOKIE_AGE` | `900` | ثانیهٔ نشست بی‌فعال |
| `DJANGO_SESSION_EXPIRE_AT_BROWSER_CLOSE` | `True` | بستن مرورگر = خروج |
| `DJANGO_SECURE_SSL_REDIRECT` | `False` | اجبار HTTPS در جنگو |
| `DJANGO_SESSION_COOKIE_SECURE` | `False` | کوکی نشست فقط HTTPS |
| `DJANGO_CSRF_COOKIE_SECURE` | `False` | کوکی CSRF فقط HTTPS |
| `DJANGO_SECURE_HSTS_SECONDS` | `0` | مدت HSTS |
| `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS` | `False` | HSTS زیردامنه‌ها |
| `DJANGO_SECURE_HSTS_PRELOAD` | `False` | HSTS preload |
| `DJANGO_LOG_LEVEL` | `INFO` | سطح لاگ کنسول |
| `BUILDING_NAME` | `ساختمان من` | سربرگ و عنوان قوانین |
| `BUILDING_CARD_NUMBER` | خالی | کارت صفحهٔ قوانین |
| `BUILDING_CARD_OWNER` | خالی | نام صاحب کارت |

وقتی `DEBUG=False` باشد، تنظیمات سخت‌سازی (nosniff، DENY فریم، referrer،
هدر پروکسی SSL و در صورت فعال‌سازی HSTS/کوکی امن) اعمال می‌شوند.

## ۱۴. مایگریشن‌های دیتابیس

۲۲ مایگریشن در `apartment/migrations/`:

- `0001`–`0003`: Unit و Transaction اولیه.
- `0004`–`0007`: BuildingExpense، پیوست، زمان، روش تقسیم.
- `0008`: اتصال کاربر به واحد.
- `0009`: شمارهٔ پیگیری تراکنش.
- `0010`–`0012`: مدل شارژ ماهانه و تاریخ شروع شارژ.
- `0013`–`0016`: پاک‌سازی نوع/عنوان هزینه و گزینه‌های تراکنش.
- `0017`–`0018`: بازساخت سهم هزینه و `members_count`.
- `0019`–`0022`: گزینه‌های نهایی نوع/عنوان هزینه.

هرگز مایگریشن اعمال‌شده روی دیتابیس زنده را ویرایش نکنید؛ مایگریشن جدید
بسازید.

## ۱۵. تست‌ها

اجرا:

```bash
python manage.py test apartment
```

مجموعهٔ فعلی: **۲۰ تست**، همه موفق.

| کلاس | تمرکز |
|---|---|
| `BaseApartmentTestCase` | داده‌های مشترک |
| `CardNumbersApiTests` | احراز هویت، ۴۰۰/۴۰۴، ترتیب یکتا، جداسازی واحدها |
| `TransactionDebtsApiTests` | محاسبهٔ بدهی هزینهٔ ساختمان |
| `MonthlyChargeDebtsApiTests` | محاسبهٔ بدهی شارژ ماهانه |
| `ExpenseTitleTests` | ۷ عنوان، اعتبارسنجی، عنوان‌های قدیمی |
| `TransactionCreateTemplateTests` | ورودی آزاد کارت + datalist |
| `TransactionCreatePostTests` | ذخیرهٔ کارت جدید، پذیرش پرداخت شارژ |
| `AccessControlTests` | مسدودبودن صفحات مدیریتی، مالکیت API کارت، مدیای محافظت‌شده |

تست‌ها از SQLite در حافظه استفاده می‌کنند و به دادهٔ واقعی دست نمی‌زنند.

## ۱۶. توسعهٔ محلی

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# DJANGO_SECRET_KEY و DJANGO_DEBUG=True را تنظیم کنید

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

فرمان‌های مفید:

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic
python manage.py reset_data --yes
python manage.py dumpdata apartment --indent 2 > apartment-data.json
```

## ۱۷. راه‌اندازی عملیاتی

معماری:

```text
اینترنت → Nginx :443 (TLS) → Gunicorn 127.0.0.1:8000 → Django → SQLite
                    │
                    └── /static/ مستقیم از staticfiles/
```

نصب سریع (Ubuntu 24.04):

```bash
curl -fsSL https://raw.githubusercontent.com/HadiJad/apartment-management/main/deploy/install_ubuntu.sh -o install.sh
sudo bash install.sh
```

کارهای اسکریپت:

۱. نصب پایتون، venv، Git، Nginx، SQLite، UFW و certbot؛
۲. ساخت کاربر سیستمی `apartment` و مسیر `/opt/apartment-management`؛
۳. کلون مخزن و نصب `requirements.txt` در venv؛
۴. ساخت `.env` با کلید تصادفی و دریافت دامنه/مدیر/نام ساختمان؛
۵. اجرای `migrate`، `collectstatic` و `createsuperuser`؛
۶. نصب و راه‌اندازی سرویس `apartment.service` (Gunicorn)؛
۷. نوشتن سایت Nginx، فعال‌سازی، تست و reload؛
۸. باز کردن SSH/Nginx در UFW؛
۹. دریافت گواهی Let's Encrypt و فعال‌سازی کوکی امن + HSTS (در صورت دامنه).

روش دستی کامل، DNS، به‌روزرسانی و پشتیبان:
[docs/fa/INSTALL_UBUNTU.md](INSTALL_UBUNTU.md).

## ۱۸. بهره‌برداری: به‌روزرسانی، پشتیبان، بازیابی

### به‌روزرسانی

```bash
sudo -u apartment git -C /opt/apartment-management/app pull --ff-only
sudo -u apartment /opt/apartment-management/venv/bin/pip install -r /opt/apartment-management/app/requirements.txt
cd /opt/apartment-management/app
sudo -u apartment /opt/apartment-management/venv/bin/python manage.py migrate
sudo -u apartment /opt/apartment-management/venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart apartment
```

یا اسکریپت نصب را دوباره اجرا کنید (کد را می‌کشد و مایگریشن‌ها را اعمال
می‌کند؛ `.env` موجود حفظ می‌شود مگر `RECONFIGURE=1`).

### پشتیبان

```bash
sudo bash deploy/backup.sh              # /var/backups/apartment-management
```

شامل نسخهٔ سازگار SQLite، پوشهٔ `media/` و `.env` در یک آرشیو با دسترسی ۶۰۰
است و پس از ۱۴ روز پاک می‌شود. پیش از انتقال، رمزگذاری کنید:

```bash
openssl enc -aes-256-cbc -pbkdf2 -in apartment-*.tar.gz -out backup.enc
```

نمونهٔ cron (root):

```cron
15 2 * * * /opt/apartment-management/app/deploy/backup.sh >/var/log/apartment-backup.log 2>&1
```

### بازیابی

```bash
sudo bash deploy/restore.sh /var/backups/apartment-management/apartment-YYYYmmdd-HHMMSS.tar.gz
```

اسکریپت سرویس را متوقف، وضعیت فعلی را در
`/opt/apartment-management/rollback-<timestamp>` ذخیره، فایل‌ها را بازیابی،
مایگریشن‌ها را اعمال و سرویس را دوباره روشن می‌کند.

### لاگ‌ها

```bash
journalctl -u apartment -f
tail -f /var/log/nginx/apartment.access.log
tail -f /var/log/nginx/apartment.error.log
```

## ۱۹. امنیت و حریم خصوصی

### پیاده‌سازی‌شده

- اسرار در `.env` با دسترسی ۶۰۰، خارج از Git؛ `DEBUG=False` در عملیاتی.
- `.gitignore` فایل‌های `db.sqlite3`، `media/`، `.env`، پشتیبان‌ها و لاگ‌ها را
  کنار می‌گذارد.
- رسیدها و پیوست‌ها با `protected_media` و بررسی ورود، مسیر و مالکیت ارائه
  می‌شوند؛ `Cache-Control: private`.
- جداسازی نقش‌ها در سطح Query؛ صفحات مدیریتی با `staff_member_required`.
- محافظت CSRF در همهٔ فرم‌های POST؛ کوکی نشست HttpOnly + SameSite=Lax.
- خروج خودکار پس از ۱۵ دقیقه و با بستن مرورگر.
- اعتبارسنج‌های رمز عبور فعال.
- هدرهای امنیتی: nosniff، X-Frame-Options DENY، referrer؛ HSTS و کوکی امن
  اختیاری.
- UFW + Nginx + TLS (Let's Encrypt) در نصب خودکار.
- مخزن عمومی پاک‌سازی شده است: بدون دیتابیس، رسید، شماره کارت، نام یا اسرار.
- `reset_data` برای پاک‌سازی تکرارشدنی.

### ریسک‌های باقی‌مانده / توصیه‌ها

- **SQLite** برای یک ساختمان مناسب است اما برای نوشتن هم‌زمان زیاد مقیاس
  نمی‌گیرد. برای نصب بزرگ‌تر به PostgreSQL مهاجرت کنید.
- محدودیت نرخ درخواست/قفل ضد حملهٔ رمز وجود ندارد. `limit_req` در Nginx یا
  fail2ban اضافه کنید.
- ۲FA برای مدیران ندارد.
- تاریخچهٔ تغییرات/حذف (Audit) ندارد. `django-simple-history` را در نظر بگیرید.
- پشتیبان‌ها به‌صورت پیش‌فرض رمزگذاری نشده‌اند؛ قبل از انتقال خارج از سرور
  رمزگذاری کنید.
- رسیدها توسط Gunicorn استریم می‌شوند؛ برای فایل‌های بزرگ‌تر از
  `X-Accel-Redirect` نginx پس از همان بررسی دسترسی استفاده کنید.
- مدیا فقط برای کاربران واردشده است، اما هر کاربر واردشده می‌تواند پیوست
  هزینه‌ها را ببیند. اگر فاکتورها محرمانه‌اند، `protected_media` را تغییر دهید.
- به‌روزرسانی منظم `pip` و سیستم‌عامل و پیگیری نسخه‌های امنیتی جنگو.
- ساعت سرور و منطقهٔ زمانی `Asia/Tehran` را درست نگه دارید.

### چک‌لیست پاک‌سازی پیش از تحویل سرور

۱. `sudo bash deploy/backup.sh` (اگر داده هنوز به‌صورت خصوصی لازم است).
۲. `python manage.py reset_data --yes` (یا `--keep-users`).
۳. پشتیبان‌ها را از سرور حذف کنید (`/var/backups/apartment-management`) و
   هر نسخهٔ `.env` را پاک کنید.
۴. در صورت تغییر مالکیت سرور، `DJANGO_SECRET_KEY` را عوض کنید.
۵. مطمئن شوید `media/` خالی و `db.sqlite3` بدون رکورد است.
۶. در صورت کش شدن رسیدها، کش Nginx/مرورگر را پاک کنید.

## ۲۰. رفع اشکال

| نشانه | علت / راه‌حل |
|---|---|
| `502 Bad Gateway` | Gunicorn خاموش یا پورت اشتباه: `systemctl status apartment`، `journalctl -u apartment -n 100` |
| `400 Bad Request` | دامنه در `ALLOWED_HOSTS` نیست؛ `.env` را اصلاح و ری‌استارت کنید |
| `CSRF verification failed` | `DJANGO_CSRF_TRUSTED_ORIGINS` بدون `https://domain`؛ هدرهای پروکسی |
| ۴۰۴ فایل استاتیک | `collectstatic` و مسیر/دسترسی `alias` در Nginx |
| `attempt to write a readonly database` | مالکیت فایل دیتابیس؛ `chown apartment:apartment db.sqlite3` |
| `database is locked` | تراکنش طولانی یا Worker زیاد؛ مهلت را زیاد یا به PostgreSQL بروید |
| حلقهٔ ورود | `SESSION_COOKIE_SECURE=True` بدون HTTPS یا اختلاف ساعت |
| ۴۰۳ رسید | حساب واردشده به واحد مالک وصل نیست؛ `Unit.user` را تنظیم کنید |
| ۴۰۴ رسید | فایل در `media/` نیست یا تلاش برای خروج از مسیر |
| گواهی SSL گرفته نشد | DNS منتشر نشده یا پورت ۸۰ بسته است؛ certbot را دستی اجرا کنید |
| `Port 8000 already in use` | Gunicorn دیگر؛ `ss -lntp | grep 8000` |
| رمز ادمین فراموش شد | `python manage.py changepassword <user>` |
| تاریخ شمسی رد شد | قالب `YYYY/MM/DD`؛ ارقام فارسی هم پذیرفته می‌شود |

بررسی‌های مفید:

```bash
python manage.py check --deploy
python manage.py showmigrations
sudo nginx -t
systemctl status apartment nginx
```

## ۲۱. محدودیت‌ها و نقشهٔ راه

محدودیت‌های فعلی (عمداً مستند شده‌اند):

- «مجموع بدهی» داشبورد از تفاضل کل هزینه‌ها و کل پرداخت‌ها استفاده می‌کند و
  `debt_calculator` یا شارژ ماهانه را در نظر نمی‌گیرد.
- `unit_list_view` بدهی تقریبی با تقسیم مساوی نشان می‌دهد، نه روش تقسیم واقعی.
- گرد کردن سهم‌ها می‌تواند چند ریال اختلاف با مبلغ کل ایجاد کند.
- فهرست تراکنش‌ها/هزینه‌ها صفحه‌بندی ندارد.
- ایندکس دیتابیس فراتر از قیدهای یکتا وجود ندارد.
- حذف نرم و تاریخچهٔ تغییرات ندارد.
- APIها احراز هویت توکنی ندارند و بر نشست تکیه می‌کنند.
- هر نصب یک ساختمان.
- فقط SQLite.
- پوشش تست جریان‌های UI کم است.

نقشهٔ راه پیشنهادی به ترتیب اولویت:

۱. پشتیبانی **PostgreSQL** با `DATABASE_URL` و `psycopg`.
۲. **تاریخچهٔ تغییرات** با `django-simple-history` برای پرداخت/هزینه/واحد.
۳. **بدهی دقیق داشبورد** با `calculate_unit_debts` و حذف محاسبهٔ تکراری.
۴. **صفحه‌بندی و ایندکس** برای فهرست‌های طولانی.
۵. **REST API** با DRF برای اپ موبایل و احراز هویت توکن/JWT.
۶. **اطلاع‌رسانی** ایمیل/پیامک برای شارژ جدید و بدهی.
۷. **حذف نرم** و منطق بازپرداخت/اعتبار برای ویرایش‌ها.
۸. **۲FA** برای کارکنان، محدودیت نرخ ورود و دستور fail2ban.
۹. **Docker Compose** (جنگو + Postgres + Nginx) برای نصب تکرارپذیر.
۱۰. **دوزبانه‌سازی**: استخراج رشته‌ها و رابط انگلیسی.
۱۱. **گزارش‌ها**: خروجی CSV/PDF، خلاصهٔ سالانه و نمودار.
۱۲. **مدیا**: بندانگشتی، ذخیره‌سازی شیئی و `X-Accel-Redirect`.

## ۲۲. مشارکت و مجوز

۱. مخزن را Fork و یک شاخهٔ ویژگی بسازید.
۲. سبک موجود را رعایت کنید (PEP 8، نام‌های فارسی، Viewهای تابعی).
۳. تست اضافه/اصلاح کنید: `python manage.py test apartment`.
۴. `python manage.py check` و `makemigrations --check` را اجرا کنید.
۵. Pull Request با توضیح تغییر و هر مایگریشن داده باز کنید.

دیتابیس، آپلودها، `.env`، نام واقعی، شماره تلفن، شماره کارت یا رسید را
هرگز commit نکنید.

مجوز: MIT © 2026 HadiJad (فایل `LICENSE`). دارایی‌های فرانت‌اند شخص ثالث
مجوز خودشان را دارند.
