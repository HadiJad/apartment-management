# مستندات فارسی — سامانه مدیریت ساختمان

> نسخه: ۳ (دوزبانه فارسی/انگلیسی، پشتیبانی PWA موبایل و بروزرسانی امن)
> مسیر پروژه: `Project_apartment_management`

این سند تمام اجزای پروژه را توضیح می‌دهد تا در آینده بتوانید بخشی را
تغییر دهید، اضافه کنید یا حذف کنید. برای نسخه انگلیسی فایل
`docs/README.en.md` را ببینید.

---

## ۱. معرفی کلی

سامانه‌ای مبتنی بر Django برای مدیریت ساختمان و شارژ ماهانه:

- مدیریت واحدها و ساکنین
- ثبت تراکنش‌های پرداخت (نقدی، کارت‌به‌کارت، واریز و ...)
- ثبت هزینه‌های مشترک ساختمان و تسهیم بین واحدها
- ثبت شارژ ماهانه برای همه واحدها
- گزارش پرداخت‌نشده‌ها با فیلتر بازه تاریخ
- رابط دوزبانه فارسی/انگلیسی
- تقویم جلالی برای فارسی و تقویم میلادی برای انگلیسی
- حالت تاریک/روشن
- قابلیت نصب و نمایش روی موبایل به‌صورت PWA (تمام‌صفحه، آیکن صفحه اصلی و
  صفحه آفلاین)
- بروزرسانی امن با یک دستور از GitHub (`update.sh`) با حفظ کامل داده‌ها
- اجرای کامل آفلاین روی سرور لینوکس

---

## ۲. ساختار پوشه‌ها

اسکریپت‌های نصب و اجرا در **ریشه پروژه** (کنار `manage.py`) قرار دارند؛
بنابراین کافی است مخزن را clone کنید و همان‌جا `install.sh` را اجرا کنید:

```
apartment-management/            # ریشه پروژه (مخزن گیت)
├── install.sh                   # نصب + ساخت سرویس systemd
├── update.sh                    # بروزرسانی امن از GitHub (با حفظ داده‌ها)
├── start.sh / stop.sh / restart.sh / uninstall.sh
├── .env.example                 # نمونه تنظیمات محیطی
├── venv/                        # محیط مجازی (توسط install.sh ساخته می‌شود)
├── manage.py
├── requirements.txt             # وابستگی‌های پایتون
├── wheels/                      # فایل‌های whl برای نصب بدون اینترنت
├── locale/en/...                # ترجمه انگلیسی (django.po / django.mo)
├── docs/
│   ├── README.fa.md
│   └── README.en.md
├── backups/                     # پشتیبان‌های قبل از بروزرسانی (محلی، خارج از گیت)
├── Project_apartment_management/   # تنظیمات اصلی پروژه
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── apartment/                   # اپلیکیشن اصلی
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── pwa.py                   # سرو /manifest.webmanifest و /sw.js
│   ├── admin.py
│   ├── context_processors.py
│   ├── middleware.py           # انتخاب زبان اولیه بر اساس IP
│   ├── geoip.py                # تشخیص آفلاین IP ایران
│   ├── data/
│   │   └── iran_ip_ranges.txt  # محدوده‌های IPv4/IPv6 (بدون اینترنت)
│   ├── debt_calculator.py
│   ├── widgets.py
│   ├── templatetags/jalali_tags.py
│   ├── migrations/
│   ├── templates/
│   │   ├── base.html
│   │   └── apartment/...
│   └── static/
│       ├── apartment/manifest.webmanifest
│       ├── apartment/offline.html
│       ├── apartment/css/theme.css
│       ├── apartment/img/pwa-*.png
│       ├── apartment/js/sw.js
│       ├── apartment/js/pwa.js
│       ├── apartment/js/...
│       └── persian-timepicker/...
├── media/                      # فایل‌های آپلودی (نباید در گیت باشد)
└── db.sqlite3                  # دیتابیس (نباید در گیت باشد)
```

