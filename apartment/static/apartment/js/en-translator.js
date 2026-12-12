/* ============================================================
   Apartment Management — English UI translator
   ------------------------------------------------------------
   در حالت زبان انگلیسی، متن‌های فارسی قالب‌ها را به انگلیسی
   ترجمه می‌کند تا کل رابط کاربری یکدست باشد.

   - کلیدواژه‌ها به‌صورت «متن فارسی» → «English» هستند.
   - الگوهای پویا (مثل «واحد ۱۲») با regex مدیریت می‌شوند.
   - متن‌های جدید (AJAX / مودال) با MutationObserver ترجمه می‌شوند.
   ============================================================ */
(function () {
    'use strict';

    var lang = (document.documentElement.getAttribute('data-active-language') || 'fa').toLowerCase();
    if (lang.indexOf('fa') === 0) return;

    var FA_DIGITS = '۰۱۲۳۴۵۶۷۸۹';
    var AR_DIGITS = '٠١٢٣٤٥٦٧٨٩';

    function toLatinDigits(value) {
        return String(value)
            .replace(/[۰-۹]/g, function (d) { return String(d.charCodeAt(0) - 0x06F0); })
            .replace(/[٠-٩]/g, function (d) { return String(d.charCodeAt(0) - 0x0660); });
    }

    var DICT = {
        /* ---------- عمومی ---------- */
        'مدیریت ساختمان | داشبورد': 'Building Management | Dashboard',
        'ثبت واحد جدید': 'Register new unit',
        'مدیریت ساختمان | گزارش پرداخت نشده‌ها': 'Building Management | Unpaid Report',
        'مدیریت ساختمان آرامش | ورود': 'Aramesh Building | Sign in',
        'مدیریت ساختمان': 'Building Management',
        'سیستم مدیریت ساختمان': 'Building Management System',
        'ساختمان آرامش': 'Aramesh Building',
        'منو': 'Menu',
        'داشبورد': 'Dashboard',
        'داشبورد مدیریت': 'Management Dashboard',
        'تغییر زبان': 'Change language',
        'زبان / Language': 'Language',
        'پروفایل کاربری': 'User profile',
        'تغییر رمز عبور': 'Change password',
        'تنظیمات سایت': 'Site settings',
        'فعال‌سازی حالت روشن': 'Enable light mode',
        'خروج از حساب': 'Sign out',
        'بستن': 'Close',
        'انصراف': 'Cancel',
        'ذخیره': 'Save',
        'ذخیره تنظیمات': 'Save settings',
        'ذخیره تغییرات': 'Save changes',
        'ویرایش': 'Edit',
        'حذف': 'Delete',
        'مشاهده': 'View',
        'بازگشت': 'Back',
        'بعدی': 'Next',
        'قبلی': 'Previous',
        'جستجو': 'Search',
        'همه': 'All',
        'فعال': 'Enabled',
        'غیرفعال': 'Disabled',
        'بله': 'Yes',
        'خیر': 'No',
        'تایید': 'Confirm',
        'تأیید': 'Confirm',
        'اختیاری': 'Optional',
        'الزامی': 'Required',
        'در حال بارگذاری...': 'Loading...',
        'در حال بارگذاری تاریخ...': 'Loading date...',
        'در حال دریافت اطلاعات...': 'Loading data...',
        'هیچ موردی یافت نشد.': 'No records found.',
        'هیچ تراکنشی یافت نشد.': 'No transactions found.',
        'هیچ هزینه‌ای تاکنون ثبت نشده است.': 'No expenses have been recorded yet.',
        'هیچ شارژی ثبت نشده است.': 'No charges have been recorded.',
        'هیچ واحدی برای ساختمان ثبت نشده است.': 'No units have been registered for the building.',
        'بدون تصویر': 'No image',
        'ندارد': 'None',
        'نامشخص': 'Unknown',

        /* ---------- ورود ---------- */
        'پنل ورود': 'Sign-in panel',
        'مدیریت مالی ساختمان': 'Building financial management',
        'نام کاربری': 'Username',
        'رمز عبور': 'Password',
        'ورود': 'Sign in',
        'نام کاربری خود را وارد کنید': 'Enter your username',
        'رمز عبور خود را وارد کنید': 'Enter your password',
        'ورود به پنل مدیریت': 'Sign in to the management panel',
        'خطای ورود': 'Login error',

        /* ---------- ناوبری ---------- */
        'مدیریت واحدها': 'Unit management',
        'مدیریت تراکنش‌ها': 'Transaction management',
        'مدیریت تراکنش': 'Transaction management',
        'لیست هزینه‌ها': 'Expenses list',
        'ثبت هزینه‌های ساختمان': 'Record building expenses',
        'ثبت هزینه جدید': 'Record new expense',
        'مدیریت شارژ ماهانه': 'Monthly charge management',
        'گزارش‌ها': 'Reports',
        'پرداخت نشده‌ها': 'Unpaid items',

        /* ---------- داشبورد ---------- */
        'تعداد واحدها': 'Number of units',
        'تعداد ساکنین': 'Number of residents',
        'مجموع بدهی واحدها': 'Total unit debt',
        'موجودی صندوق': 'Fund balance',
        'واحد': 'Unit',
        'نفر': 'people',
        'ریال': '$',

        /* ---------- واحدها ---------- */
        'مدیریت واحدها': 'Unit management',
        'افزودن واحد جدید': 'Add new unit',
        'ثبت واحد جدید': 'Register new unit',
        'ثبت اطلاعات واحد': 'Register unit information',
        'ویرایش اطلاعات واحد': 'Edit unit information',
        'مشخصات فیزیکی و اطلاعات ساکنین را وارد نمایید': 'Enter physical specifications and resident information',
        'بازگشت به لیست واحدها': 'Back to units list',
        'شماره واحد': 'Unit number',
        'نام ساکن': 'Resident name',
        'نوع سکونت': 'Residency type',
        'تعداد نفرات': 'Residents',
        'متراژ': 'Area',
        'بدهی فعلی': 'Current debt',
        'بدهی فعلی (ریال)': 'Current debt ($)',
        'بدهکار': 'Debtor',
        'نام': 'First name',
        'نام خانوادگی': 'Last name',
        'نوع ساکن': 'Resident type',
        'شماره موبایل': 'Mobile number',
        'متراژ واحد (متر مربع)': 'Unit area (m²)',
        'مالک': 'Owner',
        'مستاجر': 'Tenant',
        'مستأجر': 'Tenant',
        'خالی از سکنه': 'Vacant',
        'شارژ ماهانه': 'Monthly charge',
        'تاریخ شروع شارژ': 'Charge start date',
        'عملیات': 'Actions',
        'وضعیت': 'Status',
        'ردیف': 'No.',
        'واحد ثبت شده': 'units registered',

        /* ---------- تراکنش ---------- */
        'ثبت تراکنش جدید': 'Record new transaction',
        'افزودن تراکنش': 'Add transaction',
        'ثبت تراکنش': 'Record transaction',
        'ثبت تراکنش جدید': 'Record new transaction',
        'نوع تراکنش': 'Transaction type',
        'مبلغ (ریال)': 'Amount ($)',
        'مبلغ کل (ریال)': 'Total amount ($)',
        'حداقل مبلغ': 'Minimum amount',
        'حداکثر مبلغ': 'Maximum amount',
        'شماره پیگیری': 'Tracking code',
        'شماره پیگیری بانکی': 'Bank tracking code',
        'تاریخ': 'Date',
        'ساعت': 'Time',
        'ساعت هزینه': 'Expense time',
        'رسید': 'Receipt',
        'نوع': 'Type',
        'از تاریخ': 'From date',
        'تا تاریخ': 'To date',
        'اعمال فیلتر': 'Apply filter',
        'حذف فیلتر': 'Clear filter',
        'پاک کردن فیلتر': 'Clear filter',
        'چاپ (PDF)': 'Print (PDF)',
        'وضعیت پرداخت': 'Payment status',
        'پرداخت شده': 'Paid',
        'پرداخت نشده': 'Unpaid',
        'پرداخت': 'Payment',
        'شارژ': 'Charge',
        'هزینه': 'Expense',
        'واریز': 'Deposit',
        'برداشت': 'Withdrawal',
        'انتخاب تاریخ': 'Select date',
        'انتخاب ساعت': 'Select time',
        'شماره کارت بانکی': 'Bank card number',
        'شماره کارت واریزی': 'Deposit card number',
        'مستندات و فاکتور': 'Documents and invoice',
        'فایل رسید': 'Receipt file',
        'حداکثر ۲ مگابایت': 'Maximum 2 MB',
        'تاریخ تراکنش': 'Transaction date',
        'زمان تراکنش': 'Transaction time',

        /* ---------- هزینه ---------- */
        'لیست هزینه‌های عمومی': 'General expenses list',
        'مشاهده و مدیریت هزینه‌های ثبت شده ساختمان': 'View and manage recorded building expenses',
        'عنوان هزینه': 'Expense title',
        'مبلغ کل': 'Total amount',
        'روش تقسیم': 'Split method',
        'روش تقسیم بین واحدها': 'Split method between units',
        'فاکتور/فیش': 'Invoice/receipt',
        'تاریخ ثبت': 'Recorded date',
        'سهم واحدها': 'Unit shares',
        'ریز محاسبات تسهیم واحدها': 'Unit distribution details',
        'مشاهده تصویر': 'View image',
        'مساوی': 'Equal',
        'مستقیم (پرداخت از صندوق)': 'Direct (paid from fund)',
        'نوع هزینه': 'Expense type',
        'ثبت هزینه‌های ساختمان': 'Record building expenses',
        'ثبت هزینه جدید': 'Record new expense',
        'قبض آب': 'Water bill',
        'قبض برق': 'Electricity bill',
        'قبض گاز': 'Gas bill',
        'نظافت': 'Cleaning',
        'موتورخانه': 'Boiler room',
        'متفرقه': 'Miscellaneous',
        'شارژ ساختمان': 'Building charge',

        /* ---------- شارژ ---------- */
        'لیست شارژهای ماهانه': 'Monthly charges list',
        'همه شارژهای ثبت‌شده برای واحدها': 'All charges recorded for units',
        'ثبت شارژ جدید': 'Record new charge',
        'ایجاد شارژ جدید': 'Create new charge',
        'ثبت شارژ ماهانه': 'Record monthly charge',
        'سال/ماه': 'Year/Month',
        'تاریخ شارژ': 'Charge date',
        'وضعیت کل': 'Overall status',
        'تسویه': 'Settled',
        'تسویه شده': 'Settled',
        'کاملاً تسویه': 'Fully settled',
        'همه عدم پرداخت‌ها': 'All unpaid items',
        'پرداخت نشده': 'Unpaid',
        'مانده': 'Remaining',
        'مانده بدهی': 'Remaining debt',
        'مبلغ': 'Amount',
        'مبلغ شارژ (ریال) - اختیاری': 'Charge amount ($) - optional',
        'در صورت خالی بودن، مبلغ پیش‌فرض هر واحد استفاده می‌شود': 'If empty, each unit’s default charge is used',
        'در صورتی که مبلغ را وارد نکنید، از مقدار شارژ ماهانه هر واحد استفاده می‌شود.': 'If you do not enter an amount, each unit’s monthly charge value is used.',
        'سال (شمسی)': 'Year (Jalali)',
        'سال (میلادی)': 'Year (Gregorian)',
        'ماه': 'Month',
        'بازگشت به لیست شارژها': 'Back to charges list',
        'برای تمام واحدها، شارژ یک ماه مشخص را ایجاد کنید.': 'Create a charge for a specific month for all units.',

        /* ---------- گزارش ---------- */
        'گزارش وضعیت پرداختی واحدها': 'Units payment status report',
        'بررسی وضعیت بدهی‌ها به تفکیک عناوین هزینه‌های ساختمان': 'Review debts by building expense category',
        'بازه تاریخی': 'Date range',
        'برای محدود کردن گزارش، بازه تاریخی را انتخاب کنید و دکمه اعمال را فشار دهید': 'Select a date range to limit the report and press Apply',
        'تاریخ شروع': 'Start date',
        'تاریخ پایان': 'End date',
        'اعمال': 'Apply',
        'جزئیات بدهی': 'Debt details',
        'عنوان': 'Title',
        'سهم واحد': 'Unit share',
        'جمع کل بدهی:': 'Total debt:',
        'جزئیات بدهی - واحد ': 'Debt details - Unit ',

        /* ---------- تنظیمات ---------- */
        'مدیریت گزینه‌های سراسری پروژه': 'Manage global project options',
        'نمایش آیکن زبان': 'Show language icon',
        'اگر فعال باشد، همه کاربران می‌توانند بین فارسی (تقویم جلالی) و انگلیسی (تقویم میلادی) جابه‌جا شوند.': 'When enabled, all users can switch between Persian (Jalali calendar) and English (Gregorian calendar).',
        'در حالت غیرفعال، فقط مدیران آیکن زبان را می‌بینند.': 'When disabled, only administrators see the language icon.',

        /* ---------- کلمات عمومی ---------- */
        'تراکنش ثبت شده': 'transactions recorded',
        'تراکنش': 'transaction',
        'هزینه ثبت شده': 'expenses recorded',
        'واحد ثبت شده': 'units registered',
        'لیست': 'List',
        'جمع': 'Total',
        'جمع کل': 'Grand total',
        'مثبت': 'Positive',
        'منفی': 'Negative',
        'توضیحات': 'Description',
        'تاریخ ایجاد': 'Created date',
        'تاریخ بروزرسانی': 'Updated date',
        'کاربر': 'User',
        'مدیر': 'Administrator',
        'رمز عبور فعلی': 'Current password',
        'رمز عبور جدید': 'New password',
        'تکرار رمز عبور جدید': 'Repeat new password',
        'تغییر رمز عبور': 'Change password',

        /* ---------- مبالغ و سهم‌ها ---------- */
        'مبلغ پرداختی (ریال)': 'Paid amount ($)',
        'مبلغ پرداختی': 'Paid amount',
        'سهم تخصیص یافته (ریال)': 'Allocated share ($)',
        'سهم تخصیص یافته': 'Allocated share',
        'مبلغ شارژ (ریال)': 'Charge amount ($)',
        'مبلغ کل:': 'Total amount:',
        'مبلغ:': 'Amount:',
        'مانده:': 'Remaining:',
        'پرداخت انتخاب شده:': 'Selected payment:',
        'تاریخ فاکتور:': 'Invoice date:',
        'روش محاسبه سیستم:': 'System calculation method:',
        'مبنای محاسبه هنگام ثبت': 'Calculation basis at recording',
        'تقسیم مساوی بین واحدها': 'Equal split between units',
        'پرداخت از صندوق ساختمان': 'Paid from the building fund',
        'چاپ صورت‌حساب': 'Print statement',
        'بازگشت به لیست': 'Back to list',
        'جزئیات تسهیم هزینه': 'Expense distribution details',
        'ریز محاسبات سهم واحدها': 'Unit share calculation details',
        'مشاهده جزئیات تقسیم هزینه برای:': 'View distribution details for:'
    };

    /* الگوهای پویا (regex) */
    var PATTERNS = [
        { re: /^ویرایش واحد\s+(.+)$/, to: function (m) { return 'Edit unit ' + toLatinDigits(m[1]); } },
        { re: /^واحد\s+(.+)$/, to: function (m) { return 'Unit ' + toLatinDigits(m[1]); } },
        { re: /^([\d۰-۹]+)\s*واحد$/, to: function (m) { return toLatinDigits(m[1]) + ' units'; } },
        { re: /^([\d۰-۹]+)\s*نفر$/, to: function (m) { return toLatinDigits(m[1]) + ' people'; } },
        { re: /^([\d۰-۹]+)\s*تراکنش ثبت شده$/, to: function (m) { return toLatinDigits(m[1]) + ' transactions recorded'; } },
        { re: /^(.+)\s*ریال$/, to: function (m) { return toLatinDigits(m[1]) + ' $'; } },
        { re: /^شارژ ماه\s+(.+)\s+سال\s+(.+)\s+برای\s+(.+)\s+واحد ایجاد شد\.?$/, to: function (m) {
            return 'Charge for month ' + toLatinDigits(m[1]) + ', year ' + toLatinDigits(m[2]) + ' created for ' + toLatinDigits(m[3]) + ' units.';
        } },
        { re: /^جمع کل بدهی:\s*(.+)$/, to: function (m) { return 'Total debt: ' + toLatinDigits(m[1]); } }
    ];

    function normalize(text) {
        return text.replace(/\u200c/g, '\u200c').replace(/\s+/g, ' ').trim();
    }

    function translateString(raw) {
        if (!raw) return raw;
        var text = normalize(raw);
        if (!text) return raw;
        if (DICT[text]) {
            return raw.replace(text, DICT[text]);
        }
        for (var i = 0; i < PATTERNS.length; i += 1) {
            var match = text.match(PATTERNS[i].re);
            if (match) {
                return raw.replace(text, PATTERNS[i].to(match));
            }
        }
        // واحد پول: در حالت انگلیسی هر «ریال» به «$» تبدیل می‌شود.
        if (/ریال|ريال|دلار/.test(raw)) {
            return toLatinDigits(
                raw.replace(/ریال|ريال|دلار/g, '$')
            );
        }
        // اگر هیچ ترجمه‌ای پیدا نشد، حداقل ارقام فارسی را لاتین کن
        if (/[۰-۹٠-٩]/.test(raw)) {
            return toLatinDigits(raw);
        }
        return raw;
    }

    var SKIP_TAGS = {
        SCRIPT: 1, STYLE: 1, NOSCRIPT: 1, CODE: 1, PRE: 1, TEXTAREA: 1
    };

    function translateTextNode(node) {
        var parent = node.parentNode;
        if (!parent || SKIP_TAGS[parent.nodeName]) return;
        if (parent.closest && parent.closest('[data-no-translate]')) return;
        var value = node.nodeValue;
        if (!value || !/[\u0600-\u06FF۰-۹٠-٩]/.test(value)) return;
        var updated = translateString(value);
        if (updated !== value) {
            node.nodeValue = updated;
        }
    }

    var ATTRS = ['placeholder', 'title', 'aria-label', 'data-original-title'];

    function translateAttributes(element) {
        if (!element.getAttribute) return;
        if (SKIP_TAGS[element.nodeName]) return;
        if (element.closest && element.closest('[data-no-translate]')) return;
        for (var i = 0; i < ATTRS.length; i += 1) {
            var attr = ATTRS[i];
            var value = element.getAttribute(attr);
            if (value && /[\u0600-\u06FF۰-۹٠-٩]/.test(value)) {
                var updated = translateString(value);
                if (updated !== value) {
                    element.setAttribute(attr, updated);
                }
            }
        }
        if (element.nodeName === 'INPUT' && element.type === 'button') {
            var val = element.value;
            if (val && /[\u0600-\u06FF]/.test(val)) {
                element.value = translateString(val);
            }
        }
        if (element.nodeName === 'OPTION') {
            var text = element.textContent;
            if (text && /[\u0600-\u06FF۰-۹٠-٩]/.test(text)) {
                var translated = translateString(text);
                if (translated !== text) element.textContent = translated;
            }
        }
    }

    function walk(root) {
        if (!root) return;
        if (root.nodeType === 3) {
            translateTextNode(root);
            return;
        }
        if (root.nodeType !== 1) return;
        if (SKIP_TAGS[root.nodeName]) return;
        translateAttributes(root);
        var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, null);
        var node = walker.nextNode();
        while (node) {
            if (node.nodeType === 3) {
                translateTextNode(node);
            } else {
                translateAttributes(node);
            }
            node = walker.nextNode();
        }
    }

    function init() {
        if (document.title) {
            document.title = translateString(document.title);
        }
        walk(document.body);

        var observer = new MutationObserver(function (mutations) {
            mutations.forEach(function (mutation) {
                if (mutation.type === 'childList') {
                    mutation.addedNodes.forEach(function (node) {
                        walk(node);
                    });
                } else if (mutation.type === 'characterData') {
                    translateTextNode(mutation.target);
                }
            });
        });

        observer.observe(document.body, {
            childList: true,
            subtree: true,
            characterData: true
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