اسکریپت‌ها پوشه پروژه را به‌صورت خودکار پیدا می‌کنند؛ بنابراین لازم
نیست مسیرها را دستی تنظیم کنید.

---

## ۳. مدل‌های داده (`apartment/models.py`)

| مدل | کاربرد | نکته |
|-----|--------|------|
| `Unit` | واحد ساختمان و اطلاعات ساکن | شماره واحد، نام، موبایل، متراژ، نوع ساکن، مبلغ شارژ پیش‌فرض |
| `Transaction` | تراکنش مالی واحد | نوع تراکنش، مبلغ، تاریخ، ساعت، شماره پیگیری، رسید |
| `BuildingExpense` | هزینه مشترک ساختمان | عنوان، نوع، مبلغ، روش تقسیم، تاریخ |
| `UnitExpenseShare` | سهم هر واحد از یک هزینه | مقدار/درصد/متراژ ذخیره‌شده در زمان ثبت |
| `UnitMonthlyCharge` | شارژ ماهانه هر واحد | سال/ماه جلالی، مبلغ، تاریخ شارژ |
| `SiteSettings` | تنظیمات سراسری | تک‌رکوردی؛ نمایش آیکن زبان |

### نکات مهم مدل‌ها

- `BuildingExpense.EXPENSE_TYPES` عناوین ثابت هزینه‌ها را تعیین می‌کند:
  قبض آب، قبض برق، قبض گاز، نظافت، موتورخانه، شارژ ساختمان، متفرقه.
- `UnitExpenseShare` سهم واحد را در زمان ثبت هزینه «قفل» می‌کند؛
  بنابراین تغییر متراژ یا تعداد نفرات بعداً روی هزینه‌های قبلی اثر ندارد.
- `SiteSettings` همیشه یک رکورد با `pk=1` دارد. برای خواندن:
  `SiteSettings.get_solo()`.

### افزودن/تغییر یک مدل

1. مدل را در `models.py` تغییر دهید.
2. اجرا کنید:
   ```bash
   source venv/bin/activate
   python manage.py makemigrations apartment
   python manage.py migrate
   ```
3. اگر مدل در پنل مدیریت لازم است، در `admin.py` ثبت/تنظیم کنید.
4. اگر فیلد جدید در قالب‌ها لازم است، به `views.py` و قالب مربوطه اضافه کنید.

### حذف یک مدل

ابتدا مطمئن شوید داده‌های وابسته (ForeignKey) را مدیریت کرده‌اید.
سپس مدل را حذف و مجدداً `makemigrations` و `migrate` اجرا کنید.
**قبل از حذف از دیتابیس پشتیبان بگیرید.**

---

## ۴. تنظیمات پروژه (`Project_apartment_management/settings.py`)

مهم‌ترین تنظیمات:

- `LANGUAGE_CODE = 'fa'`
- `LANGUAGES = [('fa','فارسی'),('en','English')]`
- `LOCALE_PATHS = [BASE_DIR / 'locale']`
- `TIME_ZONE = 'Asia/Tehran'`
- `USE_I18N = True` و `USE_TZ = True`
- `LocaleMiddleware` بعد از `SessionMiddleware` قرار دارد.
- `apartment.middleware.IPLanguageMiddleware` دقیقاً بعد از
  `LocaleMiddleware` قرار دارد و زبان اولیه را از IP تعیین می‌کند.
- `GEO_LANGUAGE_DETECTION` و `GEO_LANGUAGE_TRUST_X_FORWARDED_FOR` تشخیص
  آفلاین IP را فعال/تنظیم می‌کنند.
- `STATIC_ROOT = BASE_DIR / 'staticfiles'`
- `STORAGES['staticfiles'] = whitenoise...CompressedStaticFilesStorage`
- `WhiteNoiseMiddleware` برای سرو استاتیک در حالت اجرای واقعی
- خواندن `SECRET_KEY` و `DEBUG` و `ALLOWED_HOSTS` از متغیرهای محیطی

متغیرهای محیطی مهم (فایل `.env` که توسط `install.sh` ساخته می‌شود):

```
DJANGO_DEBUG=0
DJANGO_SECRET_KEY=...
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
DJANGO_CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000
GEO_LANGUAGE_DETECTION=1
GEO_LANGUAGE_TRUST_X_FORWARDED_FOR=1
```

---

## ۵. دوزبانه بودن و تقویم

### ۵.۱ انتخاب زبان

- آیکن زبان در `apartment/templates/apartment/_language_switcher.html` است.
- زیرمنو شامل «FA + پرچم ایران» و «EN + پرچم بریتانیا» است.
- فرم به مسیر استاندارد Django یعنی `/i18n/setlang/` ارسال می‌شود.
- پرچم‌ها به‌صورت SVG محلی در `static/apartment/img/` قرار دارند (آفلاین).
- زبان انتخاب‌شده در cookie زبان Django ذخیره می‌شود.

### ۵.۱.۱ انتخاب خودکار زبان اولیه بر اساس IP (آفلاین)

زبان پیش‌فرض پروژه فارسی است. تا وقتی کاربر خودش زبانی انتخاب نکرده،
`apartment.middleware.IPLanguageMiddleware` تصمیم می‌گیرد:

| IP کاربر | زبان اولیه |
|----------|------------|
| IP عمومی ایران | فارسی (`fa`) |
| IP عمومی خارج از ایران | انگلیسی (`en`) |
| IP خصوصی / loopback / شبکه داخلی | فارسی (`fa`) |
| داده IP در دسترس نباشد | فارسی (`fa`) |

قواعد:

- انتخاب دستی زبان توسط کاربر (cookie با نام `django_language`) همیشه
  اولویت دارد و هرگز بازنویسی نمی‌شود.
- تشخیص با فایل محلی `apartment/data/iran_ip_ranges.txt` انجام می‌شود
  (IPv4 و IPv6). **هیچ API خارجی و هیچ درخواست اینترنتی ارسال نمی‌شود.**
- پشت پراکسی، IP واقعی از `X-Forwarded-For` یا `X-Real-IP` خوانده می‌شود.
  اگر سامانه مستقیم روی اینترنت است و نباید به این هدرها اعتماد کرد،
  `GEO_LANGUAGE_TRUST_X_FORWARDED_FOR=0` بگذارید.
- برای غیرفعال‌کردن کامل این قابلیت `GEO_LANGUAGE_DETECTION=0` بگذارید تا
  همیشه `LANGUAGE_CODE = 'fa'` اعمال شود.

### ۵.۲ نمایش یا مخفی بودن آیکن زبان

مدل `SiteSettings` فیلد `show_language_switcher` دارد:

- پیش‌فرض: `False` (مخفی برای کاربران عادی)
- مدیران/کارکنان همیشه آیکن را می‌بینند تا بتوانند تنظیمات را مدیریت کنند.
- صفحه تنظیمات: `/settings/` (فقط superuser)
- پنل ادمین: بخش «تنظیمات سایت»

منطق در `apartment/context_processors.py` پیاده‌سازی شده و به همه
قالب‌ها متغیرهای زیر را می‌دهد:

- `show_language_switcher`
- `current_language` و `current_language_meta`
- `is_rtl`
- `active_calendar` (`jalali` یا `gregorian`)
- `language_options`

### ۵.۳ تاریخ‌ها در قالب‌ها

از `apartment/templatetags/jalali_tags.py` استفاده کنید:

```django
{% load jalali_tags %}
{% local_date obj.date %}          {# فارسی: ۱۴۰۵/۰۹/۰۵ — انگلیسی: 2026-11-26 #}
{{ obj.time|local_time:"H:i" }}    {# ارقام فارسی/لاتین بر اساس زبان #}
{{ obj.amount|local_digits }}      {# ارقام فارسی در حالت فارسی #}
```

- `form_date` مقدار مناسب برای فیلدهای فرم می‌دهد:
  - فارسی: `1405/09/05`
  - انگلیسی: `2026-11-26`
- اگر مستقیماً از `get_jalali_date()` مدل استفاده می‌کنید، در حالت
  انگلیسی هم جلالی نشان می‌دهد. برای دوزبانه بودن از `local_date` استفاده کنید.

### ۵.۴ تجزیه تاریخ ورودی

در `apartment/views.py`:

```python
parse_input_date(value)          # سال < 1700 => جلالی، وگرنه میلادی
localized_date_string(date)      # خروجی متنی بر اساس زبان
localized_number(value)          # عدد با ارقام مناسب زبان
```

همه فرم‌های تاریخ (تراکنش، هزینه، فیلتر گزارش) از همین تابع استفاده
می‌کنند؛ بنابراین کاربر می‌تواند در هر دو حالت تاریخ را وارد کند.

### ۵.۵ انتخابگر تاریخ و ساعت

- فارسی: `persianDatepicker` + `persian-timepicker` (محلی و آفلاین)
- انگلیسی: `input type="date"` و `input type="time"` بومی مرورگر
- فایل `static/apartment/js/i18n.js` بر اساس `data-active-language`
  فیلدها را برای حالت انگلیسی تبدیل می‌کند.
- `static/apartment/js/en-translator.js` متن‌های فارسی باقی‌مانده در
  قالب‌ها را در حالت انگلیسی ترجمه می‌کند (شامل متن‌های AJAX).

### ۵.۶ افزودن ترجمه جدید

1. در قالب از `{% translate "متن فارسی" %}` استفاده کنید.
2. اجرا کنید:
   ```bash
   source venv/bin/activate
   python manage.py makemessages -l en
   ```
3. فایل `locale/en/LC_MESSAGES/django.po` را تکمیل کنید.
4. اجرا کنید:
   ```bash
   python manage.py compilemessages
   ```
5. برای متن‌های پویا/JS، کلید جدید را به دیکشنری
   `static/apartment/js/en-translator.js` اضافه کنید.

### ۵.۷ پشتیبانی PWA موبایل

پروژه روی اندروید و iOS به‌صورت Progressive Web App قابل نصب است:

- فایل `apartment/static/apartment/manifest.webmanifest` نام برنامه، آیکن‌ها،
  رنگ‌ها، حالت `display: standalone` و `scope: /` را تعریف می‌کند.
- مسیرهای `/manifest.webmanifest` و `/sw.js` توسط `apartment/pwa.py` از ریشه
  سایت سرو می‌شوند؛ هدر `Service-Worker-Allowed: /` باعث کنترل کل سایت توسط
  سرویس‌ورکر می‌شود.
- آیکن‌ها: `pwa-192.png`، `pwa-512.png`، `pwa-maskable-512.png` و
  `apple-touch-icon.png` در `apartment/static/apartment/img/`.
- فایل `static/apartment/js/pwa.js` سرویس‌ورکر را در `base.html` و
  `login.html` ثبت می‌کند.
- سرویس‌ورکر فقط فایل‌های استاتیک (CSS/JS/فونت) و صفحه آفلاین
  (`offline.html`) را کش می‌کند و هرگز `media/`، صفحات ادمین یا پاسخ‌های
  مالی/AJAX را کش نمی‌کند. ناوبری صفحات همیشه اولویت شبکه (network-first) دارد.
- در مرورگر موبایل از «افزودن به صفحه اصلی / نصب برنامه» استفاده کنید تا در
  حالت تمام‌صفحه اجرا شود. برای نصب PWA روی سرور باید HTTPS فعال باشد (یا در
  تست از localhost استفاده کنید).

بعد از تغییر `manifest.webmanifest`، `sw.js` یا فایل‌های استاتیک کش‌شده،
مقدار `CACHE_NAME` در `sw.js` را افزایش دهید، سپس `collectstatic` و ری‌استارت
سرویس را اجرا کنید.

---

## ۶. مسیرها و ویوها (`apartment/urls.py` و `views.py`)

| مسیر | نام | دسترسی | کاربرد |
|------|-----|---------|--------|
| `/` | `home` | ورود | داشبورد |
| `/login/` `/logout/` | `login` `logout` | عمومی | احراز هویت |
| `/manifest.webmanifest` | `pwa_manifest` | عمومی | مانیفست PWA |
| `/sw.js` | `service_worker` | عمومی | سرویس‌ورکر PWA |
| `/units/` | `unit_list` | ورود | لیست واحدها |
| `/units/create/` | `unit_create` | مدیر | ثبت واحد |
| `/units/<id>/edit/` | `unit_update` | مدیر | ویرایش واحد |
| `/units/<id>/delete/` | `unit_delete` | مدیر | حذف واحد |
| `/transactions/` | `transaction_list` | ورود | لیست/فیلتر تراکنش‌ها |
| `/transactions/create/` | `transaction_create` | ورود | ثبت تراکنش |
| `/transactions/<id>/edit/` | `transaction_update` | ورود | ویرایش تراکنش |
| `/expenses/` | `expense_list` | مدیر | لیست هزینه‌ها |
| `/expenses/create/` | `expense_create` | مدیر | ثبت هزینه |
| `/expenses/edit/<id>/` | `expense_edit` | مدیر | ویرایش هزینه |
| `/monthly-charges/` | `monthly_charge_list` | ورود | لیست شارژها |
| `/monthly-charges/create/` | `create_monthly_charges` | ورود | ثبت شارژ ماهانه |
| `/reports/unpaid/` | `unpaid_report` | ورود | گزارش پرداخت‌نشده |
| `/settings/` | `site_settings` | superuser | تنظیمات سایت |
| `/admin/` | — | مدیر | پنل ادمین جنگو |

### افزودن یک صفحه جدید

1. ویو را در `views.py` بنویسید (با `@login_required` یا
   `@staff_member_required` در صورت نیاز).
2. مسیر را در `apartment/urls.py` اضافه کنید.
3. قالب را در `apartment/templates/apartment/` بسازید و از `base.html`
   ارث‌بری کنید.
4. در صورت نیاز لینک را در `base.html` اضافه کنید.

### حذف یک صفحه

مسیر را از `urls.py` و ویو/قالب مربوطه را حذف کنید. لینک‌های منو در
`base.html` را هم بررسی کنید.

---

## ۷. محاسبه بدهی (`apartment/debt_calculator.py`)

- ورودی: `unit`, `start_date`, `end_date` (شمسی یا میلادی)
- شارژ ماهانه از `UnitMonthlyCharge` خوانده می‌شود.
- هزینه‌های ساختمان از `UnitExpenseShare` خوانده می‌شود.
- پرداخت‌ها از `Transaction` کسر می‌شوند.
- خروجی: لیست بدهی‌ها، جمع بدهی، و وضعیت `has_any_debt`.
- اگر `Unit.charge_start_date` تنظیم شده باشد، شارژهای قبل از آن
  محاسبه نمی‌شوند.

برای تغییر قواعد محاسبه، همین فایل را ویرایش کنید؛ سپس گزارش‌ها و
صفحه تراکنش‌ها به‌صورت خودکار به‌روز می‌شوند.

---

## ۸. نصب و اجرا

### پیش‌نیازها

- لینوکس با `bash` (برای نصب سرویس: `systemd` و `sudo`)
- Python 3.12 یا بالاتر
- دسترسی `sudo` برای ساخت سرویس (اختیاری، با `--no-service` لازم نیست)

### نصب

```bash
git clone https://github.com/HadiJad/apartment-management.git
cd apartment-management

sudo bash install.sh
```

اسکریپت به‌صورت خودکار:

1. محیط مجازی `venv` را در ریشه پروژه می‌سازد.
2. بسته‌ها را **آفلاین** از پوشه `wheels/` نصب می‌کند و هیچ اتصالی به
   اینترنت برقرار نمی‌کند. اگر wheels با نسخه Python یا معماری سیستم
   سازگار نبودند، با `bash install.sh --online` اجازه نصب از PyPI بدهید.
3. فایل `.env` و کلید امنیتی تصادفی را در ریشه پروژه می‌سازد.
4. `migrate` و `collectstatic` اجرا می‌کند.
5. سرویس `/etc/systemd/system/django_apratment.service` را می‌سازد.
6. سرویس را enable و start می‌کند.

اسکریپت نصب یک کاربر مدیر پیش‌فرض با نام کاربری `admin` و رمز عبور
`asd+123` می‌سازد (با متغیرهای `ADMIN_USERNAME`، `ADMIN_PASSWORD` و
`ADMIN_EMAIL` قابل تغییر است). رمز عبور را بعد از اولین ورود تغییر دهید.

### بروزرسانی امن از GitHub

```bash
cd apartment-management
sudo bash update.sh
```

اسکریپت `update.sh` به‌صورت خودکار:

1. آخرین تغییرات شاخه `main` را از `origin` (GitHub) دریافت می‌کند.
2. در صورت وجود سرویس systemd، آن را برای تهیه پشتیبان مطمئن متوقف می‌کند.
3. از `db.sqlite3` (با SQLite backup)، پوشه `media/` و فایل `.env` در مسیر
   `backups/update-<timestamp>/` نسخه پشتیبان می‌گیرد.
4. تغییرات محلی کد (در صورت وجود) را در `git stash` ذخیره و کد را به آخرین
   کامیت به‌روز می‌کند. داده‌های کاربر (`db.sqlite3`، `media/`، `.env`،
   `venv/`، `staticfiles/`) هرگز دست‌کاری نمی‌شوند.
5. وابستگی‌ها را نصب (اول آفلاین از `wheels/`) و `migrate`، `collectstatic` و
   `manage.py check` را اجرا می‌کند.
6. سرویس را ری‌استارت می‌کند. در صورت بروز هر خطا، نسخه قبلی کد و دیتابیس
   به‌صورت خودکار بازگردانی می‌شود.

گزینه‌ها: `--online`، `--offline`، `--branch NAME`، `--no-restart`،
`--no-backup`، `--help`. متغیرهای محیطی قابل تغییر: `REMOTE`، `BRANCH`،
`VENV_DIR`، `BACKUP_DIR`، `SERVICE_NAME`، `RUN_USER`.

پشتیبان‌های قدیمی در پوشه `backups/` باقی می‌مانند و در صورت نیاز باید
دستی پاک شوند. این پوشه در `.gitignore` است و هرگز به GitHub ارسال نمی‌شود.

### مدیریت سرویس

```bash
bash start.sh
bash stop.sh
bash restart.sh
sudo bash update.sh
sudo systemctl status django_apratment
sudo journalctl -u django_apratment -f
```

### حذف نصب

```bash
bash uninstall.sh          # فقط سرویس حذف می‌شود؛ داده‌ها می‌مانند
bash uninstall.sh --purge  # venv و staticfiles هم حذف می‌شوند
```

> `db.sqlite3`، `media/` و `.env` هرگز به‌صورت خودکار حذف نمی‌شوند.

### اجرای دستی (توسعه)

```bash
cd /path/to/apartment-management
source venv/bin/activate
python manage.py runserver 0.0.0.0:8000
```

---

## ۹. فایل‌های استاتیک و آفلاین بودن

- Bootstrap، jQuery، FontAwesome، تقویم شمسی و ساعت‌گزین همه محلی هستند.
- هیچ CDN استفاده نمی‌شود.
- فونت فارسی Vazirmatn در `static/persian-timepicker/fonts/` قرار دارد.
- تشخیص زبان بر اساس IP از فایل محلی
  `apartment/data/iran_ip_ranges.txt` استفاده می‌کند و به سرویس آنلاین
  متصل نمی‌شود.
- `collectstatic` خروجی را در `staticfiles/` می‌گذارد و WhiteNoise آن را
  سرو می‌کند.

اگر فایل استاتیک جدید اضافه کردید:

1. آن را در `apartment/static/...` قرار دهید.
2. در قالب با `{% static 'مسیر/فایل' %}` ارجاع دهید.
3. `python manage.py collectstatic --noinput` اجرا کنید.

---

## ۱۰. داده‌ها، پشتیبان‌گیری و حریم خصوصی

- دیتابیس پیش‌فرض: `db.sqlite3` (در `.gitignore` است).
- فایل‌های آپلودی: `media/` (در `.gitignore` است).
- پشتیبان‌گیری:
  ```bash
  cp db.sqlite3 backup-$(date +%F).sqlite3
  tar czf media-backup-$(date +%F).tar.gz media/
  ```
- پشتیبان‌های بروزرسانی: اسکریپت `update.sh` نسخه‌های پشتیبان را به‌صورت
  محلی در پوشه `backups/` ذخیره می‌کند که در `.gitignore` قرار دارد. در صورت
  کمبود فضای دیسک، پوشه‌های قدیمی را دستی حذف کنید.
- **هیچ داده‌ای همراه پروژه به GitHub ارسال نمی‌شود.**
  `.gitignore` شامل `*.sqlite3`، `*.sqbpro`، `media/`، `staticfiles/`،
  `backups/`، `*.log` و `.env` است.

---

## ۱۱. عیب‌یابی

| مشکل | راه‌حل |
|------|--------|
| صفحه ۴۰۰ (Bad Request) | `DJANGO_ALLOWED_HOSTS` را در `.env` بررسی کنید. |
| استاتیک لود نمی‌شود | `collectstatic` را اجرا و سرویس را restart کنید. |
| تاریخ فارسی اشتباه است | ورودی باید `YYYY/MM/DD` جلالی یا `YYYY-MM-DD` میلادی باشد. |
| آیکن زبان دیده نمی‌شود | در `/settings/` گزینه نمایش را فعال کنید. |
| ترجمه انگلیسی اعمال نمی‌شود | `python manage.py compilemessages` و سپس restart. |
| سرویس بالا نمی‌آید | `sudo journalctl -u django_apratment -n 100` را ببینید. |
| گزینه نصب/آپدیت PWA نمایش داده نمی‌شود | از HTTPS (یا localhost) استفاده کنید، `collectstatic` و restart را اجرا کنید و صفحه را تازه‌سازی کنید؛ پس از تغییر فایل‌های استاتیک `CACHE_NAME` را در `sw.js` افزایش دهید. |
| بروزرسانی خطا داد یا قطع شد | `update.sh` نسخه قبلی کد و دیتابیس را برمی‌گرداند؛ پوشه `backups/update-*` را بررسی و در صورت ناسازگاری wheels با `--online` دوباره اجرا کنید. |

---

## ۱۲. امنیت

- در اجرای واقعی `DJANGO_DEBUG=0` باشد (اسکریپت نصب این کار را می‌کند).
- `SECRET_KEY` را در `.env` نگه دارید و در گیت قرار ندهید.
- برای HTTPS، `CSRF_TRUSTED_ORIGINS` و تنظیمات امنیتی را به‌روز کنید.
- دسترسی صفحه تنظیمات فقط برای `superuser` است.
- نصب‌کننده کاربر مدیر پیش‌فرض (`admin` / `asd+123`) می‌سازد؛ بلافاصله بعد از
  اولین ورود رمز عبور را تغییر دهید یا قبل از اجرای `install.sh` متغیر
  `ADMIN_PASSWORD` را تنظیم کنید.
